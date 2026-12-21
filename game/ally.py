from panda3d.core import CollisionCapsule

from game.combatant import Blow
from game.enemy import Enemy, SwordBearer
from game.orders import Order


class Ally(SwordBearer, Enemy):
    def __init__(self, character, marker, level):
        blows = {"cut": Blow(22, 1.75, 65), "thrust": Blow(22, 1.95, 25), "lunge": Blow(36, 2.35, 25, heavy=True)}
        super().__init__(character, marker, level, 140.0, blows, CollisionCapsule(0, 0, 0.35, 0, 0, 1.45, 0.28), tall=True)
        self.side = "crown"
        self.unaware_factor = 1.0
        self.attack_rest = 1.6
        self.greeting_distance = 9.0
        self.blocking_distance, self.blocking_chance = 2.4, 0.5
        self.seen_attack = None
        self.calm, self.sheathing_time = 0.0, 4.0
        self.order = None
        self.gone = False
        self.answers_to_hero = True

    @property
    def threatening(self):
        return self.character.armed or self.character.action == "draw"

    @property
    def needs_room(self):
        return self.order is not None

    def take_order(self, order):
        self.order = order
        self.obstacle.stash()

    def picks(self, foes):
        return self.order.picks(foes) if self.order else []

    def leave(self):
        self.gone = True
        self.actor.hide()

    def attend(self, dt, place):
        self.character.set_gait("idle")
        self.turn_to(place, dt)
        self.character.advance(dt)
        self.place_actor()

    def lower_weapon(self):
        if self.order and self.order.storming:
            self.ready_weapon()
        elif self.character.armed and not self.character.action and self.calm > self.sheathing_time:
            self.character.toggle_sword()

    def act(self, dt, battle):
        self.calm = 0.0 if self.rival else self.calm + dt
        super().act(dt, battle)
        if self.rival:
            self.watch_rival(battle)
        elif not self.character.action:
            self.follow_order(dt, battle)

    def watch_rival(self, battle):
        attack = self.rival.character.action if self.rival.character.action in self.rival.blows else None
        fresh, self.seen_attack = attack is not None and attack != self.seen_attack, attack
        ready = fresh and self.character.armed and not self.character.action and self.distance_to(self.rival.place) < self.blocking_distance
        if ready and battle.chance.random() < self.blocking_chance:
            self.character.perform("block")

    def follow_order(self, dt, battle):
        hero = battle.hero
        goal = (self.order or Order()).goal(self, hero, battle)
        if goal is not None:
            self.walk_to(self.step_towards(goal, dt, battle), self.distance_to(goal), dt)
        elif self.distance_to(hero.place) < self.greeting_distance and not self.order:
            self.turn_to(hero.place, dt)

    def step_towards(self, goal, dt, battle):
        if self.order and self.order.headlong:
            return goal
        self.look_ahead(goal, dt, battle)
        return self.next_place(goal, dt, battle)
