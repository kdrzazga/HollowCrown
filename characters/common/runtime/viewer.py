import random
import sys

import simplepbr
from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from panda3d.core import (
    AmbientLight,
    CardMaker,
    ClockObject,
    DirectionalLight,
    PointLight,
    TextNode,
    Vec3,
    loadPrcFileData,
)


class CharacterViewer(ShowBase):
    def __init__(self, character_class):
        loadPrcFileData("", "window-title Hollow Crown - character viewer")
        loadPrcFileData("", "win-size 1280 900")
        loadPrcFileData("", "sync-video true")
        super().__init__()
        self.start_renderer()

        self.heading = 25.0
        self.pitch = 4.0
        self.distance = 4.2
        self.focus_height = 0.95
        self.spinning = True
        self.wireframe = False
        self.drag_button = None
        self.last_pointer = (0.0, 0.0)
        self.tile_size = 1.0
        self.tile_count = 12
        self.longest_step = 0.1
        self.presets = {
            "1": (25.0, 4.0, 4.2, 0.95),
            "2": (12.0, 2.0, 1.6, 1.52),
            "3": (0.0, 1.0, 0.75, 1.735),
            "4": (180.0, 6.0, 4.2, 0.95),
            "5": (112.0, 6.0, 3.4, 0.80),
        }

        self.disableMouse()
        self.setBackgroundColor(0.055, 0.060, 0.075)
        self.camLens.setNearFar(0.05, 60)
        self.camLens.setFov(38)
        self.character = character_class(self.loader, self.render)
        self.ground = self.build_ground()
        self.build_lights()
        self.help_text = self.build_text(self.a2dTopLeft, -0.08, self.help_lines())
        self.status_text = self.build_text(self.a2dBottomLeft, 0.13, "")
        self.bind_controls()
        self.taskMgr.add(self.update_scene, "update-scene")

    def start_renderer(self):
        simplepbr.init(msaa_samples=4, max_lights=6, use_normal_maps=True, use_emission_maps=True, exposure=0.0)

    def help_lines(self):
        return (
            f"{self.character.title.upper()}\n"
            "I idle     W walk     R run\n"
            "1 full body   2 bust   3 face   4 back   5 left side\n"
            "Left drag rotate     Right drag raise / lower     Wheel zoom\n"
            "Space turntable     M wireframe     Esc quit"
        )

    def build_text(self, corner, height, text):
        return OnscreenText(text, parent=corner, pos=(0.05, height), scale=0.042, fg=(0.80, 0.86, 0.95, 1), align=TextNode.ALeft, mayChange=True)

    def build_ground(self):
        ground = self.render.attachNewNode("ground")
        card = CardMaker("tile")
        card.setFrame(0, self.tile_size, 0, self.tile_size)
        card.setHasNormals(True)
        half = self.tile_count // 2
        for column in range(-half, half):
            for row in range(-half, half):
                tile = ground.attachNewNode(card.generate())
                tile.setPos(column * self.tile_size, row * self.tile_size, 0)
                tile.setP(-90)
                shade = 0.10 if (column + row) % 2 else 0.17
                tile.setColor(shade, shade * 1.04, shade * 1.16, 1)
        return ground

    def build_lights(self):
        ambient = AmbientLight("ambient")
        ambient.setColor((0.30, 0.33, 0.40, 1))
        self.render.setLight(self.render.attachNewNode(ambient))
        for name, colour, position in (
            ("key", (3.4, 3.1, 2.7, 1), Vec3(2.2, -3.2, 3.4)),
            ("fill", (0.9, 1.1, 1.5, 1), Vec3(-3.0, -2.0, 1.8)),
            ("rim", (2.2, 2.7, 3.6, 1), Vec3(-1.4, 3.2, 3.0)),
        ):
            light = DirectionalLight(name)
            light.setColor(colour)
            node = self.render.attachNewNode(light)
            node.setPos(position)
            node.lookAt(0, 0, 1.1)
            self.render.setLight(node)
        torch = PointLight("torch")
        torch.setColor((1.1, 0.55, 0.22, 1))
        torch.setAttenuation((1, 0, 0.6))
        node = self.render.attachNewNode(torch)
        node.setPos(1.6, -1.0, 0.7)
        self.render.setLight(node)

    def bind_controls(self):
        self.accept("escape", sys.exit)
        self.accept("space", self.toggle_spin)
        self.accept("m", self.toggle_wire)
        self.accept("wheel_up", self.zoom, [0.9])
        self.accept("wheel_down", self.zoom, [1.1])
        self.bind_gaits()
        for button in ("mouse1", "mouse3"):
            self.accept(button, self.start_drag, [button])
            self.accept(f"{button}-up", self.stop_drag)
        for key in self.presets:
            self.accept(key, self.apply_preset, [key])

    def bind_gaits(self):
        for key, gait in (("i", "idle"), ("w", "walk"), ("r", "run")):
            self.accept(key, self.character.set_gait, [gait])

    def toggle_spin(self):
        self.spinning = not self.spinning

    def toggle_wire(self):
        self.wireframe = not self.wireframe
        if self.wireframe:
            self.character.actor.setRenderModeWireframe()
        else:
            self.character.actor.clearRenderMode()

    def zoom(self, factor):
        self.distance = min(8.0, max(0.45, self.distance * factor))

    def apply_preset(self, key):
        self.heading, self.pitch, self.distance, self.focus_height = self.presets[key]
        self.spinning = False

    def start_drag(self, button):
        if self.mouseWatcherNode.hasMouse():
            self.drag_button = button
            self.spinning = False
            pointer = self.mouseWatcherNode.getMouse()
            self.last_pointer = (pointer.x, pointer.y)

    def stop_drag(self):
        self.drag_button = None

    def apply_drag(self):
        if not self.drag_button or not self.mouseWatcherNode.hasMouse():
            return
        pointer = self.mouseWatcherNode.getMouse()
        delta_x = pointer.x - self.last_pointer[0]
        delta_y = pointer.y - self.last_pointer[1]
        self.last_pointer = (pointer.x, pointer.y)
        if self.drag_button == "mouse1":
            self.heading -= delta_x * 160
            self.pitch = min(80.0, max(-10.0, self.pitch - delta_y * 80))
        else:
            self.focus_height = min(1.9, max(0.0, self.focus_height - delta_y * self.distance * 0.35))

    def status_line(self):
        return f"{self.character.current_clip}     {self.character.ground_speed:.1f} m/s     general speed {self.character.general_speed:.2f}"

    def move_ground(self):
        pattern = self.tile_size * 2
        position = self.ground.getPos() - self.character.step
        self.ground.setPos(position.x % pattern, position.y % pattern, 0)

    def place_camera(self, dt):
        self.apply_drag()
        if self.spinning:
            self.heading += 22 * dt
        turn = self.render.attachNewNode("turn")
        turn.setHpr(self.heading, -self.pitch, 0)
        offset = self.render.getRelativeVector(turn, Vec3(0, -self.distance, 0))
        turn.removeNode()
        focus = Vec3(0, 0, self.focus_height)
        self.camera.setPos(focus + offset)
        self.camera.lookAt(focus.x, focus.y, focus.z)

    def update_scene(self, task):
        dt = min(ClockObject.getGlobalClock().getDt(), self.longest_step)
        self.character.advance(dt)
        self.move_ground()
        self.place_camera(dt)
        self.status_text.setText(self.status_line())
        return task.cont


