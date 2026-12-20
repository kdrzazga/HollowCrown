from pathlib import Path

from panda3d.core import Fog, Vec3

from acts.act1.saltgate_docks.crate_trap import CrateTrap
from acts.act1.saltgate_docks.deeds import Deeds
from acts.act1.saltgate_docks.dog_cage import DogCage
from acts.act1.saltgate_docks.finale import Finale
from acts.act1.saltgate_docks.rebel_leader import RebelLeader
from game.archery import Archery
from game.avatar import Avatar
from game.battle import Battle
from game.cast import AldrenVey, Fisherwoman, GuardDog, LowDetailLoader, UnboundRebel
from game.controls import Intent
from game.hero import Hero
from game.houses import Street
from game.lighting import LevelLighting
from game.mission import Mission
from game.player import Player
from game.sight import Sight
from game.usable import Food, LockedDoor, Usable
from game.view import PlayerView


class SaltgateDocks(Mission):
    def __init__(self, app):
        folder = Path(__file__).resolve().parent
        super().__init__(
            app,
            folder / "SaltgateDocks.glb",
            folder.parents[1] / "intro" / "resources" / "BLKCHCRY.TTF",
            "Warehouses at the harbor were taken over by rebels.",
            ["Kill all rebels.", "Arrest their leader."],
        )
        self.sky = (0.026, 0.033, 0.048, 1)
        self.drowning_height = -2.6
        self.healing = {"bread": 3, "sausage": 4, "chicken": 6}
        self.meal_names = {"bread": "bread", "sausage": "blood sausage", "chicken": "chicken"}
        self.blocked_reach = 2.2
        self.fallen_seconds, self.since_fallen = 5.0, 0.0

        self.prepare_sky()
        self.lighting = LevelLighting(self.level)
        loader = LowDetailLoader(app.loader)
        self.player = Player(self.level)
        self.player.place(self.level.marker("Start_Player"))
        self.avatar = Avatar(AldrenVey(loader, self.level.root), self.player)
        self.view = PlayerView(app.camera, self.level, self.player, self.avatar)
        self.avatar.place()
        self.cage = DogCage(self.level)
        self.trap = CrateTrap(self.level)
        self.hero = Hero(self.avatar)
        self.street = Street(self.level, self.lighting)
        self.battle = self.cage.without_bars(lambda: self.street.without_doors(self.create_battle))
        self.trap.on_land = self.battle.take_detours
        self.create_enemies(loader)
        self.deeds = Deeds(self.experience, self.battle, self.trap, self.hero)
        self.archery = Archery(app.camera, self.level, self.battle.sight, self.hero)
        self.finale = Finale(self, RebelLeader(Fisherwoman(loader, self.level.root), self.level.marker("Fisherwoman"), self.level, self.lighting))
        self.crossbow = self.lay_crossbow()
        self.usables = [
            Usable("E     pull the lever", self.cage.lever.grip, self.cage.lever.pull),
            Usable("E     pull the lever", self.trap.lever.grip, self.trap.lever.pull),
            Usable("E     take the keys", self.level.marker("Keys").getPos(self.level.root), self.take_keys),
            Usable("E     take the crossbow", self.crossbow.getPos(self.level.root) + Vec3(0, 0, 0.15), self.take_crossbow),
            *(self.serve(marker) for marker in self.level.markers("Food")),
            *(LockedDoor(house, self.hero) for house in self.street.houses),
        ]
        self.hud.show_belt(self.hero.belt)

    def prepare_sky(self):
        self.app.setBackgroundColor(*self.sky)
        self.app.camLens.setNearFar(0.08, 220)
        self.app.camLens.setMinFov(56)
        self.fog = Fog("harbour-mist")
        self.fog.setColor(*self.sky[:3])
        self.fog.setExpDensity(0.014)
        self.level.root.setFog(self.fog)

    def create_battle(self):
        battle = Battle(self.level, self.lighting, Sight(self.level), self.hero)
        self.trap.while_fallen(lambda: battle.plan_detours(self.trap.landing, self.blocked_reach, self.trap.detours))
        return battle

    def create_enemies(self, loader):
        for post in ("CorridorRebel", "StreetRebel"):
            for marker in self.level.markers(post):
                self.battle.add_rebel(UnboundRebel(loader, self.level.root), marker)
        for marker in self.level.markers("HouseRebel"):
            self.battle.add_house_rebel(UnboundRebel(loader, self.level.root), marker, marker.getName().split("_")[1])
        for marker in self.level.markers("DeadRebel"):
            _, house, number = marker.getName().split("_")
            self.battle.add_dead_rebel(UnboundRebel(loader, self.level.root), marker, house, from_behind=number == "2")
        for marker in self.level.markers("HouseDog"):
            self.battle.add_house_dog(GuardDog(loader, self.level.root), marker, marker.getName().split("_")[1])
        for house in self.street.houses:
            house.on_open = self.battle.open_house
        for marker in self.level.markers("Dog"):
            self.battle.add_dog(GuardDog(loader, self.level.root), marker)

    def lay_crossbow(self):
        marker = self.level.marker("Crossbow")
        crossbow = self.hero.character.spare_crossbow()
        crossbow.reparentTo(self.level.root)
        crossbow.setPos(marker.getPos(self.level.root) + Vec3(0, 0, 0.07))
        crossbow.setH(marker.getH(self.level.root) + 80)
        crossbow.hide()
        self.street.houses[0].inside.append(crossbow)
        return crossbow

    def serve(self, marker):
        _, kind, *_ = marker.getName().split("_")
        place = marker.getPos(self.level.root) + Vec3(0, 0, 0.15)
        return Food(self.meal_names[kind], self.healing[kind], self.level.part(f"Decor_{marker.getName()}"), place, self.hero)

    @property
    def targets(self):
        return [*self.battle.targets, *self.finale.leader.targets]

    def resume(self):
        super().resume()
        if self.finale.holds_player:
            self.hud.hide()
            self.finale.show()

    def pause(self):
        super().pause()
        self.finale.hide()

    @property
    def over(self):
        return self.since_fallen > self.fallen_seconds

    def begin(self):
        super().begin()
        self.app.accept("v", self.change_view)

    def change_view(self):
        if self.running and self.hero.alive:
            self.view.switch()

    def advance_world(self, dt, intent):
        words = intent
        intent = self.finale.player_intent(intent)
        if not self.hero.alive:
            intent = self.mourn(dt, intent)
        elif self.hero.character.action:
            intent.crouched = False
        if not self.finale.holds_player:
            self.use(intent)
        self.hero.obey(dt, intent)
        if self.hero.character.crossbow_in_hand:
            self.archery.aim(self.targets)
        self.player.advance(dt, intent)
        if self.player.body.getZ() < self.drowning_height:
            self.player.return_to_footing()
            self.avatar.place()
        self.avatar.advance(dt, intent)
        self.archery.advance(self.targets)
        self.hero.carry_player(dt)
        self.hero.advance(dt)
        self.view.follow()
        self.lighting.light(self.avatar.character.actor, self.player.body.getPos())
        self.cage.advance(dt)
        self.trap.advance(dt, [*self.battle.targets, self.hero])
        self.street.advance(dt)
        if self.cage.open and not self.battle.dogs_loose:
            self.battle.release_dogs()
        self.deeds.advance()
        self.finale.advance(dt, words)
        if self.finale.holds_player:
            self.watch_talk()
        else:
            self.battle.advance(dt)
        self.hud.show_health(self.hero.health / self.hero.full_health)
        self.hud.show_tally(f"Rebels left: {sum(rebel.alive for rebel in self.battle.rebels)}")
        self.hud.show_experience(self.experience.total)
        self.hud.show_aim(self.hero.alive and self.hero.character.crossbow_in_hand)
        self.hud.refresh()

    def watch_talk(self):
        leader = self.finale.leader.place
        self.player.heading += self.hero.bearing(leader)
        self.player.tilt = 0.0
        self.view.watch_talk(leader)

    def use(self, intent):
        usable = min((usable for usable in self.usables if self.hero.alive and usable.in_reach(self.player, self.battle.sight)), key=lambda usable: usable.awkwardness(self.player), default=None)
        self.hud.show_prompt(usable.prompt if usable else "")
        wanted = {"use", "strike"} if self.hero.character.keys_in_hand else {"use"}
        if usable and wanted.intersection(intent.actions):
            usable.take()

    def take_keys(self):
        self.hero.receive_keys(self.level.part("Decor_Keys"), self.level.marker("KeyRing"))

    def take_crossbow(self):
        self.crossbow.hide()
        self.hero.receive_crossbow()

    def mourn(self, dt, intent):
        if not self.since_fallen:
            self.announce("Aldren has fallen")
            if not self.view.outside:
                self.view.switch()
        self.since_fallen += dt
        return Intent(turn=intent.turn, tilt=intent.tilt)

    def complete(self, message, lines):
        self.deeds.judge_weapons()
        super().complete(message, lines)

    def stop(self):
        self.app.ignore("v")
        self.finale.remove()
        self.battle.remove()
        self.avatar.remove()
        self.player.remove()
        super().stop()
