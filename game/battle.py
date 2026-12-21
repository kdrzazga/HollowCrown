import math
import random

from game.enemy import BribedGuard, Dog, Rebel, RebelDog, Sentry
from game.pathways import Pathways


class Battle:
    def __init__(self, level, lighting, sight, hero):
        self.level = level
        self.lighting = lighting
        self.sight = sight
        self.hero = hero
        self.pathways = {tall: Pathways(level, sight, tall) for tall in (True, False)}
        self.detours = self.pathways
        self.chance = random.Random(5)
        self.hunting_distance = 30.0
        self.alarm_distance = 9.0
        self.hidden_penalty = 6.0
        self.loyalty = 0.7
        self.shortest_surprise, self.longest_surprise = 2.0, 4.0
        self.shortest_start, self.longest_start = 0.8, 1.8
        self.choice_interval = 0.4
        self.due_choices, self.next_choice = 0.0, 0
        self.watch_interval, self.since_watch = 0.4, 1.0
        self.decks = {}
        self.rebels, self.dogs, self.allies = [], [], []
        self.choices = {}
        self.healths = {}
        self.house_guards = {}
        self.attackers = set()
        self.dogs_loose = False
        self.stairway = None

    @property
    def enemies(self):
        return [*self.rebels, *self.dogs]

    @property
    def fighters(self):
        return [*self.enemies, *(ally for ally in self.allies if not ally.gone)]

    @property
    def everyone(self):
        return [*self.fighters, self.hero]

    @property
    def watchers(self):
        return [enemy for enemy in self.enemies if enemy.side == "rebels"]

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

    def add_house_rebel(self, character, marker, house):
        self.add_rebel(character, marker)
        self.shut_in(self.rebels[-1], house)

    def add_bribed_guard(self, character, marker, house):
        self.settle(BribedGuard(character, marker, self.level), self.rebels)
        self.shut_in(self.rebels[-1], house)

    def add_fallen(self, character, marker, from_behind):
        self.add_rebel(character, marker)
        self.rebels[-1].lie_dead(from_behind)
        return self.rebels[-1]

    def add_sentry(self, character, marker):
        self.settle(Sentry(character, marker, self.level), self.rebels)
        return self.rebels[-1]

    def add_hunter(self, hunter):
        hunter.start_anywhere(self.chance.random())
        self.lighting.light(hunter.actor, hunter.place)
        self.rebels.append(hunter)

    def add_carrier(self, character, marker, health):
        self.settle(BribedGuard(character, marker, self.level), self.rebels)
        carrier = self.rebels[-1]
        carrier.full_health = carrier.health = health
        carrier.alarmed = carrier.loose = True
        return carrier

    def add_dead_rebel(self, character, marker, house, from_behind):
        self.add_house_rebel(character, marker, house)
        self.rebels[-1].lie_dead(from_behind)

    def add_house_dog(self, character, marker, house):
        self.add_dog(character, marker)
        self.shut_in(self.dogs[-1], house)

    def shut_in(self, enemy, house):
        enemy.shut_in = True
        enemy.actor.hide()
        self.house_guards.setdefault(house, []).append(enemy)

    def open_house(self, house):
        for guard in self.house_guards.get(house, []):
            guard.shut_in = False
            guard.alarmed = guard.loose = True
            guard.surprise = self.chance.uniform(self.shortest_start, self.longest_start)
            self.lighting.light(guard.actor, guard.place)

    @property
    def targets(self):
        return [enemy for enemy in self.enemies if enemy.alive and not enemy.shut_in]

    @property
    def hero_hunted(self):
        return any(enemy.alive and rival is self.hero for enemy, rival in self.choices.items())

    def add_dog(self, character, marker):
        self.settle(Dog(character, marker, self.level), self.dogs)

    def add_rebel_dog(self, character, marker):
        self.settle(RebelDog(character, marker, self.level), self.dogs)

    def add_ally(self, ally):
        self.settle(ally, self.allies)

    def settle(self, enemy, company):
        self.dress(enemy.character)
        enemy.start_anywhere(self.chance.random())
        self.lighting.light(enemy.actor, enemy.place)
        company.append(enemy)

    def release_dogs(self):
        self.dogs_loose = True
        for dog in self.dogs:
            dog.loose = dog.loose or not dog.shut_in
        for rebel in self.rebels:
            rebel.surprise = self.chance.uniform(self.shortest_surprise, self.longest_surprise)

    def plan_detours(self, center, reach, places):
        self.detours = {tall: pathways.rebuilt_around(center, reach, places) for tall, pathways in self.pathways.items()}

    def take_detours(self):
        self.pathways = self.detours

    def may_attack(self, enemy):
        return enemy in self.attackers

    def rivals_of(self, enemy):
        foes = [other for other in self.everyone if other.side != enemy.side and self.at_large(other)]
        if enemy.dominated:
            return foes
        if enemy.side == "crown":
            return enemy.picks(foes)
        if enemy.side == "wild":
            return foes if enemy.loose else []
        return foes if enemy.alarmed else [foe for foe in foes if foe.side == "wild"]

    def at_large(self, fighter):
        if fighter is self.hero:
            return True
        return fighter.loose if fighter.side == "wild" else not fighter.shut_in

    def choose_rivals(self, dt):
        enemies = self.fighters
        self.due_choices = min(len(enemies), self.due_choices + len(enemies) * dt / self.choice_interval)
        while self.due_choices >= 1:
            self.due_choices -= 1
            self.next_choice = (self.next_choice + 1) % len(enemies)
            enemy = enemies[self.next_choice]
            self.choices[enemy] = self.easiest_rival(enemy) if enemy.alive and not enemy.shut_in else None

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
            if rival.alive and distance < max(self.hunting_distance, enemy.tracking_distance):
                yield distance * (self.loyalty if rival is self.choices.get(enemy) else 1.0), rival

    def choose_attackers(self):
        groups = {}
        for enemy, rival in self.choices.items():
            if rival and enemy.exposed:
                groups.setdefault(rival, []).append(enemy)
        self.attackers = set()
        for rival, group in groups.items():
            group.sort(key=lambda enemy: enemy.distance_to(rival.place))
            self.attackers.update(group[:rival.attackers_at_once])

    def spread_alarm(self, witness):
        for rebel in self.watchers:
            if rebel is witness or (rebel.distance_to(witness.place) < self.alarm_distance and self.sight.sees(rebel.place, witness.place)):
                rebel.alarmed = True

    def watch_for_hero(self):
        strangers = [*([] if self.hero.concealed else [self.hero]), *self.allies]
        for rebel in self.watchers:
            if rebel.alive and not rebel.alarmed and any(rebel.notices(stranger, self.sight) for stranger in strangers):
                self.spread_alarm(rebel)

    def strike(self):
        self.hero.strike([*self.rebels, *(dog for dog in self.dogs if dog.loose)], self.sight)
        for rebel in self.watchers:
            if rebel.health < self.healths.get(rebel, rebel.full_health) and not rebel.alarmed:
                self.spread_alarm(rebel)
        for enemy in self.fighters:
            enemy.strike(self.rivals_of(enemy), self.sight)
        self.healths = {rebel: rebel.health for rebel in self.watchers}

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
        for enemy in self.fighters:
            self.advance_enemy(enemy, dt)

    def advance_enemy(self, enemy, dt):
        if enemy.shut_in:
            return
        rival = self.choices.get(enemy)
        if rival and not rival.alive:
            rival = self.choices[enemy] = None
        hidden = enemy.distance_to(self.hero.place) > enemy.visible_distance
        if hidden:
            enemy.actor.hide()
        else:
            enemy.actor.show()
        if enemy.settled or (hidden and not rival and enemy.alive):
            return
        enemy.advance(dt, rival, self)
        if rival or enemy in self.allies:
            self.lighting.light(enemy.actor, enemy.place)

    def remove(self):
        for enemy in (*self.enemies, *self.allies):
            enemy.remove()
