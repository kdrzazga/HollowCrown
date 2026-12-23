from game.plot import Plot


class Couple:
    def __init__(self, lord, lady, chance, pastimes=None):
        self.people = lord, lady
        self.chance = chance
        self.until_next = chance.uniform(0.0, 4.0)
        self.pastimes = pastimes or (("dance", "dance"), ("dance", "dance"), ("bow", "curtsey"), ("talk", "titter"), ("whisper", "titter"), ("titter", "talk"))
        self.visited = None
        self.secretive = False

    def advance(self, dt, frightened, hero_place):
        for person, other in (self.people, self.people[::-1]):
            person.advance(dt, hero_place if person is self.visited else other.place)
        if frightened:
            self.panic()
        elif not self.visited and not self.secretive:
            self.pass_time(dt)

    def panic(self):
        for person in self.people:
            fear = "cower" if "cower" in person.character.gestures else "refuse"
            if person.character.gesture != fear:
                person.character.perform(fear)

    def pass_time(self, dt):
        if any(person.character.gesture for person in self.people):
            return
        self.until_next -= dt
        if self.until_next <= 0:
            self.until_next = self.chance.uniform(0.2, 2.5)
            for person, gesture in zip(self.people, self.chance.choice(self.pastimes)):
                person.character.perform(gesture)


class Guests(Plot):
    def __init__(self, couples, mission):
        self.couples, self.mission = couples, mission
        for couple in couples:
            for person in couple.people:
                person.appear()

    def advance(self, dt, intent):
        for couple in self.couples:
            couple.advance(dt, self.mission.masquerade.alarm_raised, self.mission.hero.place)

    def remove(self):
        for couple in self.couples:
            for person in couple.people:
                person.remove()


class Kitchen(Plot):
    def __init__(self, mission, cooks):
        self.mission, self.cooks = mission, cooks
        self.x, self.y = (28.0, 38.0), (16.0, 24.0)
        self.scream_seconds = 0.8
        self.since_seen = 0.0
        for cook in cooks:
            cook.appear()

    @property
    def trespassed(self):
        place = self.mission.player.body.getPos()
        return self.x[0] < place.x < self.x[1] and self.y[0] < place.y < self.y[1]

    def advance(self, dt, intent):
        masquerade = self.mission.masquerade
        hero = self.mission.player.body.getPos()
        for cook in self.cooks:
            cook.advance(dt, hero if self.trespassed else None)
            if masquerade.alarm_raised and cook.character.gesture != "cower":
                cook.character.perform("cower")
        if self.trespassed and not masquerade.alarm_raised:
            self.since_seen += dt
            if self.since_seen > self.scream_seconds:
                masquerade.raise_alarm("Cook: Thief! Thief in my kitchen! Ring the bell!")

    def remove(self):
        for cook in self.cooks:
            cook.remove()
