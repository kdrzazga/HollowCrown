from pathlib import Path

from panda3d.core import Filename, Point3

from acts.act2.lower_esk.fire_trap import FireJet
from game.combatant import Blow
from game.orders import Order, StayClose


class ChargeInto(Order):
    def __init__(self, place):
        self.place = place

    @property
    def headlong(self):
        return True

    def goal(self, ally, hero, battle):
        return self.place


class EntranceTrap:
    def __init__(self, mission):
        self.mission = mission
        level = self.level = mission.level
        self.place = level.marker("LabFirePipe").getPos(level.root)
        self.burning_time = 5.0
        self.left = 0.0
        self.spent = False
        self.across, self.along, self.lowest, self.highest = (45.5, 48.5), (-10.8, -8.4), -1.6, 0.4
        self.charged = False
        self.standing_orders = {}
        self.floor = level.marker("HallEntry").getZ(level.root)
        self.mouth = Point3((self.across[0] + self.across[1]) / 2, (self.along[0] + self.along[1]) / 2, self.floor)
        self.corridor = (self.across, (-17.0, self.along[0]))
        self.blow = Blow(1000, 5, 180, heavy=True)
        self.jet = FireJet(level, self.place, 90.0)
        self.lamp = mission.lighting.room_lamps["HouseLight_LabPipe"]
        self.lit_parts = [level.part(name) for name in ("Solid_StairWalls", "Solid_LabFloor", "Solid_HallWalls", "Decor_LabFirePipe")]
        path = Path(__file__).resolve().parents[3] / "game" / "resources" / "flame.wav"
        self.sound = mission.app.loader.loadSfx(Filename.fromOsSpecific(str(path)))

    @property
    def burning(self):
        return self.left > 0

    def reaches(self, place):
        height = place.z - self.place.z
        return self.across[0] < place.x < self.across[1] and self.along[0] < place.y < self.along[1] and self.lowest < height < self.highest

    @property
    def unbound(self):
        return [companion for companion in self.mission.support.companions if companion.alive and not companion.can_carry_crossbow]

    def hero_in_corridor(self):
        place = self.mission.battle.hero.place
        (west, east), (south, north) = self.corridor
        return west < place.x < east and south < place.y < north and place.z < self.floor + 1.0

    def charge(self):
        self.charged = True
        band = self.unbound
        if not band:
            return
        for companion in band:
            self.standing_orders[companion] = companion.order
            companion.sheltered = False
            companion.take_order(ChargeInto(Point3(self.mouth)))
        self.mission.tell("Unbound: The hall's ours! After us, Warden!", 4.0)

    def stand_down(self):
        for companion in self.unbound:
            if isinstance(companion.order, ChargeInto):
                companion.take_order(self.standing_orders.get(companion) or StayClose())

    def intruder_crossing(self):
        battle = self.mission.battle
        party = [battle.hero, *(ally for ally in battle.allies if not ally.gone)]
        return any(member.alive and self.reaches(member.place) for member in party)

    def ignite(self):
        self.spent = True
        self.left = self.burning_time
        self.sound.play()
        self.mission.lighting.lanterns.append(self.lamp)
        self.relight()
        self.mission.tell("Fire roars out of a pipe at the mouth of the hall.", 4.0)

    def relight(self):
        for part in self.lit_parts:
            low, high = part.getTightBounds(self.level.root)
            self.mission.lighting.light(part, self.place if self.burning else (low + high) / 2)

    def advance(self, dt):
        if self.mission.plot.holds_player:
            return
        self.jet.advance(dt, self.burning)
        if not self.charged and self.hero_in_corridor():
            self.charge()
        if not self.spent and self.intruder_crossing():
            self.ignite()
        if self.burning:
            self.left -= dt
            self.burn()
            if not self.burning:
                self.mission.lighting.lanterns.remove(self.lamp)
                self.relight()
                self.stand_down()

    def burn(self):
        battle = self.mission.battle
        for fighter in battle.fighters:
            if fighter.exposed and self.reaches(fighter.place):
                fighter.receive(self.blow, self)
        hero = battle.hero
        if hero.alive and self.reaches(hero.place):
            hero.lose_health(hero.health, self)

    def remove(self):
        self.sound.stop()
        self.jet.remove()
