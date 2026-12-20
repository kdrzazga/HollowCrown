from panda3d.core import Vec3

from game.conversation import Line
from game.kill_rune import KillRune
from game.talk import TalkPlot
from game.usable import Usable


class RoomDoor(Usable):
    def __init__(self, door, infirmary):
        super().__init__("E     open the door", door.keyhole)
        self.door = door
        self.infirmary = infirmary

    @property
    def prompt(self):
        if self.infirmary.understood:
            return self.text
        return "The door is bolted. Ask the woman" if self.infirmary.mercy_seen else "The door is bolted"

    def take(self):
        if self.infirmary.understood:
            self.available = False
            self.door.open()


class Reunion(TalkPlot):
    def __init__(self, mission, caelan, door, infirmary):
        super().__init__(mission, caelan)
        self.caelan = caelan
        self.door = door
        self.infirmary = infirmary
        self.talking_distance = 2.2
        self.visible_distance = 32.0
        self.door_usable = RoomDoor(door, infirmary)
        self.bolt_heard = False
        self.knight, self.brother = "Ser Aldren Vey", "Caelan Vey"
        self.stub = "acts/act1/ravenmoor_abbey/resources/disturb.mp3"
        self.arrest, self.escape = "Bring him in", "Help him escape"
        self.fates = {self.arrest: "captured", self.escape: "escaping"}
        self.outcome = None
        self.deeds = {
            "sit_talk": lambda: self.caelan.character.start_action("sit_talk"),
            "drop_to_knees": self.drop_to_knees,
            "fall_to_rune": self.fall_to_rune,
        }
        self.seated = True
        self.rune = None
        self.safe_distance, self.door_to_corner = 3.2, 1.4
        self.watching_distance = 2.2
        self.since_death, self.mourning_time = 0.0, 3.0
        self.caelan.character.set_gait("sit")
        self.caelan.appear()
        self.stage = self.wait_for_brother

    @property
    def usables(self):
        return [self.door_usable]

    def opening_lines(self):
        return [
            Line(self.knight, "Caelan? You? Here?", mp3=self.stub),
            Line(self.brother, "Who were you supposed to meet?", "sit_talk", mp3=self.stub),
            Line(self.knight, "I'm hunting the Unbounded leader.", mp3=self.stub),
            Line(self.brother, "So you found him.", mp3=self.stub),
            Line(self.brother, "Yes. I lead the resistance. I am head of the Unbounded.", "sit_talk", mp3=self.stub),
        ]

    def closing_lines(self):
        if self.outcome == self.arrest:
            return [
                Line(self.knight, "I have my orders, Caelan. You are coming with me.", mp3=self.stub),
                Line(self.brother, "You saw the beds, little brother. You know what those crates were for.", "sit_talk", mp3=self.stub),
                Line(self.knight, "Then tell it to the Order. I will see that they listen.", mp3=self.stub),
                Line(self.brother, "They won't. But I will not fight you. Lead the way.", "sit_talk", mp3=self.stub),
            ]
        return [
            Line(self.knight, "I was sent to kill you. I won't do it. Get up, you are leaving.", mp3=self.stub),
            Line(self.brother, "If you let me go, they will hunt you too, little brother.", "sit_talk", mp3=self.stub),
            Line(self.knight, "Let them. Is there a way out that nobody watches?", mp3=self.stub),
            Line(self.brother, "Under the church. Through the crypt and the old drain. Go ahead, I am right behind you.", "sit_talk", mp3=self.stub),
        ]

    def last_words(self):
        if self.outcome == self.arrest:
            return Line(self.brother, "You see? They never meant to listen.", mp3=self.stub)
        return Line(self.brother, "Go on without me, little brother. One of us should get out.", mp3=self.stub)

    def rune_lines(self):
        return [
            Line("A voice from nowhere", "One word, in a tongue you do not know.", "drop_to_knees", mp3=self.stub),
            Line(self.knight, "Caelan! What is it?", mp3=self.stub),
            Line(self.brother, "Every graft has a kill-rune, little brother. The Order can stop your heart with one word. They just activated mine.", mp3=self.stub),
            Line(self.knight, "But you tore your grafts out!", mp3=self.stub),
            Line(self.brother, "The iron, yes. The rune goes deeper.", mp3=self.stub),
            self.last_words(),
            Line(self.knight, "Caelan!", "fall_to_rune", mp3=self.stub),
        ]

    def ending(self):
        found, killed = "You found the leader of the Unbound.", "The Order killed him with his kill-rune."
        if self.outcome == self.arrest:
            return "You were bringing your brother in alive. The Order stopped his heart with one word.", [found, "You were bringing Caelan in.", killed]
        return "You chose your brother. The Order stopped his heart with one word.", [found, "You were helping Caelan escape.", killed]

    def perform(self):
        line = self.conversation.line
        if line and line.gesture:
            self.deeds[line.gesture]()

    def drop_to_knees(self):
        self.caelan.character.drop_to_knees()
        self.rune = KillRune(self.mission.level, self.caelan.actor, self.caelan.character.socket("chest"))

    def fall_to_rune(self):
        self.caelan.character.fall_to_rune()
        self.rune.fade()

    def advance(self, dt, intent):
        self.door.advance(dt)
        self.draw_the_bolt()
        hero = self.mission.player.body.getPos()
        if self.seated and self.caelan.distance_to(hero) > self.visible_distance:
            self.caelan.actor.hide()
            return
        self.caelan.actor.show()
        if self.stage != self.lead_out:
            self.caelan.advance(dt, hero if self.stage == self.hear_the_word and not self.caelan.character.dead else None)
        if self.rune:
            self.rune.advance(dt)
        super().advance(dt, intent)

    def draw_the_bolt(self):
        if self.infirmary.understood and not self.bolt_heard and self.infirmary.silent:
            self.bolt_heard = True
            self.mission.tell("A bolt slides back behind the door in the corner.")

    def wait_for_brother(self, dt, intent):
        head = Vec3(0, 0, 1.2)
        sight = self.mission.battle.sight
        if self.door.opened and self.ready_to_talk and sight.clear(self.mission.player.eyes, self.caelan.place + head):
            self.begin(self.opening_lines(), [self.arrest, self.escape])
            self.stage = self.talk

    def talk(self, dt, intent):
        choice = self.converse(dt, intent)
        if choice:
            self.outcome = choice
            self.mission.app.story["caelan_choice"] = self.fates[choice]
            self.begin(self.closing_lines())
            self.stage = self.part

    def part(self, dt, intent):
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.seated = False
            self.caelan.character.stand_up()
            self.stage = self.get_up

    def get_up(self, dt, intent):
        self.caelan.remember(self.mission.player.body.getPos())
        if not self.caelan.character.action:
            self.caelan.set_out()
            self.mission.tell("Caelan follows you. Leave the abbey.")
            self.talking_distance = 4.2
            self.stage = self.lead_out

    def lead_out(self, dt, intent):
        self.caelan.follow(dt, self.mission.player.body.getPos())
        if self.outside and self.ready_to_talk and self.in_the_open:
            self.begin(self.rune_lines())
            self.stage = self.hear_the_word

    @property
    def outside(self):
        place, threshold = self.caelan.place, self.door.keyhole
        left_room = place.y < threshold.y or place.x < threshold.x - self.door_to_corner
        return left_room and self.caelan.distance_to(threshold) > self.safe_distance

    @property
    def in_the_open(self):
        eyes = Vec3(0, 0, 1.4)
        near, far = self.mission.player.body.getPos() + eyes, self.caelan.place + eyes
        seen = [near, far, self.caelan.place + Vec3(0, 0, 0.6)]
        aside = (far - near).cross(Vec3(0, 0, 1))
        aside.normalize()
        sight = self.mission.battle.sight
        watchers = [(near + far) / 2 + aside * distance for distance in (-self.watching_distance, self.watching_distance)]
        return any(all(sight.clear(watcher, place) for place in seen) for watcher in watchers)

    def hear_the_word(self, dt, intent):
        self.converse(dt, intent)
        if self.conversation.finished:
            self.conversation.hide()
            self.stage = self.mourn

    def mourn(self, dt, intent):
        self.since_death += dt
        if self.since_death > self.mourning_time:
            self.stage = self.rest
            self.mission.app.story["caelan"] = "dead"
            self.mission.complete(*self.ending())

    def remove(self):
        super().remove()
        if self.rune:
            self.rune.remove()
        self.caelan.remove()
