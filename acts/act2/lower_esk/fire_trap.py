from pathlib import Path

from panda3d.core import Filename, Quat, Vec3

from game.combatant import Blow
from game.explosion import Effect, Puff
from game.usable import Usable


class FireJet(Effect):
    def __init__(self, level, mouth, turn=0.0):
        super().__init__(level, (0, 0, 0), "fire-jet", 53)
        self.mouth = mouth
        self.aim = Quat()
        self.aim.setHpr((turn, 0, 0))
        self.puff_interval, self.until_puff = 0.012, 0.0
        self.colors = (1.0, 0.42, 0.10, 0.75), (1.0, 0.62, 0.20, 0.70), (1.0, 0.82, 0.42, 0.60)
        self.puffs = [Puff(self.floating("flame", True), self.colors[number % 3], (0, 0, 0), (0, 0, 0), (0.28, 1.5), 1.0, delay=-1.0) for number in range(80)]

        self.ground = mouth.z - 1.2
        for puff in self.puffs:
            puff.floor = self.ground

    def advance(self, dt, burning):
        for puff in self.puffs:
            puff.advance(dt)
        if not burning:
            return
        self.until_puff -= dt
        while self.until_puff <= 0:
            self.until_puff += self.puff_interval
            puff = next((puff for puff in self.puffs if puff.finished), None)
            if puff:
                chance = self.chance
                spray = Vec3(chance.uniform(-1.7, 1.7), chance.uniform(-6.5, -4.2), chance.uniform(-1.3, 0.8))
                puff.launch(self.mouth, self.aim.xform(spray), chance.uniform(0.45, 0.85))


class FireTrap:
    def __init__(self, mission):
        self.mission = mission
        level = self.level = mission.level
        self.place = level.marker("FirePipe").getPos(level.root)
        self.burning_time, self.cooling_time = 5.0, 2.0
        self.left, self.cooling = 0.0, 0.0
        self.across, self.along, self.lowest, self.highest = (80.4, 84.8), (-15.6, -11.2), -1.6, 0.4
        self.blow = Blow(1000, 5, 180, heavy=True)
        self.jet = FireJet(level, self.place)
        self.lamp = mission.lighting.room_lamps["HouseLight_Pipe"]
        self.lit_parts = [level.part(name) for name in ("Solid_CatacombWalls", "Solid_CatacombFloor", "Solid_CatacombStairs", "Solid_CatacombPillars", "Decor_FirePipe")]
        self.button = level.part("Decor_TrapButton")
        self.button.wrtReparentTo(level.root)
        self.button_rest, self.button_travel = self.button.getX(), 0.05
        path = Path(__file__).resolve().parents[3] / "game" / "resources" / "flame.wav"
        self.sound = mission.app.loader.loadSfx(Filename.fromOsSpecific(str(path)))
        self.usable = Usable("E     press the button", level.marker("TrapButton").getPos(level.root), self.press)

    @property
    def burning(self):
        return self.left > 0

    def press(self):
        self.left, self.cooling = self.burning_time, self.cooling_time
        self.button.setX(self.button_rest + self.button_travel)
        self.sound.play()
        self.mission.lighting.lanterns.append(self.lamp)
        self.relight()

    def relight(self):
        for part in self.lit_parts:
            low, high = part.getTightBounds(self.level.root)
            self.mission.lighting.light(part, self.place if self.burning else (low + high) / 2)

    def reaches(self, place):
        height = place.z - self.place.z
        return self.across[0] < place.x < self.across[1] and self.along[0] < place.y < self.along[1] and self.lowest < height < self.highest

    def advance(self, dt):
        if self.mission.plot.holds_player:
            return
        self.jet.advance(dt, self.burning)
        if self.burning:
            self.left -= dt
            self.burn()
            if not self.burning:
                self.mission.lighting.lanterns.remove(self.lamp)
                self.relight()
        elif self.cooling > 0:
            self.cooling -= dt
            if self.cooling <= 0:
                self.button.setX(self.button_rest)
                self.usable.available = True

    def burn(self):
        battle = self.mission.battle
        for fighter in battle.fighters:
            if fighter.exposed and self.reaches(fighter.place):
                fighter.receive(self.blow, self)
        escape = self.mission.escape
        if self.reaches(escape.partner.place):
            escape.lose_monk()
        hero = battle.hero
        if hero.alive and self.reaches(hero.place):
            hero.lose_health(hero.health, self)

    def remove(self):
        self.sound.stop()
        self.jet.remove()
