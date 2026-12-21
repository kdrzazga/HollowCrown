import math

from panda3d.core import Vec3

from game.brawl import Brawl
from game.bystander import Bystander
from game.pathways import Pathways


class Stroller(Bystander):
    def __init__(self, character, marker, level, lighting, pause):
        super().__init__(character, marker, level, lighting)
        self.turn_pace = 5.0
        self.arrival = 0.45
        self.walking_angle = 65.0
        self.longest_walk, self.walked = 60.0, 0.0
        self.gestures = "talk", "talk", "give_directions"
        self.route = []
        self.host = None
        self.watched = None
        self.unsociable = 0.0
        self.pause = pause
        self.stage = self.linger
        self.appear()
        self.obstacle.stash()

    @property
    def free(self):
        return self.host is None and self.stage != self.chat

    @property
    def armed(self):
        return "draw" in self.character.clips

    def live(self, dt, crowd):
        self.unsociable = max(0.0, self.unsociable - dt)
        self.stage(dt, crowd)
        self.advance(dt, self.watched)

    def linger(self, dt, crowd):
        self.move("idle")
        self.watched = None
        self.pause -= dt
        if self.pause <= 0 or crowd.disturbed(self.place):
            crowd.plan_walk(self)

    def stroll(self, dt, crowd):
        self.walked += dt
        if self.walked > self.longest_walk or (self.host and crowd.busy_with_hero(self.host)):
            crowd.plan_walk(self)
            return
        if self.route and self.distance_to(self.route[0]) < self.arrival:
            self.route.pop(0)
        if not self.route:
            crowd.arrive(self)
            return
        self.walk_to(self.route[0])

    def chat(self, dt, crowd):
        return

    def walk_to(self, place):
        self.watched = place
        self.move("walk" if abs(self.bearing(place)) < self.walking_angle else "idle")

    def face(self, place, dt):
        self.watched = place
        if not self.character.gesture:
            self.move("idle")

    def set_off(self, route):
        self.route = route
        self.walked = 0.0
        self.stage = self.stroll

    def rest_for(self, seconds):
        self.pause = seconds
        self.stage = self.linger

    def leave_host(self):
        if self.host:
            self.host.visitor = None
            self.host = None


class Host:
    def __init__(self, person, gestures):
        self.person = person
        self.gestures = gestures
        self.visitor = None
        self.talking_distance, self.turn_pace = 1.15, 3.0
        turn = math.radians(person.heading)
        self.spot = person.place + Vec3(-math.sin(turn), math.cos(turn), 0) * self.talking_distance

    @property
    def place(self):
        return self.person.place

    @property
    def character(self):
        return self.person.character

    def face(self, place, dt):
        self.person.heading += self.person.bearing(place) * min(1.0, self.turn_pace * dt)


class Chat:
    def __init__(self, people, chance):
        self.people = people
        self.chance = chance
        self.arrived = [person for person in people if isinstance(person, Host)]
        self.centre = sum((person.place for person in people), Vec3(0)) / len(people)
        self.circle = 0.80 if len(people) > 2 else 0.65
        self.time_left = chance.uniform(12.0, 28.0)
        self.time_to_meet = 8.0
        self.until_gesture, self.speaker = 0.3, chance.choice(people)

    @property
    def met(self):
        return len(self.arrived) == len(self.people)

    @property
    def over(self):
        return self.time_left <= 0 or self.time_to_meet <= 0

    @property
    def explosive(self):
        return self.met and all(isinstance(person, Stroller) and person.armed for person in self.people)

    def advance(self, dt):
        if not self.met:
            self.gather(dt)
            return
        for person in self.people:
            person.face(self.centre if person is self.speaker else self.speaker.place, dt)
        self.time_left -= dt
        self.until_gesture -= dt
        if self.until_gesture <= 0:
            self.speak()

    def gather(self, dt):
        self.time_to_meet -= dt
        for person in self.people:
            if person not in self.arrived and person.distance_to(self.centre) < self.circle:
                self.arrived.append(person)
            if person in self.arrived:
                person.face(self.centre, dt)
            else:
                person.walk_to(self.centre)
        if self.met:
            self.time_to_meet = 1.0

    def speak(self):
        self.until_gesture = self.chance.uniform(3.5, 6.0)
        self.speaker = self.chance.choice([person for person in self.people if person is not self.speaker])
        if not self.speaker.character.gesture:
            self.speaker.character.perform(self.chance.choice(self.speaker.gestures))


