from pathlib import Path

from panda3d.core import AmbientLight, ClockObject, DirectionalLight, Fog, PointLight

from acts.narration import Caption
from game.controls import FirstPersonControls
from game.level import Level
from game.player import Player


class SaltgateDocks:
    def __init__(self, app):
        self.app = app
        self.folder = Path(__file__).resolve().parent
        self.font = self.folder.parents[1] / "intro" / "resources" / "BLKCHCRY.TTF"
        self.sky = (0.026, 0.033, 0.048, 1)
        self.drowning_height = -2.6
        self.longest_frame = 0.1
        self.help_seconds = 9.0
        self.help_text = "Mouse look     W A S D run     Shift walk     Ctrl or C crouch     Esc menu"

        self.level = Level(app.loader, app.render, self.folder / "SaltgateDocks.glb")
        self.controls = FirstPersonControls(app)
        self.player = Player(self.level, app.camera)
        self.caption = Caption(app, self.font)
        self.lights = []
        self.build_lights()
        self.player.place(self.level.marker("Start_Player"))

    def build_lights(self):
        self.app.setBackgroundColor(*self.sky)
        self.app.camLens.setNearFar(0.08, 220)
        self.app.camLens.setMinFov(56)
        ambient = AmbientLight("night-sky")
        ambient.setColor((0.38, 0.43, 0.55, 1))
        self.add_light(ambient)
        moon = DirectionalLight("moon")
        moon.setColor((0.95, 1.10, 1.45, 1))
        self.add_light(moon).setHpr(-35, -48, 0)
        for marker in self.level.markers("Light"):
            lantern = PointLight(marker.getName())
            lantern.setColor((9.0, 5.4, 2.4, 1))
            lantern.setAttenuation((1, 0, 0.35))
            self.add_light(lantern).setPos(marker.getPos(self.level.root))
        self.fog = Fog("harbour-mist")
        self.fog.setColor(*self.sky[:3])
        self.fog.setExpDensity(0.014)
        self.level.root.setFog(self.fog)

    def add_light(self, light):
        node = self.level.root.attachNewNode(light)
        self.level.root.setLight(node)
        self.lights.append(node)
        return node

    @property
    def running(self):
        return self.app.taskMgr.hasTaskNamed("saltgate-docks")

    def start(self):
        self.caption.show(self.help_text)
        self.app.taskMgr.doMethodLater(self.help_seconds, self.hide_help, "saltgate-help")
        self.resume()

    def hide_help(self, task):
        self.caption.clear()
        return task.done

    def resume(self):
        self.controls.capture()
        self.app.taskMgr.add(self.advance, "saltgate-docks")

    def pause(self):
        self.app.taskMgr.remove("saltgate-docks")
        self.controls.release()

    def advance(self, task):
        if not self.controls.window_active:
            self.app.open_menu()
            return task.done
        self.player.advance(min(self.longest_frame, ClockObject.getGlobalClock().getDt()), self.controls.read())
        if self.player.body.getZ() < self.drowning_height:
            self.player.return_to_footing()
        return task.cont

    def stop(self):
        self.pause()
        self.app.taskMgr.remove("saltgate-help")
        self.caption.remove()
        self.player.remove()
        self.level.remove()
