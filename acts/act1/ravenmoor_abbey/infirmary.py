import math
import random

from panda3d.core import Vec3

from game.combatant import Recoil
from game.laid_body import LaidBody
from game.plot import Plot
from game.unarmed import Unarmed
from game.usable import Usable


class Patient(LaidBody):
    def __init__(self, character, pose, marker, level, lighting):
        super().__init__(character, pose, marker, level, lighting)
        self.width, self.height = 0.75, 0.55
        self.recoil = Recoil(self.actor)
        self.depth = self.actor.getSy()
        self.breath_depth, self.breath_pace = 0.035, 1.7
        self.breathing = self.middle.x + self.middle.y
        self.dead = False

    @property
    def place(self):
        return self.middle

    @property
    def exposed(self):
        return not self.dead

    def receive(self, blow, attacker):
        self.dead = True
        self.recoil.hit(blow.damage)

    def advance(self, dt):
        self.recoil.advance(dt)
        if not self.dead:
            self.breathing += self.breath_pace * dt
            self.actor.setSy(self.depth * (1 + self.breath_depth * math.sin(self.breathing)))


class Resident(Unarmed):
    def __init__(self, character, marker, level, lighting, habits, chance):
        super().__init__(character, marker, level, lighting)
        self.habits = habits
        self.chance = chance
        self.shortest_pause, self.longest_pause = 1.0, 4.0
        self.pause = chance.uniform(0.0, self.longest_pause)
        self.afraid = False
        self.appear()

    def advance(self, dt, watched=None):
        if not self.dead and not self.character.gesture:
            self.pause -= dt
            if self.afraid or self.pause < 0:
                self.character.perform("cower" if self.afraid else self.chance.choice(self.habits))
                self.pause = self.chance.uniform(self.shortest_pause, self.longest_pause)
        super().advance(dt, watched)

    def take_fright(self):
        if not self.afraid:
            self.afraid = True
            self.character.gesture = None


class Infirmary(Plot):
    def __init__(self, mission, patients, residents, carer, crates):
        self.mission = mission
        self.patients, self.residents = patients, residents
        self.carer = carer
        self.chance = random.Random(11)
        self.fright_distance = 8.0
        self.visible_distance = 32.0
        self.murder_points = -10
        self.counted = set()
        self.words = [
            "They came from the docks on foot. The Church had no bottle for them, so we found some ourselves.",
            "One spoonful each, morning and night. Some of them can close their hands again.",
            "If you came for the Mercy, knight, you will have to take it from their mouths.",
        ]
        self.speaking_time = 6.0
        self.since_words = self.speaking_time
        self.spoken = 0
        self.mercy_seen = False
        self.crates = crates
        self.noticing_distance = 7.0
        self.talk = Usable("E     speak to the woman", carer.place + Vec3(0, 0, 1.2), self.speak)
        self.usables = [self.talk]

    @property
    def people(self):
        return [*self.patients, *self.residents]

    @property
    def targets(self):
        return [person for person in self.people if person.exposed]

    @property
    def understood(self):
        return self.mercy_seen and (self.spoken > 0 or self.carer.dead or self.carer.afraid)

    @property
    def silent(self):
        return self.since_words >= self.speaking_time

    def sees_mercy(self):
        eyes = self.mission.player.eyes
        near = (self.crates - eyes).length() < self.noticing_distance
        self.mercy_seen = self.mercy_seen or (near and self.mission.battle.sight.clear(eyes, self.crates))
        return self.mercy_seen

    def speak(self):
        self.mission.tell(f"Woman: {self.words[self.spoken % len(self.words)]}", self.speaking_time)
        self.spoken += 1
        self.since_words = 0.0

    def sees_threat(self, person):
        hero = self.mission.hero
        near = hero.alive and hero.threatening and person.distance_to(hero.place) < self.fright_distance
        return near and self.mission.battle.sight.sees(person.place, hero.place)

    def advance(self, dt, intent):
        hero = self.mission.hero
        self.since_words += dt
        self.talk.available = self.carer.exposed and not self.carer.afraid and self.since_words > self.speaking_time
        if (self.carer.place - hero.place).length() > self.visible_distance:
            self.show_people(False)
            return
        self.show_people(True)
        hero.strike(self.targets, self.mission.battle.sight)
        self.count_murders()
        for person in self.residents:
            if not person.afraid and not person.dead and self.sees_threat(person):
                person.take_fright()
        for person in self.people:
            person.advance(dt)

    def show_people(self, visible):
        for person in self.people:
            person.actor.show() if visible else person.actor.hide()

    def count_murders(self):
        for person in self.people:
            if person.dead and person not in self.counted:
                self.counted.add(person)
                self.mission.experience.earn("Helpless people killed ({})", self.murder_points)
                self.mission.tell("They carried no weapon.")
                for witness in self.residents:
                    if not witness.dead:
                        witness.take_fright()

    def remove(self):
        for person in self.people:
            person.remove()
