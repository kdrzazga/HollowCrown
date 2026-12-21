from game.combatant import Blow, Combatant


class Brawler(Combatant):
    def __init__(self, person, chance):
        blows = {"slash": Blow(16, 1.60, 50), "stab": Blow(20, 1.70, 30), "flurry": Blow(12, 1.65, 45)}
        super().__init__(person.character, 60.0, blows)
        self.person = person
        self.chance = chance
        self.near, self.running_distance = 1.30, 3.0
        self.attack_angle, self.walking_angle = 22.0, 65.0
        self.shortest_rest, self.longest_rest = 0.7, 1.8
        self.hurt_rest, self.rest = 0.35, 0.0
        person.move("idle")
        person.character.gesture = None

    @property
    def place(self):
        return self.person.place

    @property
    def facing(self):
        return self.person.heading

    def receive(self, blow, attacker):
        striking = "hit" in self.character.open_windows
        self.lose_health(blow.damage, attacker)
        if self.alive and not striking:
            self.character.interrupt()
            self.character.action = None
            self.rest = max(self.rest, self.hurt_rest)

    def nearest(self, brawlers):
        rivals = [other for other in brawlers if other is not self and other.alive]
        return min(rivals, key=lambda other: self.distance_to(other.place), default=None)

    def advance(self, dt, brawlers):
        self.rest = max(0.0, self.rest - dt)
        rival = self.nearest(brawlers) if self.alive else None
        if self.alive:
            self.act(rival)
        self.person.advance(dt, rival.place if rival else None)
        self.recoil.advance(dt)
        self.actor.setP(self.recoil.lean)

    def act(self, rival):
        if self.character.action:
            return
        if not rival:
            self.person.move("idle")
            if self.character.armed:
                self.character.toggle_sword()
        elif not self.character.armed:
            self.person.move("idle")
            self.character.toggle_sword()
        else:
            self.attack(rival)

    def attack(self, rival):
        distance, bearing = self.distance_to(rival.place), abs(self.bearing(rival.place))
        if distance > self.near:
            gait = "run" if distance > self.running_distance else "walk"
            self.person.move(gait if bearing < self.walking_angle else "idle")
            return
        self.person.move("idle")
        if not self.rest and bearing < self.attack_angle:
            self.character.perform(self.chance.choice(list(self.blows)))
            self.rest = self.chance.uniform(self.shortest_rest, self.longest_rest)


class Brawl:
    def __init__(self, people, sight, chance):
        self.brawlers = [Brawler(person, chance) for person in people]
        self.sight = sight
        self.aftermath = 5.0

    @property
    def living(self):
        return [brawler for brawler in self.brawlers if brawler.alive]

    @property
    def place(self):
        return self.living[0].place

    @property
    def over(self):
        return self.aftermath <= 0

    def advance(self, dt):
        for brawler in self.brawlers:
            brawler.strike([other for other in self.brawlers if other is not brawler], self.sight)
        for brawler in self.brawlers:
            brawler.advance(dt, self.brawlers)
        if len(self.living) == 1:
            self.aftermath -= dt
