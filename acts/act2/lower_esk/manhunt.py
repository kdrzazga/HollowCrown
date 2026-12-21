from panda3d.core import Point3, Vec3

from game.conversation import Line
from game.gate_hunter import CrossbowHunterAtGate, HammerHunter, Prey
from game.plot import Plot
from game.usable import Usable
from game.voice import Voice


class Raids:
    def __init__(self, crowd, hero, chance):
        self.crowd, self.hero, self.chance = crowd, hero, chance
        self.gate_line, self.farthest_raid, self.street_edge = 3.0, 26.0, 5.0
        self.witness_distance, self.longest_wait = 60.0, 90.0
        self.fewest_victims, self.most_victims = 1, 2
        self.victims_left, self.until_raid, self.victims = {}, {}, {}
        self.prey = []
        self.enraged, self.on_provoked = False, None

    def provoke(self):
        if not self.enraged:
            self.enraged = True
            self.on_provoked()

    def enlist(self, hunter):
        self.victims_left[hunter] = self.chance.randint(self.fewest_victims, self.most_victims)
        self.until_raid[hunter] = self.chance.uniform(6.0, 14.0)
        self.victims[hunter] = 0

    def outside(self, place):
        return place.x < self.gate_line

    def due(self, hunter):
        waited = -self.until_raid[hunter]
        if not self.victims_left[hunter] or waited < 0:
            return False
        return not self.victims[hunter] or waited > self.longest_wait or hunter.distance_to(self.hero.place) < self.witness_distance

    def quarry(self, hunter, sight):
        if self.enraged or not self.due(hunter):
            return None
        within_reach = [person for person in self.crowd.strollers if person.place.x < self.farthest_raid and abs(person.place.y) < self.street_edge and hunter.can_take(person, sight)]
        return min(within_reach, key=lambda person: hunter.distance_to(person.place), default=None)

    def seize(self, person, hunter):
        self.crowd.give_up(person)
        self.prey.append(Prey(person, hunter))
        return self.prey[-1]

    def rest(self, hunter):
        self.victims_left[hunter] -= 1
        self.victims[hunter] += 1
        self.until_raid[hunter] = self.chance.uniform(18.0, 35.0)

    def advance(self, dt):
        for hunter in self.until_raid:
            self.until_raid[hunter] -= dt
        for prey in list(self.prey):
            if prey.alive and prey.hunter.prey is not prey or prey.alive and not prey.hunter.alive:
                self.prey.remove(prey)
                self.crowd.take_back(prey.person)
            else:
                prey.advance(dt)


class Gossip(Usable):
    def __init__(self, manhunt):
        super().__init__("E     ask what is going on", Point3(0), manhunt.gossip_told)
        self.manhunt = manhunt
        self.reach, self.half_angle = 2.4, 40.0
        self.chest = Vec3(0, 0, 1.2)
        self.person = None
        self.available = False

    def in_reach(self, player, sight):
        if not self.available:
            return False
        place = player.body.getPos()
        self.person = min(self.manhunt.neighbours, key=lambda person: (person.place - place).length(), default=None)
        if not self.person:
            return False
        self.place = self.person.place + self.chest
        return super().in_reach(player, sight)


