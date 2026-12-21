from panda3d.core import CollisionCapsule, Point3, Vec3

from game.archery import first_struck
from game.combatant import Blow, Combatant
from game.enemy import Enemy, PostKeeper, SwordBearer


class Prey(Combatant):
    def __init__(self, person, hunter):
        super().__init__(person.character, 40.0, {})
        self.person, self.hunter = person, hunter
        self.width, self.height = 0.36, 1.70
        self.age, self.since_death, self.falling_time = 0.0, 0.0, 6.0
        person.move("idle")
        person.character.gesture = None

    @property
    def exposed(self):
        return self.alive

    @property
    def place(self):
        return self.person.place

    @property
    def facing(self):
        return self.person.heading

    def receive(self, blow, attacker):
        self.lose_health(blow.damage, attacker)

    def advance(self, dt):
        self.age += dt
        if not self.alive:
            self.since_death += dt
        if self.since_death > self.falling_time:
            return
        if self.alive and not self.character.gesture:
            self.character.perform("cower")
        self.person.advance(dt, self.hunter.place if self.alive else None)
        self.recoil.advance(dt)
        self.actor.setP(self.recoil.lean)


class GateHunter(PostKeeper, Enemy):
    def __init__(self, character, marker, level, health, blows, raids):
        super().__init__(character, marker, level, health, blows, CollisionCapsule(0, 0, 0.35, 0, 0, 1.55, 0.30), tall=True)
        self.raids = raids
        self.alarmed = self.loose = True
        self.unaware_factor = 1.0
        self.visible_distance = 120.0
        self.longest_chase = 45.0
        self.prey = None
        self.keep_this_post()

    def knows(self, rival):
        return self.raids.enraged

    def receive(self, blow, attacker):
        if attacker is self.raids.hero:
            self.raids.provoke()
        super().receive(blow, attacker)

    def lose_health(self, damage, attacker):
        self.recoil.hit(damage)

    def crush(self):
        self.recoil.hit(self.health)

    def engages(self, rival, hero):
        raise NotImplementedError

    def fight(self, dt, battle):
        super().act(dt, battle)

    def follow_through(self, dt):
        self.turn_to(self.prey.place, dt / 2)

    def act(self, dt, battle):
        if self.rival and (self.raids.enraged or self.engages(self.rival, battle.hero)):
            self.spare_prey()
            self.fight(dt, battle)
            return
        self.character.set_gait("idle")
        if self.prey:
            self.strike([self.prey], battle.sight)
        if self.character.action:
            if self.prey:
                self.follow_through(dt)
            return
        self.settle_raid()
        if self.prey:
            self.slay(dt, battle)
            return
        quarry = self.raids.quarry(self, battle.sight)
        if quarry:
            self.hunt(quarry, dt, battle)
        else:
            self.watch(dt, battle)

    def settle_raid(self):
        if not self.prey:
            return
        if not self.prey.alive:
            self.prey = None
            self.raids.rest(self)
        elif self.prey.age > self.longest_chase:
            self.spare_prey()

    def spare_prey(self):
        self.prey = None

    def can_take(self, person, sight):
        return True

    def watch(self, dt, battle):
        if self.rival and self.distance_to(self.post) < self.post_reach:
            self.turn_to(self.rival.place, dt)
        else:
            self.keep_post(dt, battle)


class HammerHunter(GateHunter):
    def __init__(self, character, marker, level, raids):
        blows = {"slam": Blow(45, 2.05, 35, heavy=True), "sweep": Blow(30, 2.10, 75)}
        super().__init__(character, marker, level, 200.0, blows, raids)
        self.height, self.width = 2.0, 0.42
        self.near, self.waiting_distance = 1.65, 2.8
        self.seizing_distance, self.guarded_distance = 6.0, 4.0

    def engages(self, rival, hero):
        return rival is not hero or self.raids.outside(hero.place) or self.distance_to(hero.place) < self.guarded_distance

    def hunt(self, person, dt, battle):
        if self.distance_to(person.place) < self.seizing_distance:
            self.prey = self.raids.seize(person, self)
        self.march(person.place, dt, battle)

    def slay(self, dt, battle):
        self.ready_weapon()
        place = self.prey.place
        if self.distance_to(place) > self.near:
            self.march(place, dt, battle)
            return
        self.turn_to(place, dt)
        if not self.rest and abs(self.bearing(place)) < self.attack_angle:
            self.attack(self.distance_to(place), battle)


