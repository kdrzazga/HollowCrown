from pathlib import Path

from common.runtime.townsfolk import ArmedTownsfolk


class Townsman(ArmedTownsfolk):
    def __init__(self, loader, parent):
        headgear = {"bare head": ["Hair.{face}"], "felt hat": ["Hat", "Hair.{face}"], "cap": ["Cap", "Hair.{face}"], "coif": ["Coif"]}
        layers = {"tunic": [], "apron": ["Apron"], "hood": ["HoodCape"]}
        complexions = {"1": (0.97, 0.92, 0.88), "2": (1.18, 1.26, 1.32), "3": (1.0, 0.96, 0.97), "4": (1.13, 1.13, 1.13), "5": (1.11, 1.25, 1.39)}
        super().__init__(loader, parent, Path(__file__).resolve().parent, "Townsman", headgear, layers, complexions)
        self.title = "Townsman"
        self.set_stature(0.94)
        self.set_general_speed(0.85)
