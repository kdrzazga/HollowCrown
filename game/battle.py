import math
import random

from game.enemy import Dog, Rebel
from game.pathways import Pathways


class Battle:
    def __init__(self, level, lighting, sight, hero):
        self.level = level
        self.lighting = lighting
        self.sight = sight
        self.hero = hero
        self.pathways = {tall: Pathways(level, sight, tall) for tall in (True, False)}
        self.chance = random.Random(5)
        self.visible_distance = 40.0
        self.hunting_distance = 30.0
        self.alarm_distance = 9.0
        self.hidden_penalty = 6.0
        self.loyalty = 0.7
        self.shortest_surprise, self.longest_surprise = 2.0, 4.0
        self.attackers_at_once = 2
        self.choice_interval = 0.4
        self.due_choices, self.next_choice = 0.0, 0
        self.watch_interval, self.since_watch = 0.4, 1.0
        self.decks = {}
        self.rebels, self.dogs = [], []
        self.choices = {}
        self.attackers = set()
        self.dogs_loose = False

    @property
    def enemies(self):
        return [*self.rebels, *self.dogs]

    @property
    def everyone(self):
        return [*self.enemies, self.hero]

    def dress(self, character):
        wardrobe = character.wardrobe
        wardrobe.wear(**{kind: self.deal(character.name, kind, wardrobe.options(kind)) for kind in wardrobe.worn})

    def deal(self, name, kind, options):
        deck = self.decks.setdefault((name, kind), [])
        if not deck:
            deck += self.chance.sample(options, len(options))
        return deck.pop()

    def add_rebel(self, character, marker):
        self.settle(Rebel(character, marker, self.level), self.rebels)

    def add_dog(self, character, marker):
        self.settle(Dog(character, marker, self.level), self.dogs)

    def settle(self, enemy, company):
        self.dress(enemy.character)
        enemy.start_anywhere(self.chance.random())
        self.lighting.light(enemy.actor, enemy.place)
        company.append(enemy)

    def release_dogs(self):
        self.dogs_loose = True
        for rebel in self.rebels:
            rebel.surprise = self.chance.uniform(self.shortest_surprise, self.longest_surprise)

    def may_attack(self, enemy):
        return enemy in self.attackers

    def rivals_of(self, enemy):
        if enemy in self.dogs:
            return [*self.rebels, self.hero] if self.dogs_loose else []
        rivals = list(self.dogs) if self.dogs_loose else []
        return [*rivals, self.hero] if enemy.alarmed else rivals

    def choose_rivals(self, dt):
        enemies = self.enemies
        self.due_choices = min(len(enemies), self.due_choices + len(enemies) * dt / self.choice_interval)
        while self.due_choices >= 1:
            self.due_choices -= 1
            self.next_choice = (self.next_choice + 1) % len(enemies)
            enemy = enemies[self.next_choice]
            self.choices[enemy] = self.easiest_rival(enemy) if enemy.alive else None

    def easiest_rival(self, enemy):
        easiest, least_effort = None, math.inf
        for effort, rival in sorted(self.efforts(enemy), key=lambda pair: pair[0]):
            if effort >= least_effort:
                break
            seen = self.sight.sees(enemy.place, rival.place)
            if not seen and not enemy.knows(rival):
                continue
            effort += 0.0 if seen else self.hidden_penalty
            if effort < least_effort:
                easiest, least_effort = rival, effort
        return easiest

    def efforts(self, enemy):
        for rival in self.rivals_of(enemy):
            distance = enemy.distance_to(rival.place)
            if rival.alive and distance < self.hunting_distance:
                yield distance * (self.loyalty if rival is self.choices.get(enemy) else 1.0), rival

    def choose_attackers(self):
        groups = {}
        for enemy, rival in self.choices.items():
            if rival and enemy.exposed:
                groups.setdefault(rival, []).append(enemy)
        self.attackers = set()
        for rival, group in groups.items():
            group.sort(key=lambda enemy: enemy.distance_to(rival.place))
            self.attackers.update(group[:self.attackers_at_once])

    def spread_alarm(self, witness):
        for rebel in self.rebels:
            if rebel is witness or (rebel.distance_to(witness.place) < self.alarm_distance and self.sight.sees(rebel.place, witness.place)):
                rebel.alarmed = True

    def watch_for_hero(self):
        for rebel in self.rebels:
            if rebel.alive and not rebel.alarmed and rebel.notices(self.hero, self.sight):
                self.spread_alarm(rebel)

    def strike(self):
        healths = {rebel: rebel.health for rebel in self.rebels}
        self.hero.strike(self.enemies if self.dogs_loose else self.rebels, self.sight)
        for rebel, health in healths.items():
            if rebel.health < health and not rebel.alarmed:
                self.spread_alarm(rebel)
        for enemy in self.enemies:
            enemy.strike(self.rivals_of(enemy), self.sight)

    def advance(self, dt):
        if self.hero.take_new_attack():
            for rebel in self.rebels:
                rebel.foresee_attack(self.hero, self.chance)
        self.since_watch += dt
        if self.since_watch > self.watch_interval:
            self.since_watch = 0.0
            self.watch_for_hero()
        self.choose_rivals(dt)
        self.choose_attackers()
        self.strike()
        for enemy in self.enemies:
            self.advance_enemy(enemy, dt)

    def advance_enemy(self, enemy, dt):
        rival = self.choices.get(enemy)
        if rival and not rival.alive:
            rival = self.choices[enemy] = None
        hidden = enemy.distance_to(self.hero.place) > self.visible_distance
        if hidden:
            enemy.actor.hide()
        else:
            enemy.actor.show()
        if enemy.settled or (hidden and not rival and enemy.alive):
            return
        enemy.advance(dt, rival, self)
        if rival:
            self.lighting.light(enemy.actor, enemy.place)

    def remove(self):
        for enemy in self.enemies:
            enemy.remove()
