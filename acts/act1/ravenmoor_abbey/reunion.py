import math

from panda3d.core import Vec3

from acts.act1.ravenmoor_abbey.reunion_lines import ReunionLines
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
        self.lines = ReunionLines()
        self.page = Usable("E     read the old page", mission.level.marker("LeadPage").getPos(mission.level.root), self.read_page)
        self.cell_known, self.saved = False, False
        self.cell = mission.level.marker("LeadCell").getPos(mission.level.root)
        self.cell_length, self.cell_width, self.lead_reach = 4.1, 5.8, 5.2
        self.time_left = 150.0
        self.waited, self.longest_wait = 0.0, 12.0
        self.rescue_points = 30
        self.beside_knight = None
        self.arrest, self.escape = "Bring him in", "Help him escape"
        self.fates = {self.arrest: "captured", self.escape: "escaping"}
        self.choice_rewards = {self.arrest: ("Brother turned in", 10), self.escape: ("Brother helped to escape", 30)}
        self.outcome = None
        self.deeds = {
            "sit_talk": lambda: self.caelan.character.start_action("sit_talk"),
            "drop_to_knees": self.drop_to_knees,
            "fall_to_rune": self.fall_to_rune,
            "break_out": self.mission.break_out_fire,
            "strike_knight": self.strike_knight,
            "rune_dies": self.rune_dies,
        }
        self.seated = True
        self.rune, self.knight_rune = None, None
        self.safe_distance, self.door_to_corner = 3.2, 1.4
        self.framing = 0.68
        self.since_death, self.mourning_time = 0.0, 2.5
        self.caelan.character.set_gait("sit")
        self.caelan.appear()
        self.stage = self.wait_for_brother

    @property
    def usables(self):
        return [self.door_usable, self.page]

    @property
    def speaker_place(self):
        return self.beside_knight or self.caelan.place

    @property
    def countdown(self):
        if self.stage == self.lead_out and self.cell_known and self.time_left > 0:
            held = " (held)" if self.mission.app.timer_held else ""
            return f"The word will be spoken in {math.ceil(self.time_left)} s{held}"
        return ""

    def read_page(self):
        self.cell_known = True
        self.mission.tell(
            "An old page: \"The brothers feared the ley-iron and the words that wake it.\n"
            "Behind the crates, beyond the east wall of the crypt, they lined a cell with lead.\nNo word of power is heard inside.\"", 14.0,
        )

    def closing_lines(self):
        answer = self.lines.arrest() if self.outcome == self.arrest else self.lines.escape()
        return [*answer, *self.lines.fire(), *(self.lines.plan() if self.cell_known else [])]

    def last_words(self):
        return "You see? They never meant to listen." if self.outcome == self.arrest else "Go on without me, little brother. One of us should get out."

    def ending(self):
        if self.saved:
            return "The word could not stop your heart. Caelan lives, and only you know it.", ["You hid the rebel leader.", "Ser Mara Venn burnt the abbey.", "You deserted the Order."]
        choice = "You were bringing him in." if self.outcome == self.arrest else "You helped him run."
        return "One word killed your brother. The same word could not stop your heart.", [choice, "Ser Mara Venn burnt the abbey.", "You deserted the Order."]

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
        for rune in filter(None, (self.rune, self.knight_rune)):
            rune.advance(dt)
        super().advance(dt, intent)

    def draw_the_bolt(self):
        if self.infirmary.understood and not self.bolt_heard and self.infirmary.silent:
            self.bolt_heard = True
            self.mission.tell("A bolt slides back behind the door in the corner.")

    def wait_for_brother(self, dt, intent):
        head = Vec3(0, 0, 1.2)
        sight = self.mission.battle.sight
        if self.door.opened and self.ready_to_talk and sight.clear(self.mission.player.eyes, self.caelan.place + head):
            self.begin(self.lines.opening(), [self.arrest, self.escape])
            self.stage = self.talk

    def talk(self, dt, intent):
        choice = self.converse(dt, intent)
        if choice:
            self.outcome = choice
            self.mission.app.story["caelan_choice"] = self.fates[choice]
            self.mission.experience.earn(*self.choice_rewards[choice])
            self.mission.send_mara()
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
            if self.cell_known:
                self.mission.tell("Take Caelan to the leaded cell behind the crypt before the word is spoken.")
            else:
                self.mission.tell("The abbey is burning. Caelan follows you. Find a way out.")
            self.talking_distance = 4.2
            self.stage = self.lead_out

    def lead_out(self, dt, intent):
        self.caelan.follow(dt, self.mission.player.body.getPos())
        if self.cell_known and self.time_left > 0:
            if not self.mission.app.timer_held:
                self.time_left -= dt
            if self.both_in_cell:
                self.begin(self.lines.rescue())
                self.stage = self.hear_nothing
            return
        if self.outside and self.ready_to_talk:
            self.waited += dt
            if self.in_the_open or self.waited > self.longest_wait:
                self.begin(self.lines.death(self.last_words()))
                self.stage = self.hear_the_word

    @property
    def both_in_cell(self):
        return self.mission.player.grounded and all(self.in_cell(place) for place in (self.mission.player.body.getPos(), self.caelan.place))

    def in_cell(self, place):
        offset = place - self.cell
        return abs(offset.x) < self.cell_length / 2 and abs(offset.y) < self.cell_width / 2 and abs(offset.z) < 1.0

    @property
    def outside(self):
        place, threshold = self.caelan.place, self.door.keyhole
        left_room = place.y < threshold.y or place.x < threshold.x - self.door_to_corner
        return left_room and self.caelan.distance_to(threshold) > self.safe_distance

    @property
    def in_the_open(self):
        knight, brother = self.mission.player.body.getPos(), self.caelan.place
        watcher = self.mission.view.talk_place(brother, self.camera_turn, self.company)
        seen = [knight + Vec3(0, 0, 1.4), *(brother + Vec3(0, 0, height) for height in (0.6, 0.9, 1.4))]
        both_in_frame = (watcher - (knight + brother) / 2).getXy().length() > self.framing * (brother - knight).getXy().length()
        return both_in_frame and all(self.mission.battle.sight.clear(watcher, place) for place in seen)

    def hear_the_word(self, dt, intent):
        self.converse(dt, intent)
        if self.conversation.finished:
            self.conversation.hide()
            self.mission.app.story["caelan"] = "dead"
            self.stage = self.mourn

    def mourn(self, dt, intent):
        self.since_death += dt
        if self.since_death > self.mourning_time:
            self.hear_own_word("They killed my brother. I am done with the Order.")

    def hear_nothing(self, dt, intent):
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.saved = True
            self.mission.app.story["caelan"] = "alive"
            self.mission.experience.earn("Caelan saved", self.rescue_points)
            self.mission.tell("Caelan stays behind the lead. Leave the cell.")
            self.caelan.stay()
            self.stage = self.walk_out

    def walk_out(self, dt, intent):
        player, hunted = self.mission.player, self.mission.battle.hero_hunted
        if (player.body.getPos() - self.cell).getXy().length() < self.lead_reach or not player.grounded or hunted or not self.mission.hero.alive:
            return
        self.beside_knight = player.body.getPos() + self.ahead_of_knight
        self.hear_own_word("Let them count me among the dead as well. I am done with the Order.")

    @property
    def ahead_of_knight(self):
        turn = math.radians(self.mission.player.heading)
        return Vec3(-math.sin(turn), math.cos(turn), 0) * 1.4

    def hear_own_word(self, farewell):
        self.begin(self.lines.failed_rune(farewell))
        self.stage = self.defy_the_word

    def strike_knight(self):
        character = self.mission.hero.character
        character.start_fall("rune_fails_forward")
        self.knight_rune = KillRune(self.mission.level, character.actor, character.socket("chest"))

    def rune_dies(self):
        self.knight_rune.fade()

    def defy_the_word(self, dt, intent):
        self.converse(dt, intent)
        if self.conversation.finished:
            self.conversation.hide()
            self.stage = self.rest
            self.mission.complete(*self.ending())

    def remove(self):
        super().remove()
        for rune in filter(None, (self.rune, self.knight_rune)):
            rune.remove()
        self.caelan.remove()
