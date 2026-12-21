from game.ally import Ally
from game.combatant import Blow
from game.enemy import Enemy
from game.orders import StayClose


class Companion(Ally):
    def __init__(self, character, marker, level, health, blows):
        super().__init__(character, marker, level)
        self.full_health = self.health = health
        self.blows = blows
        self.visible_distance = 75.0
        self.take_order(StayClose())
        self.can_carry_crossbow = False
        self.crossbow = None


class UnboundCompanion(Companion):
    def __init__(self, character, marker, level):
        blows = {"swing": Blow(20, 1.60, 60), "smash": Blow(28, 1.60, 30), "jab": Blow(14, 1.65, 25)}
        super().__init__(character, marker, level, 45.0, blows)

    def ready_weapon(self):
        Enemy.ready_weapon(self)

    def lower_weapon(self):
        Enemy.lower_weapon(self)


class KoobahCompanion(Companion):
    def __init__(self, character, marker, level):
        strength = 3
        blows = {"slash": Blow(20 * strength, 1.60, 50), "stab": Blow(28 * strength, 1.70, 30), "flurry": Blow(14 * strength, 1.65, 45)}
        super().__init__(character, marker, level, 45.0 * strength, blows)
        self.can_carry_crossbow = True

    def take_crossbow(self, crossbow):
        self.crossbow = crossbow

    def act(self, dt, battle):
        if self.crossbow and self.rival and not self.character.action and self.crossbow.wants_to_shoot(self.rival, battle.sight):
            self.calm = 0.0
            self.character.set_gait("idle")
            if self.character.armed:
                self.character.toggle_sword()
            else:
                self.crossbow.shoot(self.rival, dt)
            return
        super().act(dt, battle)

    def advance(self, dt, rival, battle):
        super().advance(dt, rival, battle)
        if self.crossbow:
            self.crossbow.advance(dt, battle)

    def receive(self, blow, attacker):
        super().receive(Blow(blow.damage, blow.reach, blow.half_angle, tricky=blow.tricky, ranged=blow.ranged), attacker)

    def watch_rival(self, battle):
        return
