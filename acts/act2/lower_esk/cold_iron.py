from panda3d.core import Vec3

from game.errand import Errand, ErrandLines
from game.usable import Usable


class ColdIronLines(ErrandLines):
    def __init__(self):
        super().__init__("Master Oduvar", "Can you make me stronger?", "Where is this courier?", "I have the ley-iron.", "What about the Ninth Bell?")
        self.strengthen = "Put the iron in me."
        self.read_rune = "Use it to read my rune."

    def offered(self):
        return [
            self.answer("With what? Black-market iron is flour and rust this year. I need the real thing. Order iron.", "name_price", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Two nights ago a Warden courier rode for Esk with a bar of it. His wagon came as far as the moor. He did not come at all.", "inspect", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("Bandits?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Bandits would have sold me the iron by now. Go out through the gate and look by the north wall. Mind the dogs.", "laugh", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("One bar. Enough for one piece of work. Think about which one you want.", "name_price", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def reminded(self):
        return [
            self.answer("Out of the gate, then right, up to the far corner of the moor. There is a lamp still burning on the wagon.", "inspect", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("The dogs have been at him since the night he died. They will not want to share.", "laugh", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def reported(self):
        return [
            self.answer("Ha! Hear it sing. That is Order iron, straight from Deepvault.", "laugh", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("No blade killed him. Somebody spoke his kill-rune. He carried a letter about Ravenmoor, signed by the Ninth Bell.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Then somebody inside the Order is killing the Order's own postmen. I never heard that name, and I want to keep it so.", "inspect", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("One bar, Warden. I can work it into your lattice, or draw it into needles fine enough to read what is carved in your skull. Not both.", "test_tools", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def strengthened(self):
        return [
            self.answer("Bite on this. Do not scream, the neighbours think I shoe horses.", "operate", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("It burns. It is... louder.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("It should be. The iron will settle in time, and then you decide what it wakes. Your rune stays a riddle.", "laugh", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def rune_read(self):
        return [
            self.answer("Hold still. If I sneeze, you forget your name.", "operate", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("There. Oh, that is pretty work. The rune is cut false. One stroke turned the wrong way, on purpose. The word finds nothing to hold.", "inspect", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("Who carved it?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("He signed it. A bell, no bigger than a grain of sand, with nine strokes under it.", "inspect", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("The Ninth Bell. The hand that wrote the letter gave me my life.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def after(self, outcome):
        if outcome == "read":
            return [self.answer("A master carver, inside the Order, who wants you breathing. Find him before they do.", "inspect", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        return [self.answer("A name on a letter, and a dead postman. You bought muscle, not answers. Ask somebody who reads.", "laugh", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]


class ColdIron(Errand):
    def __init__(self, mission, oduvar, courier, dogs):
        super().__init__(mission, oduvar, "oduvar", "Cold iron", ColdIronLines())
        self.courier, self.dogs = courier, dogs
        self.guarding_distance, self.chasing_distance = 10.0, 60.0
        self.iron_points, self.ley_points, self.courier_silver = 10, 3, 15
        self.case = mission.level.part("Decor_CourierCase")
        self.search = Usable("E     search the courier", courier.place + Vec3(0, 0, 0.35), self.take_iron)
        self.search.reach = 2.2
        if self.outcome:
            self.case.hide()
            return
        self.propose(
            (self.lines.strengthen, self.lines.strengthened(), "strengthened", 10),
            (self.lines.read_rune, self.lines.rune_read(), "read", 40),
        )
        self.stage = self.guard_courier

    @property
    def usables(self):
        return [] if self.outcome else [self.search]

    @property
    def tracker(self):
        if self.outcome:
            return ""
        if self.solved:
            return "See Oduvar"
        return "Find the courier" if self.accepted else ""

    def guard_courier(self, dt):
        near = self.courier.distance_to(self.mission.player.body.getPos()) < self.guarding_distance
        if near or any(dog.health < dog.full_health for dog in self.dogs):
            for dog in self.dogs:
                dog.loose = True
                dog.tracking_distance = self.chasing_distance
            self.stage = self.rest

    def take_iron(self):
        self.case.hide()
        self.mission.experience.earn("Ley-iron found", self.iron_points)
        self.mission.purse.add(self.courier_silver)
        self.mission.tell("Dog bites, but he was dead before they came. No other wound: his kill-rune was spoken. In his case, a bar of ley-iron, 15 silver and a letter: The word will be spoken at Ravenmoor. It will not take. Burn this. The Ninth Bell.", self.reading_seconds)
        self.solve()

    def finish(self, outcome, points):
        if outcome == "strengthened":
            self.mission.app.sheet.ley_points += self.ley_points
        super().finish(outcome, points)
