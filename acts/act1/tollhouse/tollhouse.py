from pathlib import Path

from panda3d.core import Vec3

from acts.act1.tollhouse.briefing import Briefing
from acts.act1.tollhouse.meeting import Meeting
from game.ally import Ally
from game.battle import Battle
from game.bystander import Bystander
from game.cast import CaelanVey, CrownSoldier, GuardDog, RebelInformant, UnboundRebel
from game.field_mission import FieldMission
from game.plot import Storyline
from game.sight import CarefulSight
from game.usable import Usable


class Tollhouse(FieldMission):
    def __init__(self, app):
        super().__init__(
            app,
            Path(__file__).resolve().parent / "Tollhouse.glb",
            "A rebel informant hides by the old toll road.",
            ["Find the rebel informant.", "Search the Tollhouse."],
        )

    def prepare_place(self):
        self.drowning_height = -3.5
        self.hero.receive_crossbow()
        ledger = self.level.part("Decor_Ledger")
        ledger.hide()
        self.street.houses[0].inside.append(ledger)

    def place_of(self, name):
        return self.level.marker(name).getPos(self.level.root)

    def create_battle(self):
        return Battle(self.level, self.lighting, CarefulSight(self.level), self.hero)

    def create_enemies(self):
        loader, root = self.loader, self.level.root
        for marker in self.level.markers("RowRebel"):
            self.battle.add_rebel(UnboundRebel(loader, root), marker)
        for marker in self.level.markers("RowDog"):
            self.battle.add_rebel_dog(GuardDog(loader, root), marker)
        self.soldier = Ally(CrownSoldier(loader, root), self.level.marker("Soldier"), self.level)
        self.battle.add_ally(self.soldier)

    def create_plot(self):
        stages = sorted(self.level.markers("Advance"), key=lambda marker: int(marker.getName().split("_")[1]))
        self.meeting = Meeting(self, self.bystander(CaelanVey, "Caelan"), self.bystander(RebelInformant, "KoobahArrival"), self.place_of("HouseEntry"))
        self.briefing = Briefing(self, self.soldier, [stage.getPos(self.level.root) for stage in stages], self.place_of("SoldierExit"))
        return Storyline([self.meeting, self.briefing])

    def bystander(self, person, marker):
        return Bystander(person(self.loader, self.level.root), self.level.marker(marker), self.level, self.lighting)

    def create_usables(self):
        return [
            Usable("E     take the keys", self.place_of("Keys"), self.take_keys),
            Usable("E     read the ledger", self.place_of("Ledger") + Vec3(0, 0, 0.10), self.read_ledger),
        ]

    def read_ledger(self):
        self.complete("The Mercy was bound for one noble estate. Forty people, and enough elixir for a whole city.", ["You found the ledger."])