class VillagerViewer(CharacterViewer):
    def __init__(self, character_class, gesture_keys):
        self.gesture_keys = gesture_keys
        super().__init__(character_class)

    def help_lines(self):
        gestures = "     ".join(f"{key.upper()} {gesture.replace('_', ' ')}" for key, gesture in self.gesture_keys.items())
        return super().help_lines().replace("R run", f"R hurry\n{gestures}")

    def bind_controls(self):
        super().bind_controls()
        for key, gesture in self.gesture_keys.items():
            self.accept(key, self.character.perform, [gesture])


class FighterViewer(CharacterViewer):
    def __init__(self, character_class, move_keys, weapon_help, fight_help):
        self.move_keys = move_keys
        self.dodge_keys = {"arrow_left": "dodge_left", "arrow_right": "dodge_right", "arrow_down": "dodge_back"}
        self.weapon_help = weapon_help
        self.fight_help = fight_help
        super().__init__(character_class)

    def toggle_weapon(self):
        raise NotImplementedError

    def falls_both_ways(self):
        return len({fall["direction"] for fall in self.character.falls.values()}) > 1

    def fall_help(self):
        if self.falls_both_ways():
            return "\n6 / 7 knock down from the front / from behind     8 / 9 kill from the front / from behind     0 bring back to life"
        return "\n6 knock down     8 kill     0 bring back to life"

    def bind_falls(self):
        self.accept("6", self.character.knock_down)
        self.accept("8", self.character.die)
        self.accept("0", self.character.revive)
        if self.falls_both_ways():
            self.accept("7", self.character.knock_down, [True])
            self.accept("9", self.character.die, [True])

    def can_dodge(self):
        return set(self.dodge_keys.values()) <= set(self.character.fight_moves)

    def help_lines(self):
        dodges = "\nLeft / right / down arrow  dodge (own left, own right, back)" if self.can_dodge() else ""
        return super().help_lines().replace("R run", f"R run     {self.weapon_help}\n{self.fight_help}{dodges}{self.fall_help()}")

    def bind_controls(self):
        super().bind_controls()
        self.accept("d", self.toggle_weapon)
        self.bind_falls()
        for key, move in (self.move_keys | (self.dodge_keys if self.can_dodge() else {})).items():
            self.accept(key, self.character.perform, [move])

    def status_line(self):
        windows = "DEAD" if self.character.dead else " + ".join(self.character.open_windows).upper()
        return f"{super().status_line()}     {windows}"


