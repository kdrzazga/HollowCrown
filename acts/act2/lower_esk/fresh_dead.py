from panda3d.core import Vec3

from game.errand import Errand, ErrandLines
from game.usable import Usable


class FreshDeadLines(ErrandLines):
    def __init__(self):
        super().__init__("Brother Ilsen", "Can you guide me?", "What should I look for?", "I know who fills your crypt.", "Tell me about the map.")
        self.honesty = "Tell him about the blue dust."
        self.silence = "Keep the blue dust to yourself."

    def offered(self):
        return [
            self.answer("My maps are not for the Order's hounds. Prove you are not one.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Someone lays fresh dead in my crypt at night. I hear the feet. I count the bodies. I cannot see their faces.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Lend me your eyes, Warden. Go down, look at them, and tell me who they were and who brought them.", "listen", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("And then I get the map.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Then you get the map.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def reminded(self):
        return [
            self.answer("The door behind me, then down. Look at the ones on the biers and the ones on the floor.", "read_runes", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Hands, lips, tags. The dead are honest, if you look closely. And listen for feet on the stairs.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def reported(self):
        return [
            self.ask("Poor folk from the city. They were given Mercy, and they died of the Greying within days.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Mercy holds the Greying back. It does not hurry it.", "touch_graft", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.ask("Hired men carried them here. They were paid by the body, under the seal of the Royal Alchemy Archive.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("The Archive. They keep a house here, on this very street. So the Crown buys its corpses by the piece.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Is that all you saw? You breathe like a man who is still holding something.", "listen", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def told(self):
        return [
            self.ask("There was blue dust on their lips. It looked like ley-iron, ground fine.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Ley-iron. In their mouths. Saints forgive us, then this is no plague from heaven.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("You could have kept that. A hound would have. Take the whole map, Aldren, down to the oldest city.", "offer_map", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("And find a way to the papers in the Archive's house. Tessaly Ruhn, under the tavern sign, knows about paper.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def kept_back(self):
        return [
            self.ask("That is all.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Your heart says otherwise. But a bargain is a bargain.", "touch_graft", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("Here are the upper tunnels. The deep ones I keep, until you trust me.", "offer_map", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.answer("If you want the papers in the Archive's house, ask Tessaly Ruhn, under the tavern sign.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def after(self, outcome):
        if outcome == "trusted":
            return [self.answer("Every tunnel I ever touched is on it. The road under the Archive's house too.", "offer_map", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        return [self.answer("The upper tunnels are yours. The deep ones wait for an honest word.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]


class FreshDead(Errand):
    def __init__(self, mission, ilsen, bodies, carriers, posts):
        super().__init__(mission, ilsen, "ilsen", "The fresh dead", FreshDeadLines())
        self.carriers = carriers
        self.posts = posts
        self.clue_points, self.writ_points, self.carriers_silver = 5, 10, 16
        self.until_carriers = 7.0
        self.carrier_health = 65.0
        self.found = 0
        self.attackers = []
        self.clues = [
            self.clue(bodies[0], "A woman, a weaver by her hands. Blue-grey dust at the corners of her mouth, fine as flour. It hums when I touch it. Ley-iron."),
            self.clue(bodies[5], "He still holds a vial of Mercy, with the Church's seal. Empty. He drank it, and the Greying took him all the same."),
            self.clue(bodies[6], "A linen tag on the ankle. A number, a date three days old, and the stamp of the Royal Alchemy Archive. Someone keeps count."),
        ]
        self.writ = Usable("E     search the carrier", Vec3(0), self.read_writ)
        self.writ.reach = 2.2
        self.writ.available = False
        if not self.outcome:
            self.propose(
                (self.lines.honesty, self.lines.told(), "trusted", 40),
                (self.lines.silence, self.lines.kept_back(), "wary", 20),
            )

    @property
    def usables(self):
        return [] if self.outcome else [*self.clues, self.writ]

    @property
    def tracker(self):
        if self.outcome:
            return ""
        if self.solved:
            return "See Ilsen"
        if self.attackers:
            alive = sum(carrier.alive for carrier in self.attackers)
            return f"Carriers: {alive}" if alive else "Search them"
        return f"Clues: {self.found} of {len(self.clues)}" if self.accepted or self.found else ""

    def clue(self, body, words):
        clue = Usable("E     examine the body", body.middle + Vec3(0, 0, 0.15), lambda: self.examine(words))
        clue.reach = 1.8
        return clue

    def examine(self, words):
        self.found += 1
        self.mission.experience.earn("Dead examined ({})", self.clue_points)
        self.mission.tell(words, self.reading_seconds)
        if self.found == len(self.clues):
            self.stage = self.await_carriers

    def await_carriers(self, dt):
        self.until_carriers -= dt
        if self.until_carriers <= 0 and self.mission.in_catacombs_depth:
            self.send_carriers()
            self.mission.tell("A voice on the stairs: Someone is down there. No witnesses, that was the deal.")
            self.stage = self.watch_carriers

    def send_carriers(self):
        battle = self.mission.battle
        for character, post in zip(self.carriers, self.posts):
            character.actor.show()
            carrier = battle.add_carrier(character, post, self.carrier_health)
            self.attackers.append(carrier)

    def watch_carriers(self, dt):
        if any(carrier.alive for carrier in self.attackers):
            return
        self.writ.available = True
        self.stage = self.guard_writ

    def guard_writ(self, dt):
        nearest = min(self.attackers, key=lambda carrier: carrier.distance_to(self.mission.player.body.getPos()))
        self.writ.place = nearest.place + Vec3(0, 0, 0.35)

    def read_writ(self):
        self.stage = self.rest
        self.mission.experience.earn("Carriers' writ found", self.writ_points)
        self.mission.purse.add(self.carriers_silver)
        self.mission.tell("16 silver, and a writ with the seal of the Royal Alchemy Archive: Eight silver for each body, laid in the old crypt by night. Ilsen should hear this.", self.reading_seconds)
        self.solve()

    def remove(self):
        if not self.attackers:
            for character in self.carriers:
                character.actor.cleanup()
