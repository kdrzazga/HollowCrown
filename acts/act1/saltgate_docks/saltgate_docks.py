from pathlib import Path

from panda3d.core import Vec3

from acts.act1.saltgate_docks.crate_trap import CrateTrap
from acts.act1.saltgate_docks.deeds import DockDeeds
from acts.act1.saltgate_docks.dog_cage import DogCage
from acts.act1.saltgate_docks.finale import Finale
from acts.act1.saltgate_docks.rebel_leader import RebelLeader
from game.cast import Fisherwoman, GuardDog, UnboundRebel
from game.field_mission import FieldMission
from game.usable import Usable


class SaltgateDocks(FieldMission):
    def __init__(self, app):
        super().__init__(
            app,
            Path(__file__).resolve().parent / "SaltgateDocks.glb",
            "Warehouses at the harbor were taken over by rebels.",
            ["Kill all rebels.", "Arrest their leader."],
        )

    def prepare_place(self):
        self.blocked_reach = 2.2
        self.cage = DogCage(self.level)
        self.trap = CrateTrap(self.level)

    def with_open_ways(self, work):
        return self.cage.without_bars(lambda: super(SaltgateDocks, self).with_open_ways(work))

    def create_battle(self):
        battle = super().create_battle()
        self.trap.while_fallen(lambda: battle.plan_detours(self.trap.landing, self.blocked_reach, self.trap.detours))
        self.trap.on_land = battle.take_detours
        return battle

    def create_enemies(self):
        loader, root = self.loader, self.level.root
        for post in ("CorridorRebel", "StreetRebel"):
            for marker in self.level.markers(post):
                self.battle.add_rebel(UnboundRebel(loader, root), marker)
        for marker in self.level.markers("HouseRebel"):
            self.battle.add_house_rebel(UnboundRebel(loader, root), marker, marker.getName().split("_")[1])
        for marker in self.level.markers("DeadRebel"):
            _, house, number = marker.getName().split("_")
            self.battle.add_dead_rebel(UnboundRebel(loader, root), marker, house, from_behind=number == "2")
        for marker in self.level.markers("HouseDog"):
            self.battle.add_house_dog(GuardDog(loader, root), marker, marker.getName().split("_")[1])
        for house in self.street.houses:
            house.on_open = self.battle.open_house
        for marker in self.level.markers("Dog"):
            self.battle.add_dog(GuardDog(loader, root), marker)

    def create_deeds(self):
        return DockDeeds(self.experience, self.battle, self.hero, self.trap)

    def create_plot(self):
        self.finale = Finale(self, RebelLeader(Fisherwoman(self.loader, self.level.root), self.level.marker("Fisherwoman"), self.level, self.lighting))
        return self.finale

    def create_usables(self):
        self.crossbow = self.lay_crossbow()
        return [
            Usable("E     pull the lever", self.cage.lever.grip, self.cage.lever.pull),
            Usable("E     pull the lever", self.trap.lever.grip, self.trap.lever.pull),
            Usable("E     take the keys", self.level.marker("Keys").getPos(self.level.root), self.take_keys),
            Usable("E     take the crossbow", self.crossbow.getPos(self.level.root) + Vec3(0, 0, 0.15), self.take_crossbow),
        ]

    def lay_crossbow(self):
        marker = self.level.marker("Crossbow")
        crossbow = self.hero.character.spare_crossbow()
        crossbow.reparentTo(self.level.root)
        crossbow.setPos(marker.getPos(self.level.root) + Vec3(0, 0, 0.07))
        crossbow.setH(marker.getH(self.level.root) + 80)
        crossbow.hide()
        self.street.houses[0].inside.append(crossbow)
        return crossbow

    def advance_place(self, dt):
        self.cage.advance(dt)
        self.trap.advance(dt, [*self.battle.targets, self.hero])
        if self.cage.open and not self.battle.dogs_loose:
            self.battle.release_dogs()

    def take_crossbow(self):
        self.crossbow.hide()
        self.hero.receive_crossbow()
