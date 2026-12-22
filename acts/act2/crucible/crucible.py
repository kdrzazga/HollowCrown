import random
from pathlib import Path

from acts.act2.crucible.entrance_trap import EntranceTrap
from acts.act2.crucible.garrison import CloseSoldier, Garrison
from acts.act2.crucible.laboratory import CryptDoor, Doorkeeper, Laboratory
from acts.act2.crucible.support import Support
from game.bombs import BombCache
from game.bystander import Bystander
from game.cast import Churchman, CrownSoldier, CrucibleBrother, LanternWarden, RebelInformant, SynodMember, UnboundRebel
from game.field_mission import FieldMission
from game.lent_crossbow import LentCrossbow
from game.plot import Storyline
from game.stairway import Stairway


class Crucible(FieldMission):
    def __init__(self, app):
        self.message = "The Archive's seals lead to the Grand Cathedral. The Great Archive lies beneath it, and so does the answer."
        self.objectives = ["Find the way under the Grand Cathedral.", "Find out what the Great Archive hides.", "Free whoever they keep down there, if you can."]
        super().__init__(app, Path(__file__).resolve().parent / "Crucible.glb", self.message, self.objectives)
        if self.support.meeting:
            self.letter.hide()
            self.letter.open = False
            self.support.meeting.after.append(self.show_objectives)

    def prepare_place(self):
        self.drowning_height = -9.0
        self.app.story.pop("koobah_companion", None)
        self.hero.receive_crossbow()
        self.koobah_look = {"face": "2", "headgear": "coif", "layer": "hood", "colour": "slate"}

    def create_enemies(self):
        level, root = self.level, self.level.root
        self.battle.stairway = Stairway(level.marker("StairTop").getPos(root), level.marker("StairFoot").getPos(root))
        self.hero.attackers_at_once = 3
        self.squads = {}
        for marker in level.markers("CloseSoldier"):
            soldier = self.post_guard(CrownSoldier(self.loader, root), marker, CloseSoldier)
            soldier.character.wardrobe.wear(headgear="nasal helm", livery="crimson")
            self.squads.setdefault(marker.getName().split("_")[1], []).append(soldier)
        self.lab_wardens = []
        for marker in level.markers("LabWarden"):
            warden = self.post_guard(LanternWarden(self.loader, root), marker)
            warden.character.wardrobe.wear(headgear="lantern helm")
            warden.full_health = warden.health = 110.0
            self.lab_wardens.append(warden)

    def post_guard(self, character, marker, kind=Garrison):
        guard = kind(character, marker, self.level)
        self.battle.settle(guard, self.battle.rebels)
        return guard

    def with_open_ways(self, work):
        crypt_door = self.level.solids_of("Solid_CryptDoor")
        crypt_door.stash()
        result = super().with_open_ways(work)
        crypt_door.unstash()
        return result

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
        band_size = 15 if sender == "captain" else 5
        self.narrows = [((31.0, 48.6), (-19.2, -8.4))]
        band = [self.waiting(self.create_unbound(), f"Unbound_{number}", chance) for number in range(1, band_size + 1)]
        self.support = Support(self, sender, leader, band, bool(story.get("crucible_arrival_seen")))
        self.lent_crossbow = LentCrossbow(self)
        self.crypt_door = CryptDoor(self, story.get("crucible_door") == "opened")
        keeper = Bystander(Churchman(self.loader, self.level.root), self.level.marker("Doorkeeper"), self.level, self.lighting)
        keeper.character.wardrobe.wear(hat="skullcap", rank="priest")
        self.doorkeeper = Doorkeeper(self, keeper, self.crypt_door)
        brothers = [Bystander(CrucibleBrother(self.loader, self.level.root), marker, self.level, self.lighting) for marker in self.level.markers("Brother")]
        alchemists = [Bystander(SynodMember(self.loader, self.level.root), marker, self.level, self.lighting) for marker in self.level.markers("Alchemist")]
        for alchemist, office in zip(alchemists, ("church", "mines")):
            alchemist.character.wardrobe.wear(office=office)
        self.laboratory = Laboratory(self, brothers, alchemists)
        self.entrance_trap = EntranceTrap(self)
        self.bomb_cache = BombCache(self)
        return Storyline([self.support, *self.support.scenes, self.doorkeeper, self.laboratory, self.laboratory.scene])

    def waiting(self, character, marker, chance):
        if isinstance(character, UnboundRebel):
            character.wardrobe.wear_random(chance)
        return Bystander(character, self.level.marker(marker), self.level, self.lighting)

    def create_usables(self):
        return [self.support.usable, *self.lent_crossbow.usables, self.crypt_door, self.doorkeeper.usable, *self.laboratory.usables, self.bomb_cache.usable]

    def advance_place(self, dt):
        self.lent_crossbow.advance()
        self.entrance_trap.advance(dt)
        for squad in self.squads.values():
            if any(soldier.alarmed and soldier.alive for soldier in squad):
                for soldier in squad:
                    soldier.alarmed = True

    def stop(self):
        self.entrance_trap.remove()
        super().stop()

    def show_objectives(self):
        self.app.story["crucible_arrival_seen"] = True
        self.close("OBJECTIVES:", self.message, self.objectives, "Click or press E to begin", self.begin)

    @property
    def tally(self):
        standing = sum(companion.alive for companion in self.support.companions)
        company = f"Unbound with you: {standing}" if self.support.companions else ""
        return "     ".join(part for part in (company, self.laboratory.tracker) if part)
