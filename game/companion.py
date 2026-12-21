from game.ally import Ally
from game.combatant import Blow
from game.enemy import Enemy
from game.orders import StayBehind, StayClose


class Companion(Ally):
    def __init__(self, character, marker, level, health, blows):
        super().__init__(character, marker, level)
        self.full_health = self.health = health
        self.blows = blows
        self.visible_distance = 75.0
        self.take_order(StayClose())
        self.can_carry_crossbow = False
        self.crossbow = None
        self.sheltered = False

    def receive(self, blow, attacker):
        if not self.sheltered:
            super().receive(blow, attacker)


class UnboundCompanion(Companion):
    def __init__(self, character, marker, level):
        blows = {"swing": Blow(20, 1.60, 60), "smash": Blow(28, 1.60, 30), "jab": Blow(14, 1.65, 25)}
        super().__init__(character, marker, level, 45.0, blows)

    def ready_weapon(self):
        Enemy.ready_weapon(self)

    def lower_weapon(self):
        Enemy.lower_weapon(self)


class RearguardCompanion(UnboundCompanion):
    def __init__(self, character, marker, level):
        super().__init__(character, marker, level)
        self.sheltered = True
        self.take_order(StayBehind())


class KoobahCompanion(Companion):
    def __init__(self, character, marker, level):
        strength = 3
        blows = {"slash": Blow(20 * strength, 1.60, 50), "stab": Blow(28 * strength, 1.70, 30), "flurry": Blow(14 * strength, 1.65, 45)}
        super().__init__(character, marker, level, 45.0 * strength, blows)
        self.can_carry_crossbow = True
        self.hunting_reach, self.shooting_reach, self.leash = 40.0, 20.0, 30.0

    def take_crossbow(self, crossbow):
        self.crossbow = crossbow

    def act(self, dt, battle):
        if self.crossbow and not self.character.action and self.hunt_with_crossbow(dt, battle):
            return
        super().act(dt, battle)

    def crossbow_target(self, battle):
        if self.rival and self.rival.alive:
            return self.rival
        foes = [
            foe for foe in battle.enemies
            if foe.alive and foe.side != self.side and battle.at_large(foe)
            and self.distance_to(foe.place) < self.hunting_reach and battle.sight.sees(self.place, foe.place)
        ]
        return min(foes, key=lambda foe: self.distance_to(foe.place), default=None)

    def hunt_with_crossbow(self, dt, battle):
        target = self.crossbow_target(battle)
        if not target or self.distance_to(battle.hero.place) > self.leash:
            return False
        distance = self.distance_to(target.place)
        if distance < self.crossbow.melee_distance:
            return False
        self.calm = 0.0
        self.character.set_gait("idle")
        if self.character.armed:
            self.character.toggle_sword()
        elif distance < self.shooting_reach and self.crossbow.wants_to_shoot(target, battle.sight):
            self.crossbow.shoot(target, dt)
        else:
            self.look_ahead(target.place, dt, battle)
            self.walk_to(self.next_place(target.place, dt, battle), distance, dt)
        return True

    def advance(self, dt, rival, battle):
        super().advance(dt, rival, battle)
        if self.crossbow:
            self.crossbow.advance(dt, battle)

    def receive(self, blow, attacker):
        super().receive(Blow(blow.damage, blow.reach, blow.half_angle, tricky=blow.tricky, ranged=blow.ranged), attacker)

    def watch_rival(self, battle):
        return
