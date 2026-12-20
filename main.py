import sys

import simplepbr
from direct.showbase.ShowBase import ShowBase
from panda3d.core import GraphicsPipeSelection, loadPrcFileData

from acts.act1.ravenmoor_abbey.ravenmoor_abbey import RavenmoorAbbey
from acts.act1.saltgate_docks.saltgate_docks import SaltgateDocks
from acts.act1.tollhouse.tollhouse import Tollhouse
from acts.intro.intro import Intro
from game.console import Console
from menu_actions.main_menu import MainMenu


class HollowCrown(ShowBase):
    def __init__(self, windowed=False, first_mission=0):
        self.title = "Hollow Crown"
        self.window_size = (1280, 720)
        self.configure_screen(windowed)
        super().__init__()
        self.disableMouse()
        self.setBackgroundColor(0, 0, 0)
        self.missions = [SaltgateDocks, Tollhouse, RavenmoorAbbey]
        self.first_mission, self.mission_number = first_mission, first_mission
        self.mission = None
        self.story = {}
        self.experience = 0
        self.invincible = False
        self.timer_held = False
        self.renderer = None
        self.menu = MainMenu(self)
        self.console = Console(self)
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

    @property
    def last_mission(self):
        return self.mission_number == len(self.missions) - 1

    def start_new_game(self):
        self.mission_number = self.first_mission
        self.story = {}
        self.experience = 0
        self.start_mission()

    def start_mission(self):
        self.intro.stop()
        if self.mission:
            self.mission.stop()
        self.start_renderer()
        self.menu.hide()
        self.mission = self.missions[self.mission_number](self)
        self.mission.start()

    def travel(self, mission_number, story):
        self.mission_number = mission_number
        self.story = story
        self.start_mission()

    def set_invincible(self, invincible):
        self.invincible = invincible
        if self.mission:
            self.mission.hero.invincible = invincible

    def finish_mission(self):
        if not self.last_mission:
            self.mission_number += 1
            self.start_mission()
            return
        self.mission.stop()
        self.mission = None
        self.setBackgroundColor(0, 0, 0)
        self.menu.show()

    def toggle_menu(self):
        if not self.mission:
            return
        if self.console.opened:
            self.console.toggle()
        elif self.mission.running:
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
    first_mission = next((int(arg) - 1 for arg in args if arg in ("1", "2", "3")), 0)
    HollowCrown(windowed=windowed, first_mission=first_mission).run()
