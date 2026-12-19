from pathlib import Path

from common.runtime.townsfolk import Townsfolk


class Townsman(Townsfolk):
    def __init__(self, loader, parent):
        headgear = {"bare head": ["Hair.{face}"], "felt hat": ["Hat", "Hair.{face}"], "cap": ["Cap", "Hair.{face}"], "coif": ["Coif"]}
        layers = {"tunic": [], "apron": ["Apron"], "hood": ["HoodCape"]}
        complexions = {"1": (0.61, 0.51, 0.44), "2": (1.18, 1.26, 1.32), "3": (1.0, 0.96, 0.97)}
        super().__init__(loader, parent, Path(__file__).resolve().parent, "Townsman", headgear, layers, complexions)
        self.title = "Townsman"
        self.set_stature(0.94)
        self.set_general_speed(0.85)
