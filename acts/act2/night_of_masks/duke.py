import math

from panda3d.core import Vec3

from acts.act2.night_of_masks.guards import PalaceGuard
from acts.act2.night_of_masks.palace_doors import DoorHandle
from game.conversation import Line
from game.talk import TalkPlot
from game.usable import Usable


class Duke(PalaceGuard):
    def __init__(self, character, marker, level, masquerade):
        super().__init__(character, marker, level, masquerade)
        self.full_health = self.health = 160.0
        self.blocking_chance = 0.55
        self.post_reach = 0.6
        self.has_key = True

    def attend(self, dt, place):
        self.character.set_gait("idle")
        self.turn_to(place, dt)
        self.character.advance(dt)
        self.place_actor()


class Bodyguard(PalaceGuard):
    def __init__(self, character, marker, level, masquerade):
        super().__init__(character, marker, level, masquerade)
        self.full_health = self.health = 110.0
        self.post_reach = 0.6

    def attend(self, dt, place):
        self.character.set_gait("idle")
        self.character.advance(dt)
        self.place_actor()


class DukeLines:
    def __init__(self):
        self.duke, self.knight = "The Duke of Corvain", "Ser Aldren Vey"
        self.bargain = "The Gilded Hand arms both sides, and you know it."
        self.blunder = "Show me the Synod's roster."
        self.leave = "Only my compliments, Your Grace."

    def greeting(self):
        return [
            Line(self.duke, "A Lantern in a borrowed mask. You walk like a soldier, my friend. My guests glide.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.duke, "Be quick. I have two hundred people to disappoint before midnight.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def again(self):
        return [Line(self.duke, "You again. Do you want something, or do you merely collect dukes?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def bargained(self):
        return [
            Line(self.duke, "The Gilded Hand? Bankers. I never put my name to anything of theirs.", lie=True, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Their envoy is by the roast pig, saying otherwise to a man of the Synod. Shall I repeat it louder? The rebels' cousins are dancing here.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.duke, "Lower your voice. What do you want? Silver?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "The key on your belt. One hour in your study.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.duke, "Take it. Read what you like. If they hang for it, they will hang above me, and I shall have the better view.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def blundered(self):
        return [
            Line(self.duke, "The roster. You say that word aloud, in my own house.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.duke, "Guards! Take that mask off him. The head may come with it.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def parted(self):
        return [Line(self.duke, "Compliments. How original. Try the wine.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]


class DukeUsable(Usable):
    def __init__(self, visit, text, use, allowed):
        super().__init__(text, Vec3(0, 0, 0), use)
        self.visit = visit
        self.allowed = allowed
        self.reach = 2.0
        self.half_angle = 60.0

    def in_reach(self, player, sight):
        duke = self.visit.duke
        self.place = duke.place + Vec3(0, 0, 0.9)
        offset = self.place - player.body.getPos()
        near = offset.getXy().length() < self.reach and abs(duke.place.z - player.body.getZ()) < 1.0
        return near and self.allowed(player) and abs(self.turn_towards(player, offset)) < self.half_angle

    def take(self):
        self.use()


class PickedKey(DukeUsable):
    @property
    def prompt(self):
        return f"{self.text}     (someone is watching you)" if self.visit.watched else self.text


class DukesVisit(TalkPlot):
    def __init__(self, mission, duke, bodyguards):
        super().__init__(mission, duke)
        self.duke, self.bodyguards = duke, bodyguards
        self.party = [duke, *bodyguards]
        self.lines = DukeLines()
        self.arrivals = mission.level.markers("DukeArrival")
        self.stations = mission.level.markers("DukeStation")
        self.station, self.lingered, self.linger_seconds = 0, 0.0, 16.0
        self.until_entrance, self.unseen_distance = 7.0, 10.0
        self.entered = False
        self.met, self.bargained = False, False
        self.after_talk = None
        self.back_angle = 100.0
        self.guard_side, self.guard_back = 1.6, 0.9
        self.glance_cycle, self.glance_seconds, self.glance_turn = 11.0, 4.0, 165.0
        self.glancing = 0.0
        self.theft_points, self.bargain_points, self.body_points = 40, 30, 10
        self.fate = "untouched"
        for person in self.party:
            person.shut_in = True
            person.obstacle.stash()
            person.actor.hide()
        steal = PickedKey(self, "E     take the key from his belt", self.steal, lambda player: self.calm and duke.has_key and self.behind(player))
        speak = DukeUsable(self, "E     speak to the Duke", self.open_talk, lambda player: self.calm and not self.bargained and not self.behind(player))
        search = DukeUsable(self, "E     take the study key from the Duke's body", self.search, lambda player: self.entered and not duke.alive and duke.has_key)
        speak.reach = 2.4
        steal.reach = 1.6
        self.usables = [steal, speak, search]
        self.stage = self.await_entrance

    @property
    def calm(self):
        return self.entered and self.duke.exposed and not self.duke.alarmed and not self.mission.masquerade.alarm_raised

    @property
    def watched(self):
        hero, sight = self.mission.hero, self.mission.battle.sight
        return any(person.alive and person.spots(hero, sight) for person in self.party)

    def behind(self, player):
        return abs(self.duke.bearing(player.body.getPos())) > self.back_angle

    def await_entrance(self, dt, intent):
        alarm = self.mission.masquerade.alarm_raised
        if self.mission.plot.holds_player or not (alarm or self.mission.eavesdropping.all_heard):
            return
        self.until_entrance -= dt
        if self.until_entrance <= 0 and self.mission.hero.distance_to(self.arrivals[0].getPos(self.mission.level.root)) > self.unseen_distance:
            self.enter(alarm)

    def enter(self, alarm):
        self.entered = True
        root = self.mission.level.root
        for person, marker in zip(self.party, self.arrivals):
            person.walker.body.setPos(marker.getPos(root))
            person.heading = marker.getH(root)
            person.keep_this_post()
            person.shut_in = False
            person.obstacle.unstash()
            person.place_actor()
            self.mission.lighting.light(person.actor, person.place)
        self.stage = self.make_rounds
        if alarm:
            self.mission.tell("Duke of Corvain: Who dares, in my house? Bring me that mask, with the head still in it!", 6.0)
        else:
            self.mission.tell("Herald: His Grace, the Duke of Corvain!", 6.0)

    def make_rounds(self, dt, intent):
        if not self.calm:
            return
        duke, marker, root = self.duke, self.stations[self.station], self.mission.level.root
        duke.post, duke.post_heading = marker.getPos(root), marker.getH(root)
        if duke.distance_to(duke.post) <= duke.post_reach:
            self.lingered += dt
            if self.lingered > self.linger_seconds:
                self.lingered = 0.0
                self.station = (self.station + 1) % len(self.stations)
        self.glancing = (self.glancing + dt) % self.glance_cycle
        self.escort()

    def escort(self):
        duke = self.duke
        turn = math.radians(duke.heading)
        ahead, right = Vec3(-math.sin(turn), math.cos(turn), 0), Vec3(math.cos(turn), math.sin(turn), 0)
        for guard, side in zip(self.bodyguards, (1, -1)):
            guard.post = duke.place + right * side * self.guard_side - ahead * self.guard_back
            guard.post_heading = duke.heading
            guard.haste = guard.distance_to(guard.post)
        if self.lingered and self.glancing > self.glance_cycle - self.glance_seconds:
            self.bodyguards[0].post_heading = duke.heading + self.glance_turn

    def steal(self):
        seen = self.watched
        self.take_key("robbed")
        if seen:
            self.mission.masquerade.raise_alarm("Bodyguard: Thief! He has the Duke's key!")
            return
        self.mission.experience.earn("Study key picked from the Duke's belt", self.theft_points)
        self.mission.tell("The key to the study. The Duke felt nothing.", 5.0)

    def search(self):
        self.take_key("dead")
        self.mission.experience.earn("Study key taken from the Duke's body", self.body_points)
        self.mission.tell("The key to the study. He has no more use for it.", 5.0)

    def take_key(self, fate):
        self.duke.has_key = False
        self.fate = fate

    def open_talk(self):
        knows = self.mission.app.story.get("knows_gilded_hand")
        choices = [*([self.lines.bargain] if knows and self.duke.has_key else []), self.lines.blunder, self.lines.leave]
        self.begin(self.lines.again() if self.met else self.lines.greeting(), choices)
        self.met = True
        self.stage = self.decide

    def attend(self, dt):
        for person in self.party:
            if person.alive:
                person.attend(dt, self.mission.hero.place)

    def decide(self, dt, intent):
        self.attend(dt)
        choice = self.converse(dt, intent)
        if choice == self.lines.bargain:
            self.reply(self.lines.bargained(), self.strike_bargain)
        elif choice == self.lines.blunder:
            self.reply(self.lines.blundered(), self.call_guards)
        elif choice:
            self.reply(self.lines.parted(), lambda: None)

    def reply(self, lines, after_talk):
        self.begin(lines)
        self.after_talk = after_talk
        self.stage = self.finish_talk

    def finish_talk(self, dt, intent):
        self.attend(dt)
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.stage = self.make_rounds
            self.after_talk()

    def strike_bargain(self):
        self.bargained = True
        self.take_key("bargained")
        self.mission.experience.earn("The Duke's silence bought", self.bargain_points)
        self.mission.tell("The Duke presses the study key into Aldren's hand.", 5.0)

    def call_guards(self):
        self.mission.masquerade.raise_alarm("The Duke has called his guards!")


class StudyDoorHandle(DoorHandle):
    def __init__(self, mission, door, visit):
        super().__init__(door, "The door is locked. The Duke's arms are carved above the keyhole", self.enter)
        self.mission, self.visit = mission, visit
        self.heard_from = 12.0
        self.breaking_points = 15

    @property
    def unlocked(self):
        return not self.visit.duke.has_key

    @property
    def prompt(self):
        if self.unlocked:
            return "E     unlock the Duke's study"
        return "E     break the door of the Duke's study" if self.mission.hero.strong_arms else self.text

    def enter(self):
        if self.unlocked:
            self.door.open()
        elif self.mission.hero.strong_arms:
            self.door.open()
            self.mission.experience.earn("Study door broken", self.breaking_points)
            if any(guard.exposed and not guard.shut_in and guard.distance_to(self.door.middle) < self.heard_from for guard in self.mission.palace_guards):
                self.mission.masquerade.raise_alarm("Guard: The study door! Sound the bell!")
