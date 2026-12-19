from pathlib import Path

from common.runtime.character import Swordsman
from common.runtime.wardrobe import Wardrobe


class DockGuard(Swordsman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "DockGuard")
        self.title = "Saltgate dock guard"
        self.set_stature(0.90)
        self.set_general_speed(0.65)
        choices = {
            "face": {"1": ["Head.1"], "2": ["Head.2"], "3": ["Head.3"], "4": ["Head.4"], "5": ["Head.5"]},
            "headgear": {"kettle hat": ["KettleHat", "Coif"], "coif": ["Coif"], "bare head": ["Hair.{face}"]},
        }
        tints = {
            "livery": {
                "mustard": {"GambesonWool": (1.0, 1.0, 1.0)},
                "moss": {"GambesonWool": (0.34, 0.62, 1.00)},
                "walnut": {"GambesonWool": (0.42, 0.40, 0.75)},
            },
        }
        self.wardrobe = Wardrobe(self, choices, tints)
