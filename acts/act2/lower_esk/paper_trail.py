import math

from game.errand import Errand, ErrandLines
from game.usable import Usable


class PaperTrailLines(ErrandLines):
    def __init__(self):
        super().__init__("Tessaly Ruhn", "What do you want?", "How do I get at the papers?", "I have your papers.", "What about the Great Archive?")
        self.hand_over = "Hand over everything."
        self.burn_names = "Burn the list of names first."

    def offered(self):
        return [
            self.answer("Papers. The Royal Alchemy Archive keeps a house in Esk, and a records room in it, behind two doors I can't open.", "count_favours", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("What is in them?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Debts and deeds. Nothing that should trouble a Warden's sleep.", "shrug", lie=True, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Here, a pass. You are a wool merchant with a tax complaint. The sentry will let you stand in the front office.", "show_pass", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Draw a blade, or step behind the counter where he can see you, and he throws you out. Stay, and you are a dead merchant.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Bring me the papers, and I'll cut you a seal that opens any door the Crown has.", "show_seals", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def reminded(self):
        return [
            self.answer("It's the big house next door, with the great sign over the door. The keys hang behind the counter, on the left.", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Go round the right end of the counter and keep to the back wall. I paid the clerks to look at their ink.", "count_favours", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("The same keys open the side door, in the alley right here. Both sentries stand out front, so nobody watches it.", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Or give them all a reason to leave. There's a haystack behind the house, right under two windows that don't shut.", "shrug", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def reported(self):
        return [
            self.answer("Quick, before the street sees. Is it all there?", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("Debts and deeds, you said. It is a register of the dead. Doses, days, bodies. They call them trials.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("The house here only counts them. The orders come from the Great Archive. And there is a list. Forty names, still alive.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Forty names somebody would pay to see. Or to hide. Give it here, Warden.", "count_favours", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def handed_over(self):
        return [
            self.ask("Take it. What happens to the names?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("They'll be safe with me. Nobody will ever hear them.", "shrug", lie=True, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Your seal, as promised. It will pass at the gate of the Great Archive, if you don't let them hold it to the light.", "show_seals", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("And twenty silver. I pay my debts. Oduvar takes silver, if you want your iron looked at.", "count_favours", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def burnt(self):
        return [
            self.ask("The register is yours. The names go in the lamp.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Do you know what that was worth? No. You do, don't you.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("My sister's name was on it. I wanted to see if you would sell her.", "shrug", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Here. My best seal, not the one I had ready for you. It opens the Great Archive, and it stands the light.", "show_seals", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("And twenty silver. I pay my debts. Oduvar takes silver, if you want your iron looked at.", "count_favours", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def after(self, outcome):
        if outcome == "respected":
            return [self.answer("This house only keeps the count. Whoever ordered those deaths sits in the Great Archive. My seal gets you in. Come back alive, Warden.", "show_pass", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        return [self.answer("The Great Archive gave the orders, and this house kept the count. You have a seal for the gate. We're even.", "shrug", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]


class PaperTrail(Errand):
    def __init__(self, mission, tessaly, sentries):
        super().__init__(mission, tessaly, "tessaly", "The paper trail", PaperTrailLines())
        self.sentries = sentries
        self.papers_points, self.unseen_points, self.bloodless_points = 10, 30, 15
        self.door_points, self.smoke_points, self.fee = 10, 20, 20
        self.door_opened = False
        self.building = (76.6, 92.0), (4.8, 22.0)
        self.counter = 10.3
        self.has_keys, self.raised_alarm, self.chasing = False, False, False
        self.warners = []
        self.patience, self.time_to_leave = 5.0, 5.0
        self.wounded_leash, self.whole_city = 12.0, 1000.0
        self.hunted = False
        self.papers = mission.level.part("Decor_ChanceryPapers")
        root = mission.level.root
        self.keys = Usable("E     take the keys", mission.level.marker("Keys").getPos(root), self.take_keys)
        self.register = Usable("E     take the papers", mission.level.marker("ChanceryPapers").getPos(root), self.take_papers)
        self.register.reach = 1.8
        self.stage = self.guard_office
        if self.outcome:
            self.papers.hide()
            mission.level.part("Decor_Keys").hide()
            return
        self.propose(
            (self.lines.hand_over, self.lines.handed_over(), "paid", 20),
            (self.lines.burn_names, self.lines.burnt(), "respected", 40),
        )

    @property
    def usables(self):
        return [] if self.outcome else [self.keys, self.register]

    @property
    def tracker(self):
        if self.warners:
            return f"Leave: {math.ceil(max(0.0, self.time_to_leave))}"
        if self.outcome:
            return ""
        if self.solved:
            return "See Tessaly"
        if self.has_keys:
            return "Take the papers"
        return "Find the keys" if self.accepted else ""

    @property
    def papers_taken(self):
        return self.solved or bool(self.outcome)

    @property
    def steps_outside(self):
        place = self.mission.player.body.getPos()
        (west, east), (south, north) = self.building
        aside = max(west - place.x, 0.0, place.x - east)
        along = max(south - place.y, 0.0, place.y - north)
        return math.hypot(aside, along)

    @property
    def unwelcome(self):
        if self.steps_outside > 0 or self.mission.player.body.getZ() < -1.0:
            return False
        behind_counter = self.mission.player.body.getY() > self.counter
        return behind_counter or self.mission.hero.threatening or not (self.accepted or self.outcome)

    def notice_open_door(self):
        if not self.door_opened and any(door.opened for door in self.mission.street.doors):
            self.door_opened = True
            self.mission.experience.earn("Archive door opened", self.door_points)

    def guard_office(self, dt):
        self.notice_open_door()
        if any(sentry.alive and sentry.alarmed for sentry in self.sentries):
            self.chase()
        elif self.warners and self.has_keys and not self.unwelcome:
            self.sound_alarm()
        elif not self.unwelcome:
            self.forget_warning()
        elif self.warners:
            self.count_down(dt)
        else:
            self.look_for_intruder()

    def look_for_intruder(self):
        self.warners = [sentry for sentry in self.sentries if sentry.spots(self.mission.hero, self.mission.battle.sight)]
        if self.warners:
            self.time_to_leave = self.patience
            self.mission.tell("Sentry: Leave! Now!", self.patience)

    def count_down(self, dt):
        self.time_to_leave -= dt
        self.warners = [sentry for sentry in self.warners if sentry.alive]
        for sentry in self.warners:
            sentry.watched = self.mission.hero.place
        if self.time_to_leave <= 0:
            self.sound_alarm()

    def sound_alarm(self):
        for sentry in self.warners:
            self.mission.battle.spread_alarm(sentry)

    def hunt_thief(self):
        if not self.hunted:
            self.hunted = self.chasing = self.raised_alarm = True
            self.mission.tell("Sentry: Thief! He has the keys! Hunt him down!", 6.0)
        for sentry in self.sentries:
            sentry.tracking_distance = self.whole_city

    def forget_warning(self):
        for sentry in self.warners:
            sentry.watched = None
        self.warners = []

    def chase(self):
        self.forget_warning()
        if self.has_keys:
            self.hunt_thief()
            return
        if not self.chasing:
            self.chasing = self.raised_alarm = True
            self.mission.tell("Sentry: You were warned! Seize him!", 6.0)
        wounded = any(sentry.health < sentry.full_health for sentry in self.sentries)
        if self.steps_outside > (self.wounded_leash if wounded else 0.0):
            self.chasing = False
            for sentry in self.sentries:
                sentry.stand_down()

    def take_keys(self):
        self.has_keys = True
        self.mission.take_keys()

    def take_papers(self):
        self.papers.hide()
        self.mission.experience.earn("Archive papers taken", self.papers_points)
        if self.mission.hay_fire.burning:
            self.mission.experience.earn("Papers stolen under cover of smoke", self.smoke_points)
        self.mission.tell("A register of the dead: dose, days, body, the word trial beside each. Every page goes for approval to the Great Archive, and every seal shows a bell tower over a crypt: the Grand Cathedral. And a list of forty names, still living, for the next trial.", self.reading_seconds)
        self.solve()

    def finish(self, outcome, points):
        if not self.raised_alarm:
            self.mission.experience.earn("Unseen in the Archive's house", self.unseen_points)
        elif all(sentry.alive for sentry in self.sentries):
            self.mission.experience.earn("No blood in the Archive's house", self.bloodless_points)
        self.mission.purse.add(self.fee)
        super().finish(outcome, points)
