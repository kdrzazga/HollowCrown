import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "characters"))

import simplepbr
from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import AmbientLight, CardMaker, DirectionalLight, Point2, Point3, TextNode, Vec3

from common.runtime.character import Fighter, Villager
from common.runtime.low_detail import LowDetailLoader
from common.runtime.viewer import CharacterViewer
from duel import ArmedCombatant, Duel, ImmortalDog, ImmortalRebel, UnarmedCombatant
from GuardDog.guard_dog import GuardDog
from roster import create_roster
from walking_choir import WalkingChoir


class LineBattle:
    def __init__(self, loader, parent):
        self.title = "Line battle"
        loader = LowDetailLoader(loader)
        self.spacing = 2.4
        self.choir_width = 5.0
        self.start_distance = 4.5
        self.line_gap = 1.75
        self.looks = random.Random(7)
        roster = create_roster()
        self.duels = [self.create_duel(loader, parent, entry, x) for entry, x in zip(roster, self.places(roster))]

    def places(self, roster):
        widths = [self.choir_width if character_class is WalkingChoir else self.spacing for character_class, *_ in roster]
        left = -sum(widths) / 2
        return [left + sum(widths[:index]) + width / 2 for index, width in enumerate(widths)]

    def create_duel(self, loader, parent, entry, x):
        character_class, steps, opponent_class = entry
        character = character_class(loader, parent)
        combatant = ArmedCombatant if isinstance(character, Fighter) and not isinstance(character, Villager) else UnarmedCombatant
        fighter = combatant(character, Vec3(x, self.line_gap, 0), 0)
        opponent = opponent_class(loader, parent)
        opponent.wardrobe.wear_random(self.looks)
        immortal = ImmortalDog if opponent_class is GuardDog else ImmortalRebel
        rebel = immortal(opponent, Vec3(x, 0, 0), 180)
        for fighting in (fighter, rebel):
            fighting.actor.setPos(fighting.home - fighting.forward * self.start_distance)
        return Duel(fighter, steps, rebel)

    def advance(self, dt):
        for duel in self.duels:
            duel.advance(dt)


class DuelLabel:
    def __init__(self, duel, scene):
        self.duel = duel
        self.scene = scene
        self.name_height, self.health_height = 2.12, 2.05
        self.bar_width, self.bar_height = 4.2, 0.34
        self.number_time = 0.9
        self.name_holder, self.number_holder = (scene.aspect2d.attachNewNode(name) for name in ("name", "number"))
        self.name = self.build_text(self.name_holder, (0.86, 0.90, 1.0, 1))
        self.number = self.build_text(self.number_holder, (1.0, 0.42, 0.30, 1))
        self.bar = DirectFrame(parent=scene.aspect2d, frameColor=(0.05, 0.05, 0.06, 0.8), frameSize=(-self.bar_width / 2, self.bar_width / 2, 0, self.bar_height))
        self.fill = DirectFrame(parent=self.bar, frameColor=(0.78, 0.14, 0.10, 1), frameSize=(0, self.bar_width, 0.05, self.bar_height - 0.05), pos=(-self.bar_width / 2, 0, 0))

    def build_text(self, holder, colour):
        return OnscreenText("", parent=holder, pos=(0, 0), scale=1, fg=colour, shadow=(0, 0, 0, 0.8), align=TextNode.ACenter, mayChange=True)

    def write(self, text, content):
        if text.getText() != content:
            text.setText(content)

    def place(self, node, combatant, height):
        top = combatant.actor.getPos(self.scene.render) + Vec3(0, 0, height * combatant.character.stature * combatant.label_share)
        seen = self.scene.cam.getRelativePoint(self.scene.render, Point3(top))
        spot = Point2()
        if not self.scene.camLens.project(seen, spot):
            node.hide()
            return
        node.show()
        node.setPos(spot.x * self.scene.getAspectRatio(), 0, spot.y)
        node.setScale(min(0.042, max(0.018, 0.16 / seen.y)))

    def refresh(self):
        fighter, rebel = self.duel.fighter, self.duel.rebel
        self.write(self.name, f"{fighter.character.title}\n{self.duel.current_move.replace('_', ' ')}")
        self.place(self.name_holder, fighter, self.name_height + 0.10)
        self.place(self.bar, rebel, self.health_height)
        self.fill.setSx(rebel.health / rebel.full_health)
        fresh = rebel.since_hit < self.number_time
        self.write(self.number, f"-{rebel.last_damage}" if fresh else "")
        self.place(self.number_holder, rebel, self.health_height + 0.16 + 0.25 * min(1.0, rebel.since_hit / self.number_time))