class NewsLines:
    def __init__(self):
        self.sick_names = {"GreyingSick": "Sick man"}

    def ilsen(self):
        return [Line("Brother Ilsen", "Aldren. Two Wardens stand before the gate, one heavy as a bell tower, one with a crossbow. They call your name, and they kill whoever comes near.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def tessaly(self):
        return [Line("Tessaly Ruhn", "Before anything else: two Wardens at the gate. A giant with a hammer and a woman with a crossbow. They want you, and they shoot people to pass the time.", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def oduvar(self):
        return [Line("Master Oduvar", "Bad news first. Hollis and Venn are at the gate. Old iron, both of them. They are killing townsfolk until someone hands you over.", "inspect", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def fury(self):
        return Line("Ser Gunnar Hollis", "There he is! Forget the gate, Mara. We go in, and we don't stop until he is dead.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")

    def sighting(self):
        return Line("Ser Aldren Vey", "Ser Aldren Vey: Gunnar. And Mara. So the Order found me. They hold the only gate, and they are killing people to draw me out.", duration=9.0, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")

    def street(self, character):
        speaker = self.sick_names.get(character.name, character.name)
        return [
            Line(speaker, "Two Wardens at the gate! They kill anyone who goes near. They are looking for a man called Vey.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(speaker, "Stay away from the gate! A giant with a hammer, and a woman with a crossbow. They don't even ask your name.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(speaker, "Nobody leaves Esk today. Wardens hold the gate, and there's blood on the stones already.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]


class Manhunt(Plot):
    def __init__(self, mission, paper_trail, contacts, gunnar, mara, chance):
        self.mission, self.paper_trail, self.contacts = mission, paper_trail, contacts
        self.gunnar, self.mara = gunnar, mara
        self.lines = NewsLines()
        self.raids = Raids(mission.crowd, mission.hero, chance)
        self.hunters = []
        self.until_arrival = 3.0
        self.safe_side = 6.0
        self.seen, self.heard = False, False
        self.recognising_distance, self.recognising_angle = 40.0, 35.0
        self.voice = Voice(mission.app.loader)
        self.gossip = Gossip(self)
        self.gossip_seconds, self.gossip_rest, self.since_gossip = 7.0, 4.0, 0.0
        self.told = 0
        self.on_arrival = []
        self.raids.on_provoked = self.storm_town
        self.whole_city = 1000.0

    @property
    def here(self):
        return bool(self.hunters)

    @property
    def aware(self):
        return self.here and (self.seen or self.heard or any(not contact.news for contact in self.contacts))

    @property
    def neighbours(self):
        return [*self.mission.townsfolk, *self.mission.crowd.strollers]

    def advance(self, dt, intent):
        if self.here:
            self.advance_gossip(dt)
            if not self.mission.plot.holds_player:
                self.raids.advance(dt)
        elif self.paper_trail.papers_taken:
            self.until_arrival -= dt
            if self.until_arrival <= 0:
                self.arrive()

    def arrive(self):
        level, battle, crowd = self.mission.level, self.mission.battle, self.mission.crowd
        self.hunters = [
            HammerHunter(self.gunnar, level.marker("GateGunnar"), level, self.raids),
            CrossbowHunterAtGate(self.mara, level.marker("GateMara"), level, self.raids),
        ]
        for hunter in self.hunters:
            hunter.actor.show()
            battle.add_hunter(hunter)
            self.raids.enlist(hunter)
        crowd.menaces += self.hunters
        crowd.westmost = self.safe_side
        for contact, news in zip(self.contacts, (self.lines.ilsen(), self.lines.tessaly(), self.lines.oduvar())):
            contact.news = news
        self.gossip.available = True
        for consequence in self.on_arrival:
            consequence()

    def storm_town(self):
        for hunter in self.hunters:
            hunter.tracking_distance = self.whole_city
        self.seen = True
        line = self.lines.fury()
        self.voice.speak(line)
        self.mission.tell(f"{line.speaker}: {line.text}", self.gossip_seconds)

    def gossip_told(self):
        person = self.gossip.person
        lines = self.lines.street(person.character)
        line = lines[self.told % len(lines)]
        self.told += 1
        self.heard = True
        self.since_gossip = 0.0
        if person in self.mission.neighbours:
            person.character.perform("talk")
        self.voice.speak(line)
        self.mission.tell(f"{line.speaker}: {line.text}", self.gossip_seconds)

    def advance_gossip(self, dt):
        self.since_gossip += dt
        if self.since_gossip > self.gossip_rest:
            self.gossip.available = True

    def recognised(self):
        if not self.here or self.seen or self.mission.plot.holds_player:
            return False
        hero = self.mission.hero
        self.seen = any(self.recognises(hero, hunter) for hunter in self.hunters if hunter.alive)
        return self.seen

    def recognises(self, hero, hunter):
        near = hero.distance_to(hunter.place) < self.recognising_distance
        return near and abs(hero.bearing(hunter.place)) < self.recognising_angle and self.mission.battle.sight.sees(hero.place, hunter.place)

    def show(self):
        self.voice.resume()

    def hide(self):
        self.voice.pause()

    def remove(self):
        self.voice.stop()
        if not self.here:
            self.gunnar.actor.cleanup()
            self.mara.actor.cleanup()
