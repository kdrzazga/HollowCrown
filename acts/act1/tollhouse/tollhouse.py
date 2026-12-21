from pathlib import Path

from panda3d.core import Vec3

from acts.act1.tollhouse.ambush import Ambush
from acts.act1.tollhouse.briefing import Briefing
from acts.act1.tollhouse.meeting import Meeting
from game.ally import Ally
from game.battle import Battle
from game.bystander import Bystander
from game.cast import CaelanVey, CrownSoldier, DockGuard, GuardDog, RebelInformant, UnboundRebel
from game.field_mission import FieldMission
from game.plot import Storyline
from game.pockets import Pockets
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
        self.ambush_house = "back yard"
        ledger = self.level.part("Decor_Ledger")
        ledger.hide()
        self.street.houses[0].inside.append(ledger)

    @property
    def tally(self):
        return f"Rebels left: {sum(rebel.alive and not rebel.shut_in for rebel in self.battle.rebels)}"

    def places_along(self, name):
        return [marker.getPos(self.level.root) for marker in sorted(self.level.markers(name), key=lambda marker: int(marker.getName().split("_")[1]))]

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
        self.battle.add_bribed_guard(DockGuard(loader, root), self.level.marker("Guard_1"), self.ambush_house)
        self.bribed_guard = self.battle.rebels[-1]
        for name in ("Guard_2", "Guard_3"):
            self.battle.add_house_rebel(UnboundRebel(loader, root), self.level.marker(name), self.ambush_house)
        self.soldier = Ally(CrownSoldier(loader, root), self.level.marker("Soldier"), self.level)
        self.battle.add_ally(self.soldier)

    def create_plot(self):
        self.meeting = Meeting(self, self.bystander(CaelanVey, "Caelan"), self.bystander(RebelInformant, "KoobahArrival"), self.place_of("HouseEntry"))
        self.briefing = Briefing(self, self.soldier, self.places_along("Advance"), self.place_of("SoldierExit"))
        self.ambush = Ambush(self, self.meeting, self.street.doors[-1], self.ambush_house)
        return Storyline([self.meeting, self.briefing, self.ambush])

    def bystander(self, person, marker):
        return Bystander(person(self.loader, self.level.root), self.level.marker(marker), self.level, self.lighting)

    def create_usables(self):
        return [
            Usable("E     take the keys", self.place_of("Keys"), self.take_keys),
            Usable("E     read the ledger", self.place_of("Ledger") + Vec3(0, 0, 0.10), self.read_ledger),
            Pockets(self.soldier, 8, self),
            Pockets(self.bribed_guard, 10, self),
        ]

    def read_ledger(self):
        self.complete("The Mercy was bound for one noble estate. Forty people, and enough elixir for a whole city.", ["You found the ledger."])
