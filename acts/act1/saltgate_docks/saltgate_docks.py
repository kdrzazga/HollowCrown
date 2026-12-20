from pathlib import Path

from panda3d.core import Fog

from acts.act1.saltgate_docks.dog_cage import DogCage
from game.avatar import Avatar
from game.battle import Battle
from game.cast import AldrenVey, GuardDog, LowDetailLoader, UnboundRebel
from game.controls import Intent
from game.hero import Hero
from game.lighting import LevelLighting
from game.mission import Mission
from game.player import Player
from game.sight import Sight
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
        self.hero = Hero(self.avatar)
        self.battle = self.cage.without_bars(self.create_battle)
        self.create_enemies(loader)

    def prepare_sky(self):
        self.app.setBackgroundColor(*self.sky)
        self.app.camLens.setNearFar(0.08, 220)
        self.app.camLens.setMinFov(56)
        self.fog = Fog("harbour-mist")
        self.fog.setColor(*self.sky[:3])
        self.fog.setExpDensity(0.014)
        self.level.root.setFog(self.fog)

    def create_battle(self):
        return Battle(self.level, self.lighting, Sight(self.level), self.hero)

    def create_enemies(self, loader):
        for post in ("CorridorRebel", "StreetRebel"):
            for marker in self.level.markers(post):
                self.battle.add_rebel(UnboundRebel(loader, self.level.root), marker)
        for marker in self.level.markers("Dog"):
            self.battle.add_dog(GuardDog(loader, self.level.root), marker)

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
        if not self.hero.alive:
            intent = self.mourn(dt, intent)
        elif self.hero.character.action:
            intent.crouched = False
        self.use(intent)
        self.hero.obey(dt, intent)
        self.player.advance(dt, intent)
        if self.player.body.getZ() < self.drowning_height:
            self.player.return_to_footing()
            self.avatar.place()
        self.avatar.advance(dt, intent)
        self.hero.carry_player(dt)
        self.hero.advance(dt)
        self.view.follow()
        self.lighting.light(self.avatar.character.actor, self.player.body.getPos())
        self.cage.advance(dt)
        if self.cage.open and not self.battle.dogs_loose:
            self.battle.release_dogs()
        self.battle.advance(dt)
        self.hud.show_health(self.hero.health / self.hero.full_health)

    def use(self, intent):
        in_reach = self.hero.alive and self.cage.in_reach(self.player)
        self.hud.show_prompt("E     pull the lever" if in_reach else "")
        if in_reach and "use" in intent.actions:
            self.cage.pull()

    def mourn(self, dt, intent):
        if not self.since_fallen:
            self.announce("Aldren has fallen")
            if not self.view.outside:
                self.view.switch()
        self.since_fallen += dt
        return Intent(turn=intent.turn, tilt=intent.tilt)

    def stop(self):
        self.app.ignore("v")
        self.battle.remove()
        self.avatar.remove()
        self.player.remove()
        super().stop()
