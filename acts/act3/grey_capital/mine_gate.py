from panda3d.core import Vec3

from game.conversation import Line
from game.enemy import Sentry
from game.talk import TalkPlot
from game.usable import Usable


class GateGuard(Sentry):
    def __init__(self, character, marker, level):
        super().__init__(character, marker, level)
        self.full_health = self.health = 90.0
        self.seeing_distance, self.seeing_half_angle = 11.0, 80.0
        self.persuaded = False

    def notices(self, stranger, sight):
        if self.persuaded or not stranger.threatening or not stranger.alive:
            return False
        return self.distance_to(stranger.place) < self.seeing_distance and abs(self.bearing(stranger.place)) < self.seeing_half_angle and sight.sees(self.place, stranger.place)

    def attend(self, dt, place=None):
        self.character.set_gait("idle")
        if place is not None:
            self.turn_to(place, dt)
        self.character.advance(dt)
        self.place_actor()


class GateLines:
    def __init__(self):
        self.captain, self.knight = "Captain of the gate", "Ser Aldren Vey"
        self.show_order = "Read this. Your barrels come from the ninth well."
        self.show_roster = "I have the Synod's names. They will let you die here."
        self.demand = "Open the gate, or I will."
        self.leave = "Nothing. Keep your post."

    def greeting(self):
        return [
            Line(self.captain, "Far enough. Cough, and my men shoot. Nobody passes the Mine Gate until the city is quiet.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Quiet. Is that what they called it?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.captain, "I've a wife on Tanner Street. I know what they called it. Speak or go.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def again(self):
        return [Line(self.captain, "You again. The gate is still shut.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def read_order(self):
        return [
            Line(self.captain, "That's the Synod's seal. 'The garrison will be told that its own barrels are safe.'", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.captain, "We filled the barrels at midnight. I drank first, to show the lads.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Then use the time you have. There is a clean well north of the square, and people who need carrying.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.captain, "Raise the bars! Let the knight through. And smash those barrels.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def believed_roster(self):
        return [
            Line(self.captain, "Names. Every fool in Varn has names.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Look at the last page. Nine wells, and last night's date. Now count how many of them are still in the city.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.captain, "None. They all left on Tuesday. I held this gate for them.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.captain, "Raise the bars! I won't hold it one hour more.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def refused(self):
        return [Line(self.captain, "One man with a sword. I have bows, bars and orders. To arms!", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def parted(self):
        return [Line(self.captain, "That I can do.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]


class GateBars:
    def __init__(self, level):
        self.top, self.pace = 3.0, 0.32
        self.way_through = 1.95
        self.rising = False
        self.bars = level.root.attachNewNode("gate-bars")
        level.part("Solid_GateBars").wrtReparentTo(self.bars)
        self.solids = level.solids.attachNewNode("gate-bars")
        level.solids_of("Solid_GateBars").reparentTo(self.solids)

    @property
    def open(self):
        return self.bars.getZ() > self.way_through

    def without(self, work):
        self.solids.stash()
        result = work()
        self.solids.unstash()
        return result

    def advance(self, dt):
        if self.rising and self.bars.getZ() < self.top:
            height = min(self.top, self.bars.getZ() + self.pace * dt)
            self.bars.setZ(height)
            self.solids.setZ(height)


class MineGate(TalkPlot):
    def __init__(self, mission, guards, bars, poisoners):
        super().__init__(mission, guards[0])
        self.captain, self.guards, self.bars, self.poisoners = guards[0], guards, bars, poisoners
        self.lines = GateLines()
        self.met, self.persuaded = False, False
        self.after_talk = None
        self.persuading_points, self.storming_points = 40, 20
        root = mission.level.root
        self.speak = Usable("E     speak to the captain", self.captain.place + Vec3(0, 0, 1.2), self.open_talk)
        self.speak.reach = 2.8
        self.winch = Usable("E     turn the winch", mission.level.marker("Winch").getPos(root) + Vec3(0, -0.2, 0.1), self.raise_bars)
        self.winch.reach = 1.9

    @property
    def usables(self):
        return [self.speak, self.winch]

    @property
    def standing(self):
        return [guard for guard in self.guards if guard.alive]

    @property
    def alarmed(self):
        return any(guard.alarmed for guard in self.standing)

    def advance(self, dt, intent):
        self.bars.advance(dt)
        self.speak.place = self.captain.place + Vec3(0, 0, 1.2)
        self.speak.available = self.captain.exposed and not self.alarmed and not self.persuaded and not self.holds_player
        if self.alarmed and not self.persuaded:
            self.call_to_arms()
        self.stage(dt, intent)

    def call_to_arms(self):
        for guard in self.standing:
            guard.alarmed = True

    def raise_bars(self):
        self.bars.rising = True
        if self.standing and not self.persuaded:
            self.call_to_arms()
            self.mission.tell("Captain: He's at the winch! Stop him!     The bars rise slowly.", 6.0)
            return
        if not self.standing:
            self.mission.experience.earn("The Mine Gate stormed", self.storming_points)
        self.mission.tell("The bars grind upwards.", 4.0)

    def open_talk(self):
        story, sheet = self.mission.app.story, self.mission.app.sheet
        choices = [
            *([self.lines.show_order] if self.poisoners.has_order else []),
            *([self.lines.show_roster] if story.get("synod_roster") and sheet.rank("Tongue") else []),
            self.lines.demand, self.lines.leave,
        ]
        self.begin(self.lines.again() if self.met else self.lines.greeting(), choices)
        self.met = True
        self.stage = self.decide

    def attend(self, dt):
        for guard in self.standing:
            guard.attend(dt, self.mission.hero.place if guard is self.captain else None)

    def decide(self, dt, intent):
        self.attend(dt)
        choice = self.converse(dt, intent)
        if choice == self.lines.show_order:
            self.reply(self.lines.read_order(), self.stand_aside)
        elif choice == self.lines.show_roster:
            self.reply(self.lines.believed_roster(), self.stand_aside)
        elif choice == self.lines.demand:
            self.reply(self.lines.refused(), self.call_to_arms)
        elif choice:
            self.reply(self.lines.parted(), lambda: None)

    def reply(self, lines, after_talk):
        self.begin(lines)
        self.after_talk = after_talk
        self.stage = self.finish

    def finish(self, dt, intent):
        self.attend(dt)
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.stage = self.rest
            self.after_talk()

    def stand_aside(self):
        self.persuaded = True
        for guard in self.guards:
            guard.persuaded = True
        self.bars.rising = True
        self.winch.available = False
        self.mission.call_off_patrols()
        self.mission.experience.earn("The garrison persuaded", self.persuading_points)
        self.mission.tell("The captain calls off every patrol in the city. The bars of the Mine Gate rise.", 6.0)
