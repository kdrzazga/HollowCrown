import copy
import sys

import simplepbr
from direct.showbase.ShowBase import ShowBase
from panda3d.core import GraphicsPipeSelection, loadPrcFileData

from acts.act1.ravenmoor_abbey.ravenmoor_abbey import RavenmoorAbbey
from acts.act1.saltgate_docks.saltgate_docks import SaltgateDocks
from acts.act1.tollhouse.tollhouse import Tollhouse
from acts.act2.crucible.crucible import Crucible
from acts.act2.lower_esk.lower_esk import LowerEsk
from acts.act2.night_of_masks.night_of_masks import NightOfMasks
from acts.act3.deepvault.deepvault import Deepvault
from acts.act3.grey_capital.grey_capital import GreyCapital
from acts.intro.intro import Intro
from game.character_sheet import CharacterSheet
from game.console import Console
from game.stats_screen import StatsScreen
from menu_actions.main_menu import MainMenu


class HollowCrown(ShowBase):
    def __init__(self, windowed=False, first_mission=0):
        self.title = "Hollow Crown"
        self.window_size = (1280, 720)
        self.configure_screen(windowed)
        super().__init__()
        self.disableMouse()
        self.setBackgroundColor(0, 0, 0)
        self.missions = [SaltgateDocks, Tollhouse, RavenmoorAbbey, LowerEsk, Crucible, NightOfMasks, GreyCapital, Deepvault]
        self.mission_acts = [1, 1, 1, 2, 2, 2, 3, 3]
        self.act_titles = {1: "Act I: The Loyal Knight", 2: "Act II: The Hunted", 3: "Act III: The Hollow Crown"}
        self.first_mission, self.mission_number = first_mission, first_mission
        self.mission = None
        self.starting_stories = {
            4: {"gear": ["cuirass", "helmet", "axe"]},
            5: {"gear": ["cuirass", "helmet", "axe"], "bombs": 2, "caelan": "alive", "koobah_companion": {"face": "2", "headgear": "coif", "layer": "hood", "colour": "slate"}},
            6: {"gear": ["cuirass", "helmet", "axe"], "bombs": 2, "caelan": "alive", "fisherwoman": "freed", "synod_roster": True, "ninth_bell": "caelan", "koobah_companion": {"face": "2", "headgear": "coif", "layer": "hood", "colour": "slate"}},
            7: {"gear": ["cuirass", "helmet", "axe"], "bombs": 2, "caelan": "alive", "fisherwoman": "freed", "synod_roster": True, "ninth_bell": "caelan", "brothers_freed": 3, "koobah": "killed by Gunnar", "mercy_given": True},
        }
        self.starting_experience = {6: 1000, 7: 1000}
        self.story = self.starting_story()
        self.experience = 0
        self.sheet = CharacterSheet()
        self.invincible = False
        self.timer_held = False
        self.renderer = None
        self.menu = MainMenu(self)
        self.console = Console(self)
        self.stats = StatsScreen(self)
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

    @property
    def opens_act(self):
        number = self.mission_number
        return number == 0 or self.mission_acts[number - 1] != self.mission_acts[number]

    @property
    def act_title(self):
        return self.act_titles[self.mission_acts[self.mission_number]] if self.opens_act else ""

    @property
    def ends_act(self):
        act = self.mission_acts[self.mission_number]
        return not self.last_mission and self.mission_acts[self.mission_number + 1] != act

    def starting_story(self):
        return copy.deepcopy(self.starting_stories.get(self.first_mission, {}))

    def start_new_game(self):
        self.mission_number = self.first_mission
        self.story = self.starting_story()
        self.experience = self.starting_experience.get(self.first_mission, 0)
        self.sheet = CharacterSheet()
        if self.experience:
            self.train_before_mission()
        else:
            self.start_mission()

    def train_before_mission(self):
        self.intro.stop()
        if self.mission:
            self.mission.stop()
            self.mission = None
        self.setBackgroundColor(0, 0, 0)
        self.menu.hide()
        self.stats.open_for_training(self.start_mission)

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
        if self.ends_act:
            self.mission.stop()
            self.mission = None
            self.setBackgroundColor(0, 0, 0)
            self.stats.open_for_training(self.travel_on)
            return
        self.travel_on()

    def travel_on(self):
        if not self.last_mission:
            self.mission_number += 1
            self.start_mission()
            return
        if self.mission:
            self.mission.stop()
        self.mission = None
        self.setBackgroundColor(0, 0, 0)
        self.menu.show()

    def toggle_menu(self):
        if not self.mission:
            return
        if self.stats.spending:
            return
        if self.console.opened:
            self.console.toggle()
        elif self.stats.opened:
            self.stats.toggle()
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
    first_mission = next((int(arg) - 1 for arg in args if arg in ("1", "2", "3", "4", "5", "6", "7", "8")), 0)
    HollowCrown(windowed=windowed, first_mission=first_mission).run()
