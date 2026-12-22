from panda3d.core import Point3, Vec3

from common.runtime.character import Projectile
from game.archery import first_struck
from game.combatant import Blow
from game.companion import KoobahCompanion
from game.usable import Usable


class MovingUsable(Usable):
    def __init__(self, text, use, ready, where):
        super().__init__(text, Vec3(0), use)
        self.ready, self.where = ready, where
        self.reach = 2.4

    def in_reach(self, player, sight):
        if not self.ready():
            return False
        self.place = self.where()
        return super().in_reach(player, sight)


class KoobahCrossbow:
    def __init__(self, koobah, model, bolt, level):
        self.koobah, self.model, self.bolt, self.level = koobah, model, bolt, level
        self.blow = Blow(45, 60, 180, ranged=True)
        self.shooting_range, self.melee_distance = 35.0, 3.0
        self.reload_time, self.until_shot = 2.6, 0.0
        self.steady_angle, self.aim_share = 6.0, 0.6
        self.bolt.speed, self.bolt.reach = 38.0, 60.0
        self.mount = koobah.actor.attachNewNode("koobah-crossbow")
        self.mount.setPos(-0.16, -0.36, 1.12)
        self.mount.setH(180)
        model.reparentTo(self.mount)
        model.setPosHpr(0, 0, 0, 0, 0, 0)

    @property
    def muzzle(self):
        return self.mount.getPos(self.level.root) + self.level.root.getRelativeVector(self.mount, Vec3(0, 0.45, 0))

    def aim_point(self, target):
        return Point3(target.place + Vec3(0, 0, target.height * self.aim_share))

    def wants_to_shoot(self, rival, sight):
        distance = self.koobah.distance_to(rival.place)
        return self.melee_distance < distance < self.shooting_range and sight.clear(self.muzzle, self.aim_point(rival))

    def shoot(self, rival, dt):
        koobah = self.koobah
        koobah.turn_to(rival.place, dt)
        if not self.until_shot and abs(koobah.bearing(rival.place)) < self.steady_angle:
            self.bolt.target = self.aim_point(rival)
            self.bolt.release(self.muzzle)
            self.until_shot = self.reload_time

    def advance(self, dt, battle):
        self.until_shot = max(0.0, self.until_shot - dt)
        if self.koobah.character.armed:
            self.model.hide()
        else:
            self.model.show()
        self.bolt.advance(dt)
        if self.bolt.flown is None:
            return
        start, end = self.bolt.last_place, self.bolt.flight.getPos()
        stop = battle.sight.first_hit(start, end)
        struck, _ = first_struck(start, stop, battle.targets)
        if struck:
            struck.receive(self.blow, self.koobah)
        if struck or stop != end:
            self.bolt.put_away()

    def drop(self):
        self.bolt.put_away()
        self.model.wrtReparentTo(self.level.root)
        place = self.koobah.place
        self.model.setPos(place.x + 0.5, place.y, place.z + 0.07)
        self.model.setHpr(self.koobah.heading + 80, 0, 0)
        self.model.show()
        self.mount.removeNode()
        return self.model


class LentCrossbow:
    def __init__(self, mission):
        self.mission = mission
        self.dropped = None
        self.give = MovingUsable("E     give Koobah your crossbow", self.hand_over, self.may_give, self.koobah_place)
        self.take = MovingUsable("E     take back your crossbow", self.take_back, lambda: self.dropped is not None, self.dropped_place)

    @property
    def usables(self):
        return [self.give, self.take]

    @property
    def koobah(self):
        return next((ally for ally in self.mission.battle.allies if isinstance(ally, KoobahCompanion)), None)

    def may_give(self):
        koobah, hero = self.koobah, self.mission.hero
        return bool(koobah and koobah.alive and not koobah.crossbow and hero.belt.carries("crossbow") and not hero.character.action)

    def koobah_place(self):
        return self.koobah.place + Vec3(0, 0, 1.2)

    def dropped_place(self):
        return self.dropped.getPos(self.mission.level.root) + Vec3(0, 0, 0.15)

    def hand_over(self):
        mission = self.mission
        hero = mission.hero
        hero.give_away_crossbow()
        bolt = Projectile(hero.character, mission.level.root, "Bolt", "grip.L")
        bolt.tilt = 90.0
        self.koobah.take_crossbow(KoobahCrossbow(self.koobah, hero.character.spare_crossbow(), bolt, mission.level))
        self.give.available = True
        mission.tell("Koobah: A Warden's crossbow. I'll put every bolt where you'd put it, and get it back to you.", 5.0)

    def advance(self):
        koobah = self.koobah
        if koobah and koobah.crossbow and not koobah.alive:
            self.dropped = koobah.crossbow.drop()
            koobah.crossbow = None
            self.take.available = True
            self.mission.tell("Koobah is dead. Your crossbow lies beside him.", 4.0)

    def take_back(self):
        self.dropped.removeNode()
        self.dropped = None
        self.mission.hero.receive_crossbow()
