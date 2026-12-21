import random
from pathlib import Path

from acts.act2.crucible.support import Support
from game.bystander import Bystander
from game.cast import RebelInformant, UnboundRebel
from game.field_mission import FieldMission
from game.lent_crossbow import LentCrossbow
from game.plot import Storyline


class Crucible(FieldMission):
    def __init__(self, app):
        self.message = "The Archive's seals lead to the Grand Cathedral. The Great Archive lies beneath it, and so does the answer."
        self.objectives = ["Find the way under the Grand Cathedral.", "Find out what the Great Archive hides."]
        super().__init__(app, Path(__file__).resolve().parent / "Crucible.glb", self.message, self.objectives)
        if self.support.meeting:
            self.letter.hide()
            self.letter.open = False
            self.support.meeting.after.append(self.show_objectives)

    def prepare_place(self):
        self.drowning_height = -3.0
        self.hero.receive_crossbow()
        self.koobah_look = {"face": "2", "headgear": "coif", "layer": "hood", "colour": "slate"}

    def create_koobah(self):
        return RebelInformant(self.loader, self.level.root)

    def create_unbound(self):
        return UnboundRebel(self.loader, self.level.root)

    def create_plot(self):
        story = self.app.story
        sender = Support.sender_of(story)
        chance = random.Random(41)
        leader_marker = "Captain" if sender == "captain" else "Koobah"
        leader = self.waiting(self.create_unbound() if sender == "captain" else self.create_koobah(), leader_marker, chance)
        band_size = 7 if sender == "captain" else 5
        band = [self.waiting(self.create_unbound(), f"Unbound_{number}", chance) for number in range(1, band_size + 1)]
        self.support = Support(self, sender, leader, band, bool(story.get("crucible_arrival_seen")))
        self.lent_crossbow = LentCrossbow(self)
        return Storyline([self.support, *self.support.scenes])

    def waiting(self, character, marker, chance):
        if isinstance(character, UnboundRebel):
            character.wardrobe.wear_random(chance)
        return Bystander(character, self.level.marker(marker), self.level, self.lighting)

    def create_usables(self):
        return [self.support.usable, *self.lent_crossbow.usables]

    def advance_place(self, dt):
        self.lent_crossbow.advance()

    def show_objectives(self):
        self.app.story["crucible_arrival_seen"] = True
        self.close("OBJECTIVES:", self.message, self.objectives, "Click or press E to begin", self.begin)

    @property
    def tally(self):
        standing = sum(companion.alive for companion in self.support.companions)
        return f"Unbound with you: {standing}" if self.support.companions else ""
