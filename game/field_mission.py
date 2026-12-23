from pathlib import Path

from panda3d.core import Fog, Vec3

from game.archery import Archery
from game.avatar import Avatar
from game.battle import Battle
from game.bombs import Bombs
from game.cast import AldrenVey, LowDetailLoader
from game.controls import Intent
from game.deeds import Deeds
from game.graft_powers import GraftPowers
from game.hero import Hero
from game.houses import Street
from game.lighting import LevelLighting
from game.mission import Mission
from game.player import Player
from game.plot import Plot
from game.purse import Purse
from game.road_companion import RoadCompanion
from game.sight import Sight
from game.usable import Food, LockedDoor
from game.view import PlayerView


class FieldMission(Mission):
    def __init__(self, app, level_path, message, objectives):
        font = Path(__file__).resolve().parents[1] / "acts" / "intro" / "resources" / "BLKCHCRY.TTF"
        super().__init__(app, level_path, font, message, objectives)
        self.sky = (0.026, 0.033, 0.048, 1)
        self.drowning_height = -2.6
        self.healing = {"bread": 3, "sausage": 4, "chicken": 6}
        self.meal_names = {"bread": "bread", "sausage": "blood sausage", "chicken": "chicken"}
        self.fallen_seconds, self.since_fallen = 5.0, 0.0

        self.brings_koobah = True
        self.prepare_sky()
        self.lighting = LevelLighting(self.level)
        self.loader = LowDetailLoader(app.loader)
        self.player = Player(self.level)
        self.player.place(self.level.marker("Start_Player"))
        self.avatar = Avatar(AldrenVey(self.loader, self.level.root), self.player)
        self.view = PlayerView(app.camera, self.level, self.player, self.avatar)
        self.avatar.place()
        self.hero = Hero(self.avatar)
        self.hero.invincible = app.invincible
        self.purse = Purse(app.story)
        self.street = Street(self.level, self.lighting)
        self.prepare_place()
        self.battle = self.with_open_ways(self.create_battle)
        self.create_enemies()
        self.road_companion = RoadCompanion(self)
        if self.brings_koobah:
            self.road_companion.join()
        self.bombs = Bombs(self)
        self.archery = Archery(app.camera, self.level, self.battle.sight, self.hero)
        self.blade_share = self.crossbow_share = self.noticing_share = 1.0
        self.apply_training()
        self.deeds = self.create_deeds()
        self.plot = self.create_plot()
        self.usables = [
            *self.create_usables(),
            *self.road_companion.usables,
            *(self.serve(marker) for marker in self.level.markers("Food")),
            *(LockedDoor(door, self.hero) for door in self.street.doors),
        ]
        self.hud.show_belt(self.hero.belt)
        self.grafts = GraftPowers(self)

    def apply_training(self):
        sheet, hero = self.app.sheet, self.hero
        sheet.remember_gear(self.app.story)
        hero.health += sheet.full_health - hero.full_health
        hero.full_health = sheet.full_health
        hero.armour_share = sheet.armour_share
        if sheet.axe.worn and not hero.belt.carries("axe"):
            hero.receive_axe()
        for piece in ("cuirass", "helmet"):
            if getattr(sheet, piece).worn:
                hero.character.wear(piece)
        for blow in hero.blows.values():
            blow.damage *= sheet.blade_share / self.blade_share
        for enemy in self.battle.enemies:
            enemy.visible_distance *= sheet.noticing_share / self.noticing_share
        self.archery.blow.damage *= sheet.crossbow_share / self.crossbow_share
        self.blade_share, self.crossbow_share, self.noticing_share = sheet.blade_share, sheet.crossbow_share, sheet.noticing_share

    def apply_sheet(self):
        self.apply_training()
        self.grafts.apply_passive_powers()

    def prepare_sky(self):
        self.app.setBackgroundColor(*self.sky)
        self.app.camLens.setNearFar(0.08, 220)
        self.app.camLens.setMinFov(56)
        self.fog = Fog("mist")
        self.fog.setColor(*self.sky[:3])
        self.fog.setExpDensity(0.014)
        self.level.root.setFog(self.fog)

    def prepare_place(self):
        return

    def with_open_ways(self, work):
        return self.street.without_doors(work)

    def create_battle(self):
        return Battle(self.level, self.lighting, Sight(self.level), self.hero)

    def create_enemies(self):
        return

    def create_deeds(self):
        return Deeds(self.experience, self.battle, self.hero)

    def create_plot(self):
        return Plot()

    def create_usables(self):
        return []

    def serve(self, marker):
        _, kind, *_ = marker.getName().split("_")
        place = marker.getPos(self.level.root) + Vec3(0, 0, 0.15)
        return Food(self.meal_names[kind], self.healing[kind], self.level.part(f"Decor_{marker.getName()}"), place, self.hero)

    @property
    def targets(self):
        return [*self.battle.targets, *self.plot.targets]

    @property
    def tally(self):
        return f"Rebels left: {sum(rebel.alive for rebel in self.battle.rebels)}" if self.battle.rebels else ""

    def resume(self):
        super().resume()
        if self.plot.holds_player:
            self.hud.hide()
        self.plot.show()

    def pause(self):
        super().pause()
        self.plot.hide()

    @property
    def over(self):
        return self.since_fallen > self.fallen_seconds

    def begin(self):
        super().begin()
        self.app.accept("v", self.change_view)
        self.app.accept("z", self.grafts.switch_soulsight)
        self.app.accept("r", self.grafts.take_mind)

    def change_view(self):
        if self.running and self.hero.alive:
            self.view.switch()

    def advance_world(self, dt, intent):
        words = intent
        intent = self.plot.player_intent(intent)
        if not self.hero.alive:
            intent = self.mourn(dt, intent)
        elif self.hero.character.action:
            intent.crouched = False
        if not self.plot.holds_player:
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
        self.bombs.advance(dt)
        self.road_companion.advance()
        self.hero.carry_player(dt)
        self.hero.advance(dt)
        self.view.follow()
        self.lighting.light(self.avatar.character.actor, self.player.body.getPos())
        self.street.advance(dt)
        self.advance_place(dt)
        self.deeds.advance()
        self.grafts.advance(dt)
        self.plot.advance(dt, words)
        if self.plot.holds_player:
            self.watch_talk()
        else:
            self.battle.advance(dt)
        self.show_state()

    def advance_place(self, dt):
        return

    def show_state(self):
        self.hud.show_health(self.hero.health / self.hero.full_health)
        self.hud.show_tally(self.tally)
        self.hud.show_experience(self.experience.total)
        self.hud.show_silver(self.purse.silver)
        self.hud.show_aim(self.hero.alive and self.hero.character.crossbow_in_hand)
        self.hud.refresh()

    def watch_talk(self):
        shot = self.plot.camera_shot
        if shot:
            self.view.watch_shot(*shot)
            return
        speaker = self.plot.speaker_place
        self.player.heading += self.hero.bearing(speaker)
        self.player.tilt = 0.0
        self.view.watch_talk(speaker, self.plot.camera_turn, [person.place for person in self.plot.company])

    def use(self, intent):
        usable = min((usable for usable in self.usables if self.hero.alive and usable.in_reach(self.player, self.battle.sight)), key=lambda usable: usable.awkwardness(self.player), default=None)
        self.hud.show_prompt(usable.prompt if usable else self.grafts.thought())
        wanted = {"use", "strike"} if self.hero.character.keys_in_hand or (usable and usable.clickable) else {"use"}
        if usable and wanted.intersection(intent.actions):
            if usable.clickable:
                intent.actions = tuple(action for action in intent.actions if action not in wanted)
            usable.take()

    def take_keys(self):
        self.hero.receive_keys(self.level.part("Decor_Keys"), self.level.marker("KeyRing"))

    def mourn(self, dt, intent):
        if not self.since_fallen:
            self.announce("Aldren has fallen")
            if not self.view.outside:
                self.view.switch()
        self.since_fallen += dt
        return Intent(turn=intent.turn, tilt=intent.tilt)

    def complete(self, message, lines):
        self.deeds.judge_weapons()
        self.purse.bank()
        self.bombs.bank()
        self.road_companion.remember()
        super().complete(message, lines)

    def stop(self):
        self.app.ignore("v")
        self.app.ignore("z")
        self.app.ignore("r")
        self.grafts.remove()
        self.bombs.remove()
        self.plot.remove()
        self.battle.remove()
        self.avatar.remove()
        self.player.remove()
        super().stop()
