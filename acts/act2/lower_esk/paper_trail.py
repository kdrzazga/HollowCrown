from panda3d.core import Vec3

from game.errand import Errand, ErrandLines
from game.usable import Usable


class PaperTrailLines(ErrandLines):
    def __init__(self):
        super().__init__("Tessaly Ruhn", "What do you want?", "How do I get at the papers?", "I have your papers.", "What about the Archive?")
        self.hand_over = "Hand over everything."
        self.burn_names = "Burn the list of names first."

    def offered(self):
        return [
            self.answer("Papers. Locked in the Chancery's records room, behind two doors I can't open.", "count_favours", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("What is in them?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Debts and deeds. Nothing that should trouble a Warden's sleep.", "shrug", lie=True, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Here, a pass. You are a wool merchant with a tax complaint. The sentry will let you stand in the front office.", "show_pass", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Draw a blade, or step behind the counter where he can see you, and you are a dead merchant.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Bring me the papers, and I'll cut you a seal that opens any door the Crown has.", "show_seals", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def reminded(self):
        return [
            self.answer("It's the big house next door, with the brass plate. The keys hang behind the counter, on the left.", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Go round the right end of the counter and keep to the back wall. I paid the clerks to look at their ink.", "count_favours", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("The same keys open the side door, in the alley right here. The second sentry watches the other one.", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def reported(self):
        return [
            self.answer("Quick, before the street sees. Is it all there?", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("Debts and deeds, you said. It is a register of the dead. Doses, days, bodies. They call them trials.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("All of it signed for by the Royal Alchemy Archive. And there is a list. Forty names, still alive.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Forty names somebody would pay to see. Or to hide. Give it here, Warden.", "count_favours", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def handed_over(self):
        return [
            self.ask("Take it. What happens to the names?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("They'll be safe with me. Nobody will ever hear them.", "shrug", lie=True, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Your seal, as promised. It will pass at the Archive's gate, if you don't let them hold it to the light.", "show_seals", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def burnt(self):
        return [
            self.ask("The register is yours. The names go in the lamp.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Do you know what that was worth? No. You do, don't you.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("My sister's name was on it. I wanted to see if you would sell her.", "shrug", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Here. My best seal, not the one I had ready for you. It opens the Archive, and it stands the light.", "show_seals", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def after(self, outcome):
        if outcome == "respected":
            return [self.answer("Whoever signed for those bodies sits in the Royal Alchemy Archive. My seal gets you in. Come back alive, Warden.", "show_pass", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        return [self.answer("The Royal Alchemy Archive signed for the bodies. You have a seal. We're even.", "shrug", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]


class PaperTrail(Errand):
    def __init__(self, mission, tessaly, sentries):
        super().__init__(mission, tessaly, "tessaly", "The paper trail", PaperTrailLines())
        self.sentries = sentries
        self.papers_points, self.unseen_points, self.bloodless_points = 10, 30, 15
        self.building = (76.6, 92.0), (4.8, 22.0)
        self.counter = 10.3
        self.has_keys, self.challenged = False, False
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
        if self.outcome:
            return ""
        if self.solved:
            return "See Tessaly"
        if self.has_keys:
            return "Take the papers"
        return "Find the keys" if self.accepted else ""

    @property
    def trespassing(self):
        place = self.mission.player.body.getPos()
        (west, east), (south, north) = self.building
        if not (west < place.x < east and south < place.y < north) or place.z < -1.0:
            return False
        return place.y > self.counter or not (self.accepted or self.outcome)

    def guard_office(self, dt):
        trespassing = self.trespassing
        for sentry in self.sentries:
            sentry.barring = trespassing
        if not self.challenged and any(sentry.alarmed for sentry in self.sentries):
            self.challenged = True
            self.mission.tell("Sentry: You there! That's the Warden from the boards! Seize him!", 6.0)

    def take_keys(self):
        self.has_keys = True
        self.mission.take_keys()

    def take_papers(self):
        self.papers.hide()
        self.mission.experience.earn("Chancery papers taken", self.papers_points)
        self.mission.tell("A register of the dead: dose, days, body, the word trial beside each. Signed for by the Royal Alchemy Archive. And a list of forty names, still living, for the next trial.", self.reading_seconds)
        self.solve()

    def finish(self, outcome, points):
        if not any(sentry.alarmed for sentry in self.sentries):
            self.mission.experience.earn("Unseen in the Chancery", self.unseen_points)
        elif all(sentry.alive for sentry in self.sentries):
            self.mission.experience.earn("No blood in the Chancery", self.bloodless_points)
        super().finish(outcome, points)
