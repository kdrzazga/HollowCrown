from pathlib import Path

from common.runtime.townsfolk import Townsfolk


class Townswoman(Townsfolk):
    def __init__(self, loader, parent):
        headgear = {"bare head": ["Hair.{face}", "Updo.{face}"], "kerchief": ["Kerchief"], "linen cap": ["LinenCap"]}
        layers = {"dress": [], "apron": ["Apron"], "shawl": ["Shawl"]}
        complexions = {"1": (1.20, 1.25, 1.30), "2": (0.36, 0.29, 0.24), "3": (1.18, 1.28, 1.40)}
        super().__init__(loader, parent, Path(__file__).resolve().parent, "Townswoman", headgear, layers, complexions)
        self.title = "Townswoman"
        self.set_stature(0.90)
        self.set_general_speed(0.85)
