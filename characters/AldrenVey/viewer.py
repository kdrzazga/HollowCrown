import sys
from pathlib import Path

import simplepbr
from direct.actor.Actor import Actor
from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from panda3d.core import (
    AmbientLight,
    ClockObject,
    CardMaker,
    DirectionalLight,
    Filename,
    PointLight,
    TextNode,
    Vec3,
    WindowProperties,
    loadPrcFileData,
)


class CharacterViewer(ShowBase):
    def __init__(self):
        loadPrcFileData("", "window-title Hollow Crown - Ser Aldren Vey")
        loadPrcFileData("", "win-size 1280 900")
        loadPrcFileData("", "sync-video true")
        super().__init__()
        simplepbr.init(msaa_samples=4, max_lights=6, use_normal_maps=True, use_emission_maps=True, exposure=0.0)

        self.model_path = Path(__file__).resolve().parent / "AldrenVey.glb"
        self.heading = 25.0
        self.pitch = 4.0
        self.distance = 4.2
        self.focus_height = 0.95
        self.spinning = True
        self.playing = True
        self.wireframe = False
        self.drag_button = None
        self.last_pointer = (0.0, 0.0)
        self.presets = {
            "1": ("Full body", 25.0, 4.0, 4.2, 0.95),
            "2": ("Bust", 12.0, 2.0, 1.6, 1.52),
            "3": ("Face", 0.0, 1.0, 0.75, 1.735),
            "4": ("Back", 180.0, 6.0, 4.2, 0.95),
            "5": ("Sword side", 112.0, 6.0, 3.4, 0.80),
        }

        self.disableMouse()
        self.setBackgroundColor(0.055, 0.060, 0.075)
        self.camLens.setNearFar(0.05, 60)
        self.camLens.setFov(38)
        self.character = self.load_character()
        self.build_floor()
        self.build_lights()
        self.build_help()
        self.bind_controls()
        self.taskMgr.add(self.update_camera, "update-camera")

    def load_character(self):
        if not self.model_path.exists():
            sys.exit(f"Missing {self.model_path.name}; run build_aldren.py in Blender first")
        character = Actor(Filename.fromOsSpecific(str(self.model_path)))
        character.reparentTo(self.render)
        self.animations = list(character.getAnimNames())
        self.play_animation(character)
        return character

    def play_animation(self, character):
        if self.animations:
            character.loop(self.animations[0])

    def build_floor(self):
        card = CardMaker("floor")
        card.setFrame(-2.5, 2.5, -2.5, 2.5)
        floor = self.render.attachNewNode(card.generate())
        floor.setP(-90)
        floor.setColor(0.10, 0.105, 0.12, 1)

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

    def build_help(self):
        text = (
            "SER ALDREN VEY\n"
            "Left drag  rotate     Right drag  raise / lower     Wheel  zoom\n"
            "1 Full body   2 Bust   3 Face   4 Back   5 Sword side\n"
            "Space  turntable     A  animation     W  wireframe     Esc  quit"
        )
        self.help_text = OnscreenText(text, parent=self.a2dTopLeft, pos=(0.05, -0.08), scale=0.042, fg=(0.80, 0.86, 0.95, 1), align=TextNode.ALeft)

    def bind_controls(self):
        self.accept("escape", sys.exit)
        self.accept("space", self.toggle_spin)
        self.accept("a", self.toggle_animation)
        self.accept("w", self.toggle_wire)
        self.accept("wheel_up", self.zoom, [0.9])
        self.accept("wheel_down", self.zoom, [1.1])
        for button in ("mouse1", "mouse3"):
            self.accept(button, self.start_drag, [button])
            self.accept(f"{button}-up", self.stop_drag)
        for key in self.presets:
            self.accept(key, self.apply_preset, [key])

    def toggle_spin(self):
        self.spinning = not self.spinning

    def toggle_animation(self):
        self.playing = not self.playing
        if self.playing:
            self.play_animation(self.character)
        else:
            self.character.stop()

    def toggle_wire(self):
        self.wireframe = not self.wireframe
        if self.wireframe:
            self.character.setRenderModeWireframe()
        else:
            self.character.clearRenderMode()

    def zoom(self, factor):
        self.distance = min(8.0, max(0.45, self.distance * factor))

    def apply_preset(self, key):
        title, self.heading, self.pitch, self.distance, self.focus_height = self.presets[key]
        self.spinning = False
        properties = WindowProperties()
        properties.setTitle(f"Hollow Crown - Ser Aldren Vey - {title}")
        self.win.requestProperties(properties)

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

    def update_camera(self, task):
        self.apply_drag()
        if self.spinning:
            self.heading += 22 * ClockObject.getGlobalClock().getDt()
        orbit = Vec3(0, -self.distance, 0)
        turn = self.render.attachNewNode("turn")
        turn.setHpr(self.heading, -self.pitch, 0)
        offset = self.render.getRelativeVector(turn, orbit)
        turn.removeNode()
        focus = Vec3(0, 0, self.focus_height)
        self.camera.setPos(focus + offset)
        self.camera.lookAt(focus.x, focus.y, focus.z)
        return task.cont


if __name__ == "__main__":
    CharacterViewer().run()