class LineBattleDemo(CharacterViewer):
    def __init__(self):
        self.focus = None
        self.focused = None
        self.touring = False
        self.tour_time, self.tour_length = 0.0, 8.0
        self.paused = False
        self.farthest = 75.0
        self.pan_directions = {"arrow_left": (-1, 0), "arrow_right": (1, 0), "arrow_up": (0, 1), "arrow_down": (0, -1)}
        self.held_arrows = set()
        self.pan_pace, self.slowest_pan = 0.35, 2.5
        self.pan_limits = (36.0, 14.0)
        super().__init__(LineBattle)
        self.camLens.setFov(50)
        self.camLens.setNearFar(0.1, 170)
        self.longest_step = 0.25
        self.duels = self.character.duels
        self.focus = self.render.attachNewNode("focus")
        self.camera.reparentTo(self.focus)
        self.labels = [DuelLabel(duel, self) for duel in self.duels]
        self.show_everyone()
        print("Battle ready", flush=True)

    def start_renderer(self):
        simplepbr.init(
            msaa_samples=2, max_lights=2, use_normal_maps=True, use_emission_maps=True, exposure=0.0, enable_shadows=False, use_hardware_skinning=True,
        )

    def build_lights(self):
        ambient = AmbientLight("ambient")
        ambient.setColor((0.42, 0.46, 0.56, 1))
        self.render.setLight(self.render.attachNewNode(ambient))
        for name, colour, position in (("key", (3.4, 3.1, 2.7, 1), Vec3(2.6, -2.4, 3.4)), ("rim", (1.5, 1.8, 2.5, 1), Vec3(-2.0, 3.0, 2.4))):
            light = DirectionalLight(name)
            light.setColor(colour)
            node = self.render.attachNewNode(light)
            node.setPos(position)
            node.lookAt(0, 0, 0)
            self.render.setLight(node)

    def help_lines(self):
        return (
            "HOLLOW CROWN - LINE BATTLE\n"
            "1 ... 9, 0 watch one of the first ten duels     Page Up / Page Down  previous / next duel     A  everyone\n"
            "Arrow keys  move the camera over the field (hold)\n"
            "T tour of all duels     Space turntable     P pause     M wireframe     Esc quit\n"
            "Left drag rotate     Right drag raise / lower     Wheel zoom"
        )

    def build_ground(self):
        ground = self.render.attachNewNode("ground")
        card = CardMaker("tile")
        card.setFrame(0, 1, 0, 1)
        card.setHasNormals(True)
        for column in range(-40, 40):
            for row in range(-14, 16):
                tile = ground.attachNewNode(card.generate())
                tile.setPosHpr(column, row, 0, 0, -90, 0)
                shade = 0.10 if (column + row) % 2 else 0.14
                tile.setColor(shade * 1.10, shade, shade * 0.88, 1)
        ground.flattenStrong()
        return ground

    def bind_controls(self):
        self.accept("escape", sys.exit)
        self.accept("space", self.toggle_spin)
        self.accept("m", self.toggle_wire)
        self.accept("p", self.toggle_pause)
        self.accept("t", self.toggle_tour)
        self.accept("a", self.show_everyone)
        self.accept("wheel_up", self.zoom, [0.9])
        self.accept("wheel_down", self.zoom, [1.1])
        self.accept("page_up", self.show_neighbour, [-1])
        self.accept("page_down", self.show_neighbour, [1])
        for arrow in self.pan_directions:
            self.accept(arrow, self.held_arrows.add, [arrow])
            self.accept(f"{arrow}-up", self.held_arrows.discard, [arrow])
        for index, key in enumerate("1234567890"):
            self.accept(key, self.show_duel, [index])
        for button in ("mouse1", "mouse3"):
            self.accept(button, self.start_drag, [button])
            self.accept(f"{button}-up", self.stop_drag)

    def toggle_wire(self):
        self.wireframe = not self.wireframe
        for duel in self.duels:
            for combatant in (duel.fighter, duel.rebel):
                if self.wireframe:
                    combatant.actor.setRenderModeWireframe()
                else:
                    combatant.actor.clearRenderMode()

    def toggle_pause(self):
        self.paused = not self.paused
        for duel in self.duels:
            for combatant in (duel.fighter, duel.rebel):
                self.freeze(combatant)

    def freeze(self, combatant):
        character = combatant.character
        if self.paused:
            for clip in character.clips:
                character.control(clip).setPlayRate(0.0)
        else:
            character.set_general_speed(character.general_speed)
            combatant.pace = 1

    def toggle_tour(self):
        self.touring = not self.touring
        self.tour_time = 0.0
        if self.touring and self.focused is None:
            self.watch(0)

    def zoom(self, factor):
        self.distance = min(self.farthest, max(0.8, self.distance * factor))

    def show_everyone(self):
        self.touring = self.spinning = False
        self.focused = None
        self.focus.setPos(0, 0.9, 0)
        self.heading, self.pitch, self.distance, self.focus_height = 65.0, 15.0, 58.0, 0.8

    def show_duel(self, index):
        self.touring = False
        self.watch(index)

    def show_neighbour(self, offset):
        current = self.nearest_duel() if self.focused is None else self.focused
        self.show_duel((current + offset) % len(self.duels))

    def nearest_duel(self):
        return min(range(len(self.duels)), key=lambda index: abs(self.duels[index].fighter.home.x - self.focus.getX()))

    def watch(self, index):
        self.spinning = False
        self.focused = index
        self.heading, self.pitch, self.distance, self.focus_height = 62.0, 9.0, 4.2, 1.0

    def pan_camera(self, dt):
        if not self.held_arrows:
            return
        aside, ahead = (sum(steps) for steps in zip(*(self.pan_directions[arrow] for arrow in self.held_arrows)))
        self.touring = False
        self.focused = None
        view = math.radians(self.heading)
        reach = max(self.slowest_pan, self.pan_pace * self.distance) * dt
        widest, deepest = self.pan_limits
        x = self.focus.getX() + reach * (aside * math.cos(view) - ahead * math.sin(view))
        y = self.focus.getY() + reach * (aside * math.sin(view) + ahead * math.cos(view))
        self.focus.setPos(min(widest, max(-widest, x)), min(deepest, max(-deepest, y)), 0)

    def follow_focus(self, dt):
        if self.touring:
            self.tour_time += dt
            if self.tour_time > self.tour_length:
                self.tour_time = 0.0
                self.watch((self.focused + 1) % len(self.duels))
        if self.focused is not None:
            duel = self.duels[self.focused]
            self.focus.setPos((duel.fighter.actor.getPos() + duel.rebel.actor.getPos()) / 2)

    def status_line(self):
        rounds = min(duel.rounds for duel in self.duels)
        dogs = sum(isinstance(duel.rebel, ImmortalDog) for duel in self.duels)
        return f"{len(self.duels)} characters against {len(self.duels) - dogs} immortal rebels and {dogs} immortal guard dogs     full rounds {rounds}     {self.clock.getAverageFrameRate():.0f} fps{'     paused' if self.paused else ''}"

    def update_scene(self, task):
        dt = min(self.clock.getDt(), self.longest_step)
        if not self.paused:
            self.character.advance(dt)
        self.pan_camera(dt)
        self.follow_focus(dt)
        self.place_camera(dt)
        for label in self.labels:
            label.refresh()
        self.status_text.setText(self.status_line())
        return task.cont


if __name__ == "__main__":
    LineBattleDemo().run()