class CrossbowHunterAtGate(SwordBearer, GateHunter):
    def __init__(self, character, marker, level, raids):
        blows = {"cut": Blow(22, 1.75, 60), "thrust": Blow(22, 1.90, 25), "lunge": Blow(34, 2.30, 25, heavy=True)}
        super().__init__(character, marker, level, 120.0, blows, raids)
        self.height = 1.80
        self.tracking_distance = 34.0
        self.shooting_range = 40.0
        self.sword_distance = 3.2
        self.bolt_at_hero, self.bolt_at_prey = Blow(22, 60, 180, ranged=True), Blow(45, 60, 180, ranged=True)
        self.shortest_pause, self.longest_pause = 1.5, 3.0
        self.steady_angle = 4.0
        self.aim_share = 0.6
        self.eyes = Vec3(0, 0, 1.6)
        self.character.bolt.speed, self.character.bolt.reach = 38.0, 60.0

    def engages(self, rival, hero):
        return rival is not hero or not hero.concealed or self.distance_to(hero.place) < self.sword_distance

    def fight(self, dt, battle):
        if self.distance_to(self.rival.place) < self.sword_distance:
            super().fight(dt, battle)
            return
        self.character.set_gait("idle")
        if self.character.action or self.in_line_of_fire(self.rival, battle.sight):
            self.shoot(self.rival, dt, battle)
        else:
            self.march(self.rival.place, dt, battle)

    def in_line_of_fire(self, target, sight):
        aim = target.place + Vec3(0, 0, target.height * self.aim_share)
        return self.distance_to(target.place) < self.shooting_range and sight.clear(self.place + self.eyes, aim)

    def can_take(self, person, sight):
        return self.distance_to(person.place) < self.shooting_range and sight.sees(self.place, person.place)

    def hunt(self, person, dt, battle):
        self.prey = self.raids.seize(person, self)

    def slay(self, dt, battle):
        self.shoot(self.prey, dt, battle)

    def follow_through(self, dt):
        self.aim(self.prey, dt)

    def aim(self, target, dt):
        self.turn_to(target.place, dt)
        self.character.bolt.target = Point3(target.place + Vec3(0, 0, target.height * self.aim_share))

    def shoot(self, target, dt, battle):
        self.aim(target, dt)
        if self.character.action:
            return
        if not self.character.loaded:
            self.character.request("reload")
        elif not self.rest and abs(self.bearing(target.place)) < self.steady_angle and battle.sight.clear(self.place + self.eyes, self.character.bolt.target):
            self.character.request("shoot")
            self.rest = battle.chance.uniform(self.shortest_pause, self.longest_pause)

    def watch(self, dt, battle):
        self.character.request("take_crossbow")
        super().watch(dt, battle)

    def advance(self, dt, rival, battle):
        super().advance(dt, rival, battle)
        bolt = self.character.bolt
        if bolt.flown is None:
            return
        start, end = bolt.last_place, bolt.flight.getPos()
        stop = battle.sight.first_hit(start, end)
        targets = [foe for foe in battle.rivals_of(self) if foe.alive]
        if self.prey and self.prey.alive:
            targets.append(self.prey)
        struck, _ = first_struck(start, stop, targets)
        if struck:
            struck.receive(self.bolt_at_prey if struck is self.prey else self.bolt_at_hero, self)
        if struck or stop != end:
            bolt.put_away()