class SwordsmanViewer(FighterViewer):
    def __init__(self, character_class):
        moves = {"t": "thrust", "c": "cut", "l": "lunge", "f": "feint", "b": "block", "p": "riposte"}
        super().__init__(character_class, moves, "D draw / sheathe sword", "T thrust   C cut   L lunge   F feint   B block   P parry and riposte")

    def toggle_weapon(self):
        self.character.toggle_sword()


class KnifeFighterViewer(FighterViewer):
    def __init__(self, character_class):
        moves = {"c": "slash", "t": "stab", "f": "flurry", "k": "throw", "p": "disarm", "g": "refuse"}
        super().__init__(character_class, moves, "D draw / sheathe dagger", "C slash   T stab   F flurry   K throw knife   P parry and disarm   G refuse to fight")

    def toggle_weapon(self):
        self.character.toggle_sword()


class ClubmanViewer(FighterViewer):
    def __init__(self, character_class):
        moves = {"c": "swing", "s": "smash", "j": "jab", "b": "block"}
        super().__init__(character_class, moves, "D fighting stance on / off", "C swing   S smash   J jab   B block")

    def toggle_weapon(self):
        self.character.toggle_stance()


class CrossbowHunterViewer(SwordsmanViewer):
    def help_lines(self):
        return f"{super().help_lines()}\nQ take / stow crossbow   S shoot   E reload   O call out"

    def bind_controls(self):
        super().bind_controls()
        self.accept("q", self.character.toggle_crossbow)
        for key, move in (("s", "shoot"), ("e", "reload"), ("o", "call_out")):
            self.accept(key, self.character.perform, [move])

    def status_line(self):
        return f"{super().status_line()}     crossbow {'loaded' if self.character.loaded else 'empty'}"


class HeavyFighterViewer(FighterViewer):
    def __init__(self, character_class):
        moves = {"s": "slam", "c": "sweep", "k": "break_through", "b": "block", "o": "overload"}
        super().__init__(character_class, moves, "D fighting stance on / off", "S slam   C sweep   K break through   B block   O overload the arm (I, W or R to recover)")

    def toggle_weapon(self):
        self.character.toggle_stance()


class WardrobeControls:
    def wardrobe_keys(self):
        return dict(zip("vhnj", self.character.wardrobe.worn))

    def help_lines(self):
        looks = "     ".join(f"{key.upper()} next {kind}" for key, kind in self.wardrobe_keys().items())
        return f"{super().help_lines()}\n{looks}     X random look"

    def bind_controls(self):
        super().bind_controls()
        for key, kind in self.wardrobe_keys().items():
            self.accept(key, self.character.wardrobe.wear_next, [kind])
        self.accept("x", self.character.wardrobe.wear_random, [random])

    def status_line(self):
        return f"{self.character.wardrobe.describe()}\n{super().status_line()}"


class WardrobeVillagerViewer(WardrobeControls, VillagerViewer):
    pass


class WardrobeSwordsmanViewer(WardrobeControls, SwordsmanViewer):
    pass


class WardrobeClubmanViewer(WardrobeControls, ClubmanViewer):
    pass


class ShieldFighterViewer(WardrobeSwordsmanViewer):
    def help_lines(self):
        return f"{super().help_lines()}\nS shield bash"

    def bind_controls(self):
        super().bind_controls()
        self.accept("s", self.character.perform, ["shield_bash"])


class GraftFighterViewer(WardrobeSwordsmanViewer):
    def help_lines(self):
        return f"{super().help_lines()}\nG use the graft he carries"

    def bind_controls(self):
        super().bind_controls()
        self.accept("g", self.character.use_graft)
