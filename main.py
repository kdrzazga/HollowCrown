import sys

import simplepbr
from direct.showbase.ShowBase import ShowBase
from panda3d.core import GraphicsPipeSelection, loadPrcFileData

from acts.act1.saltgate_docks.saltgate_docks import SaltgateDocks
from acts.intro.intro import Intro
from menu_actions.main_menu import MainMenu


class HollowCrown(ShowBase):
    def __init__(self, windowed=False):
        self.title = "Hollow Crown"
        self.window_size = (1280, 720)
        self.configure_screen(windowed)
        super().__init__()
        self.disableMouse()
        self.setBackgroundColor(0, 0, 0)
        self.mission = None
        self.story = {}
        self.experience = 0
        self.renderer = None
        self.menu = MainMenu(self)
        self.intro = Intro(self)
        self.intro.start()
        self.accept("escape", self.toggle_menu)

    def configure_screen(self, windowed):
        if not windowed:
            loadPrcFileData("", "dpi-aware true")
        width, height = self.window_size if windowed else self.desktop_size()
        loadPrcFileData("", f"window-title {self.title}")
        loadPrcFileData("", f"win-size {width} {height}")
        loadPrcFileData("", f"fullscreen {'false' if windowed else 'true'}")
        loadPrcFileData("", "sync-video true")
        loadPrcFileData("", "notify-level-ffmpeg error")

    def start_renderer(self):
        if not self.renderer:
            self.renderer = simplepbr.init(
                msaa_samples=2, max_lights=5, use_normal_maps=True, use_emission_maps=True, enable_fog=True, enable_shadows=False, use_hardware_skinning=True,
            )

    def start_new_game(self):
        self.intro.stop()
        if self.mission:
            self.mission.stop()
        self.start_renderer()
        self.menu.hide()
        self.experience = 0
        self.mission = SaltgateDocks(self)
        self.mission.start()

    def finish_mission(self):
        self.mission.stop()
        self.mission = None
        self.setBackgroundColor(0, 0, 0)
        self.menu.show()

    def toggle_menu(self):
        if not self.mission:
            return
        if self.mission.running:
            self.open_menu()
        else:
            self.menu.hide()
            self.mission.resume()

    def open_menu(self):
        self.mission.pause()
        self.menu.show()

    def desktop_size(self):
        screen = GraphicsPipeSelection.getGlobalPtr().makeDefaultPipe()
        if not screen or not screen.getDisplayWidth():
            return self.window_size
        return screen.getDisplayWidth(), screen.getDisplayHeight()


if __name__ == "__main__":
    args = [arg.lower() for arg in sys.argv[1:]]
    windowed = any(arg in ("w", "window", "windowed") for arg in args)
    HollowCrown(windowed=windowed).run()