class Crowd:
    def __init__(self, level, sight, player, strollers, hosts, chance):
        self.level, self.sight, self.player = level, sight, player
        self.strollers, self.hosts = strollers, hosts
        self.chance = chance
        self.pathways = Pathways(level, sight, True, "Stroll")
        self.people = list(strollers)
        self.chats, self.brawls = [], []
        self.menaces, self.captives = [], []
        self.westmost = -math.inf
        self.blood_spilled = False
        self.brawl_interval, self.until_brawl = 30.0, 30.0
        self.visible_distance = 45.0
        self.shy_distance, self.quiet_distance = 5.0, 9.0
        self.fleeing_distance = 12.0
        self.meeting_distance, self.largest_company = 4.0, 3
        self.trio_share = 0.5
        self.host_distance, self.visiting_share = 45.0, 0.35
        self.lingering_share, self.chatting_share = 0.35, 0.5
        self.meeting_interval, self.until_meeting = 0.5, 0.5
        self.hero_room, self.elbow_room = 1.1, 0.75
        self.wall_gap, self.yielding_pace = 0.35, 5.0
        self.turns, self.turn = 4, 0

    @property
    def hero_place(self):
        return self.player.body.getPos()

    def distance_to_hero(self, place):
        return (place - self.hero_place).length()

    def disturbed(self, place):
        return (place - self.nearest_threat(place)).length() < self.shy_distance

    def nearest_threat(self, place):
        threats = [self.hero_place, *(brawl.place for brawl in self.brawls), *(menace.place for menace in self.menaces if menace.alive)]
        return min(threats, key=lambda threat: (place - threat).length())

    def busy_with_hero(self, host):
        return self.distance_to_hero(host.place) < self.quiet_distance

    def advance(self, dt):
        for chat in list(self.chats):
            if chat.over or any(self.disturbed(person.place) for person in chat.people):
                self.end_chat(chat)
            else:
                chat.advance(dt)
        self.stir_trouble(dt)
        self.until_meeting -= dt
        if self.until_meeting <= 0:
            self.until_meeting = self.meeting_interval
            self.introduce_neighbours()
        for person in self.people:
            if self.distance_to_hero(person.place) > self.visible_distance and person not in self.captives:
                person.actor.hide()
            else:
                person.actor.show()
        for stroller in self.strollers:
            if self.distance_to_hero(stroller.place) > self.visible_distance:
                continue
            stroller.live(dt, self)
            self.give_way(stroller, self.hero_place, self.hero_room, dt)
        self.spread_out(dt)

    def stir_trouble(self, dt):
        self.until_brawl -= dt
        if self.until_brawl <= 0:
            explosive = [chat for chat in self.chats if chat.explosive]
            if explosive:
                self.until_brawl = self.brawl_interval
                self.start_brawl(min(explosive, key=lambda chat: self.distance_to_hero(chat.centre)))
        for brawl in list(self.brawls):
            brawl.advance(dt)
            self.part_brawlers(brawl, dt)
            if brawl.over:
                self.end_brawl(brawl)

    def start_brawl(self, chat):
        self.blood_spilled = True
        self.chats.remove(chat)
        self.strollers = [stroller for stroller in self.strollers if stroller not in chat.people]
        self.brawls.append(Brawl(chat.people, self.sight, self.chance))

    def part_brawlers(self, brawl, dt):
        for brawler in brawl.living:
            self.give_way(brawler.person, self.hero_place, self.hero_room, dt)
            for other in brawl.living:
                if other is not brawler:
                    self.give_way(brawler.person, other.place, self.elbow_room, dt)

    def end_brawl(self, brawl):
        self.brawls.remove(brawl)
        survivor = brawl.living[0].person
        survivor.actor.setP(0)
        self.strollers.append(survivor)
        self.dismiss(survivor)

    def introduce_neighbours(self):
        sociable = [stroller for stroller in self.strollers if stroller.free and not stroller.unsociable and not self.disturbed(stroller.place) and self.quiet_distance < self.distance_to_hero(stroller.place) < self.visible_distance]
        while sociable:
            starter = sociable.pop()
            nearby = [other for other in sociable if starter.distance_to(other.place) < self.meeting_distance and self.sight.walkable(starter.place, other.place, True)]
            if nearby and self.chance.random() < self.chatting_share:
                guests = self.largest_company - 1 if self.chance.random() < self.trio_share else 1
                company = nearby[:guests]
                sociable = [other for other in sociable if other not in company]
                self.start_chat([starter, *company])

    def start_chat(self, people):
        for person in people:
            if isinstance(person, Stroller):
                person.stage = person.chat
        self.chats.append(Chat(people, self.chance))

    def end_chat(self, chat):
        self.chats.remove(chat)
        for person in chat.people:
            if isinstance(person, Stroller):
                self.dismiss(person)

    def give_up(self, stroller):
        chat = next((chat for chat in self.chats if stroller in chat.people), None)
        if chat:
            self.end_chat(chat)
        stroller.leave_host()
        self.strollers = [other for other in self.strollers if other is not stroller]
        self.captives.append(stroller)

    def take_back(self, stroller):
        self.captives.remove(stroller)
        self.strollers.append(stroller)
        stroller.actor.setP(0)
        self.dismiss(stroller)

    def forget_host(self, person):
        host = next(host for host in self.hosts if host.person is person)
        self.hosts.remove(host)
        for chat in [chat for chat in self.chats if host in chat.people]:
            self.end_chat(chat)
        for stroller in self.strollers:
            if stroller.host is host:
                self.plan_walk(stroller)

    def dismiss(self, stroller):
        stroller.unsociable = self.chance.uniform(8.0, 18.0)
        self.plan_walk(stroller)

    def arrive(self, stroller):
        if stroller.host:
            self.start_chat([stroller, stroller.host])
        elif self.chance.random() < self.lingering_share and not self.disturbed(stroller.place):
            stroller.rest_for(self.chance.uniform(2.0, 7.0))
        else:
            self.plan_walk(stroller)

    def plan_walk(self, stroller):
        stroller.leave_host()
        host = self.choose_host(stroller)
        route = self.pathways.route(stroller.place, host.spot if host else self.choose_place(stroller))
        if not route:
            stroller.rest_for(self.chance.uniform(1.0, 2.0))
            return
        if host:
            stroller.host, host.visitor = host, stroller
        stroller.set_off([self.beside(place) for place in route] + ([host.spot] if host else []))

    def beside(self, place):
        return place + Vec3(self.chance.uniform(-0.45, 0.45), self.chance.uniform(-0.45, 0.45), 0)

    def choose_host(self, stroller):
        if stroller.unsociable or self.chance.random() > self.visiting_share:
            return None
        waiting = [host for host in self.hosts if not host.visitor and not self.busy_with_hero(host) and stroller.distance_to(host.place) < self.host_distance]
        return self.chance.choice(waiting) if waiting else None

    def choose_place(self, stroller):
        places = [place for place in self.pathways.places if place.x > self.westmost]
        away = stroller.place - self.nearest_threat(stroller.place)
        if away.length() < self.fleeing_distance:
            places = [place for place in places if (place - stroller.place).dot(away) > 0 and stroller.distance_to(place) > self.shy_distance] or places
        return self.chance.choice(places)

    def give_way(self, stroller, place, room, dt):
        offset = Vec3(stroller.place - place)
        offset.z = 0
        distance = offset.length()
        if not 0.01 < distance < room:
            return
        offset /= distance
        push = (room - distance) * min(1.0, self.yielding_pace * dt)
        if self.sight.walkable(stroller.place, stroller.place + offset * (push + self.wall_gap), True):
            stroller.place += offset * push

    def spread_out(self, dt):
        self.turn = (self.turn + 1) % self.turns
        others = [*self.strollers, *self.hosts]
        for stroller in self.strollers[self.turn::self.turns]:
            if self.distance_to_hero(stroller.place) > self.visible_distance:
                continue
            for other in others:
                if other is not stroller:
                    self.give_way(stroller, other.place, self.elbow_room, dt * self.turns)

    def remove(self):
        for person in self.people:
            person.remove()
