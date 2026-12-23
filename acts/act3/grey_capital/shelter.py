from panda3d.core import Vec3

from game.conversation import Line
from game.talk import TalkPlot
from game.usable import Usable


class ShelterLines:
    def __init__(self, host, freed):
        self.host, self.freed, self.knight = host, freed, "Ser Aldren Vey"
        self.plead = "I drank from the well. Can you spare a dose?"
        self.ask = "How do I get out of the city?"
        self.leave = "Stay behind the door."

    def greeting(self):
        if self.freed:
            return [
                Line(self.host, "Well now. The knight who let an old woman walk. Mind your boots, there's people sleeping.", "ask", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                Line(self.knight, "You should have left the city.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                Line(self.host, "I did. Then I heard about the wells, and I came back. Somebody has to boil the rain.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ]
        return [
            Line(self.host, "Shut the door! No, stay. You're not one of theirs. You'd have a cart.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.host, "These are the ones who drank little. We boil rain, and we wait.", "give_directions", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def again(self):
        return [Line(self.host, "Still breathing, all of us. It's a good day, by that measure.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def ways_out(self):
        return [
            Line(self.host, "The Mine Gate, at the east end. Soldiers hold it, and they shoot at coughs. The winch stands beside the bars.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.host, "Or the tanners' lane, south of the square. It runs under the wall. But the ash lies thick there. Run, and hold your breath.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.host, "The Church has a cart in the yard north of the square. Whatever they were told to do, it's written down. They write everything down.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def offer_of(self, stock):
        return f"{stock.words}. Take {'it' if stock.doses == 1 else 'them'}."

    def spared(self):
        return [
            Line(self.host, "You drank it? With all the dead lying round it? Men.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.host, "Here. Open your mouth. You brought it to us, so one of them is yours.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def thanked(self):
        return [
            Line(self.host, "Real Mercy? Sealed?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "The poisoners kept it for themselves.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.host, "Then somebody in here sees tomorrow. They won't know your name. I will.", "thank" if self.freed else "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def parted(self):
        return [Line(self.host, "It's the best door in the street. It's the only one without a cross.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def rescued(self):
        return [
            Line(self.host, "Easy. Easy. You're heavier than a net full of cod.", "thank", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "I was dead.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.host, "Nearly. I had one swallow of Mercy left, from a crate you'll remember. I was keeping it for somebody worth it.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.host, "You let me walk, on the docks. Now we're even. I can't do it twice.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]


class Shelter(TalkPlot):
    def __init__(self, mission, host, freed, survivors, mercy):
        super().__init__(mission, host)
        self.host, self.freed, self.survivors, self.mercy = host, freed, survivors, mercy
        self.lines = ShelterLines(host.character.title, freed)
        self.met, self.told = False, False
        self.doses_given, self.doses_left = 0, 0
        self.offered = ""
        self.mercy_points = 50
        self.rescue_pending, self.rescued = False, False
        self.health_after_rescue = 0.6
        self.after_talk = None
        self.usable = Usable("E     talk", host.place + Vec3(0, 0, 1.2), self.open_talk)
        self.usable.reach = 2.6
        self.until_habit = 1.0
        for person in (host, *survivors):
            person.appear()
        if freed:
            mission.hero.guardian = self.catch_hero

    @property
    def given(self):
        return self.doses_given > 0

    def catch_hero(self):
        if self.rescue_pending:
            return True
        if self.rescued:
            return False
        self.rescue_pending = True
        return True

    def advance(self, dt, intent):
        hero = self.mission.hero
        self.host.advance(dt, hero.place if self.host.distance_to(hero.place) < 6.0 else None)
        self.live(dt)
        if self.rescue_pending:
            self.carry_hero_home()
        self.stage(dt, intent)

    def live(self, dt):
        self.until_habit -= dt
        for number, person in enumerate(self.survivors):
            person.advance(dt)
            if self.until_habit <= 0 and not person.character.gesture:
                person.character.perform(("talk" if self.given else "cough", "look_at_hands", "beg" if not self.given else "talk")[number % 3])
        if self.until_habit <= 0:
            self.until_habit = 7.0

    def carry_hero_home(self):
        mission, hero = self.mission, self.mission.hero
        self.rescue_pending, self.rescued = False, True
        for enemy in mission.battle.rebels:
            enemy.stand_down()
            mission.battle.choices[enemy] = None
        mission.player.place(mission.level.marker("Rescue"))
        mission.avatar.place()
        hero.health = hero.full_health * self.health_after_rescue
        mission.poisoned_well.cure()
        self.met = True
        self.usable.available = False
        self.reply(self.lines.rescued(), lambda: None)

    def open_talk(self):
        lines = self.lines.again() if self.met else self.lines.greeting()
        self.met = True
        self.offer(lines)

    def offer(self, lines):
        self.offered = self.lines.offer_of(self.mercy) if self.mercy.doses else ""
        can_ask = self.doses_left and self.mission.poisoned_well.sick
        self.begin(lines, [*([self.offered] if self.offered else []), *([self.lines.plead] if can_ask else []), *([] if self.told else [self.lines.ask]), self.lines.leave])
        self.stage = self.decide

    def decide(self, dt, intent):
        choice = self.converse(dt, intent)
        if choice and choice == self.offered:
            self.accept_mercy()
            self.offer(self.lines.thanked())
        elif choice == self.lines.plead:
            self.doses_left -= 1
            self.mission.poisoned_well.cure()
            self.offer(self.lines.spared())
        elif choice == self.lines.ask:
            self.told = True
            self.offer(self.lines.ways_out())
        elif choice:
            self.reply(self.lines.parted(), lambda: None)

    def accept_mercy(self):
        if not self.given:
            self.mission.experience.earn("Mercy given to the sick", self.mercy_points)
        self.doses_given += self.mercy.doses
        self.doses_left += self.mercy.doses
        self.mercy.spend(self.mercy.doses)

    def reply(self, lines, after_talk):
        self.begin(lines)
        self.after_talk = after_talk
        self.stage = self.finish

    def finish(self, dt, intent):
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.stage = self.rest
            self.usable.available = True
            self.after_talk()

    def remove(self):
        super().remove()
        for person in (self.host, *self.survivors):
            person.remove()
