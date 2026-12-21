from panda3d.core import Vec3

from game.companion import KoobahCompanion, RearguardCompanion, UnboundCompanion
from game.conversation import Line
from game.cut_scene import CutScene, Shot
from game.talk import TalkPlot
from game.orders import BandColumn, BandSquad, KeepFormation
from game.usable import Usable


class SupportLines:
    def __init__(self):
        self.knight, self.koobah, self.captain = "Ser Aldren Vey", "Koobah", "Unbound captain"
        self.pay, self.decline = "Pay 16 silver.", "Not now."

    def arrival(self):
        return [
            Line(self.knight, "The tunnel ends under the cathedral close. Ilsen kept his word.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Every page of that register went to the Great Archive, and every seal on it was the same. A bell tower over a crypt.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "The Great Archive is no house outside the city. It lies under the Grand Cathedral, beneath the altar the whole kingdom prays at.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Doses, days, bodies. Whatever they do with the dead, they do it down there.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def sent_by_caelan(self):
        return [
            Line(self.koobah, "Warden. Easy. Your brother sent me.", "give_directions", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Koobah. The last time I saw you, you were shouting for guards.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.koobah, "And the last time Caelan saw you, you carried him out of a burning abbey alive. He says that settles it.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Is he safe?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.koobah, "Safer than you. He can't come, the Order would smell him. So he sent me, and five of ours.", "give_directions", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.koobah, "We know the cathedral's drains and its gravediggers. Point us at whatever you need opened, or dead.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Stay close and keep your heads down. We go under the cathedral.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def sent_by_fisherwoman(self):
        return [
            Line(self.koobah, "Warden. Hold your blade. We're not here to fight you.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Koobah. Who sent you?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.koobah, "An old woman from Saltgate. You let her walk away from the docks when the law said chains.", "give_directions", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.koobah, "She says the sea pays back what it is given. So here we are. Me, and five of ours.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Since when do the Unbound follow a Warden?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.koobah, "We don't. We follow her. And she says you are going where the Greying is born.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Under the cathedral. Stay close.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def offer(self):
        return [
            Line(self.captain, "That's far enough, Warden. Eight clubs say you're alone.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "I'm not here for you. I'm going under the cathedral.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.captain, "Then you're mad, or you know something. Either way, you'll need more arms than your own.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.captain, "Sixteen silver, and the eight of us go wherever you go, until this night is over.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def hired(self):
        return [Line(self.captain, "Done. Lead, Warden. We'll make the noise.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def too_poor(self):
        return [Line(self.captain, "Sixteen, Warden. Count again. We'll wait among the graves.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def declined(self):
        return [Line(self.captain, "Suit yourself. We'll wait among the graves, if you change your mind.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]


class Support(TalkPlot):
    def __init__(self, mission, sender, leader, band, arrival_seen):
        super().__init__(mission, leader)
        self.sender, self.leader, self.band = sender, leader, band
        self.lines = SupportLines()
        self.price = 16
        self.squad_size = 5
        self.talking_distance = 4.0
        self.companions = []
        self.usable = Usable("E     talk to the Unbound captain", leader.place + Vec3(0, 0, 1.2), self.offer_again)
        self.usable.reach, self.usable.available = 2.6, False
        self.arrival = None if arrival_seen else self.create_arrival()
        self.meeting = None if arrival_seen else self.create_meeting()
        self.stage = self.watch_scenes
        for person, _ in self.people:
            person.appear()
        if arrival_seen:
            self.settle()

    @staticmethod
    def sender_of(story):
        if story.get("caelan") == "alive":
            return "caelan"
        if story.get("fisherwoman") == "freed":
            return "fisherwoman"
        return "captain"

    @property
    def scenes(self):
        return [scene for scene in (self.arrival, self.meeting) if scene]

    @property
    def people(self):
        return [(self.leader, "Captain" if self.sender == "captain" else "Koobah"), *((person, f"Unbound_{number}") for number, person in enumerate(self.band, 1))]

    def create_arrival(self):
        lines = self.lines.arrival()
        walking_in = Shot((1.4, 3.4, 1.7), (0, 0, 1.5), beside_player=True)
        ahead = Shot((0.55, -2.6, 1.95), (0, 9.0, 2.6), beside_player=True)
        cycle = walking_in, ahead
        end = self.mission.level.marker("ArrivalEnd").getPos(self.mission.level.root)
        return CutScene(self.mission, lines, [cycle[index % 2] for index in range(len(lines))], {}, lambda: True, end)

    def create_meeting(self):
        story_lines = {"caelan": self.lines.sent_by_caelan, "fisherwoman": self.lines.sent_by_fisherwoman, "captain": self.lines.offer}
        lines = story_lines[self.sender]()
        leader = self.leader.place
        aldren = self.mission.level.marker("ArrivalEnd").getPos(self.mission.level.root)
        wide = Shot(aldren + Vec3(-3.0, -5.0, 2.4), leader + Vec3(2.0, 1.0, 1.2))
        on_leader = Shot(aldren + Vec3(1.2, -0.7, 1.75), leader + Vec3(0, 0, 1.6))
        on_aldren = Shot(leader + Vec3(-1.4, 0.9, 1.8), aldren + Vec3(0, 0, 1.55))
        shots = [wide, *(on_aldren if line.speaker == self.lines.knight else on_leader for line in lines[1:])]
        actors = {} if self.sender == "captain" else {self.lines.koobah: self.leader}
        return CutScene(self.mission, lines, shots, actors, lambda: self.arrival.finished)

    def advance(self, dt, intent):
        hero = self.mission.player.body.getPos()
        for person, _ in self.people:
            if person.present and not self.companions:
                person.advance(dt, hero if (person.place - hero).length() < 9.0 else None)
        self.stage(dt, intent)

    def watch_scenes(self, dt, intent):
        if self.meeting.finished:
            self.settle()

    def settle(self):
        story = self.mission.app.story
        if self.sender != "captain" or story.get("crucible_support") == "hired":
            story["crucible_support"] = self.sender if self.sender != "captain" else "hired"
            self.join()
            return
        for person, _ in self.people:
            person.appear()
        self.stage = self.await_letter

    def await_letter(self, dt, intent):
        if not self.mission.letter.open:
            self.offer_again()

    def offer_again(self):
        self.usable.available = False
        self.begin([], [self.lines.pay, self.lines.decline])
        self.stage = self.bargain

    def bargain(self, dt, intent):
        choice = self.converse(dt, intent)
        if not choice:
            return
        purse = self.mission.purse
        if choice == self.lines.pay and purse.can_pay(self.price):
            purse.pay(self.price)
            self.mission.app.story["crucible_support"] = "hired"
            self.begin(self.lines.hired())
            self.stage = self.part_with_silver
            return
        self.begin(self.lines.too_poor() if choice == self.lines.pay else self.lines.declined())
        self.stage = self.wait

    def part_with_silver(self, dt, intent):
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.join()

    def wait(self, dt, intent):
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.usable.available = True
            self.stage = self.rest

    def join(self):
        mission = self.mission
        level, battle = mission.level, mission.battle
        for person, marker in self.people:
            person.leave()
            if person is self.leader and self.sender != "captain":
                companion = KoobahCompanion(mission.create_koobah(), level.marker(marker), level)
            elif person is self.band[-1] and self.sender == "captain":
                companion = RearguardCompanion(mission.create_unbound(), level.marker(marker), level)
            else:
                companion = UnboundCompanion(mission.create_unbound(), level.marker(marker), level)
            battle.add_ally(companion)
            companion.character.wardrobe.wear(**person.character.wardrobe.worn)
            self.companions.append(companion)
        if self.sender == "captain":
            self.form_squads()
        self.stage = self.rest

    def form_squads(self):
        fighters = [companion for companion in self.companions if not companion.sheltered]
        squads = [BandSquad(fighters[start:start + self.squad_size]) for start in range(0, len(fighters), self.squad_size)]
        column = BandColumn(self.mission.narrows)
        for squad in squads:
            for slot, member in enumerate(squad.members):
                member.take_order(KeepFormation(squads, squad, slot, column))

    def remove(self):
        super().remove()
        for person, _ in self.people:
            person.remove()
