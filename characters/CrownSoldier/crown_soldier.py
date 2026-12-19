from pathlib import Path

from common.runtime.character import Swordsman
from common.runtime.wardrobe import Wardrobe


class CrownSoldier(Swordsman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "CrownSoldier")
        self.title = "Crown soldier"
        self.set_stature(0.97)
        self.set_general_speed(0.80)
        choices = {
            "face": {"1": ["Head.1"], "2": ["Head.2"], "3": ["Head.3"], "4": ["Head.4"], "5": ["Head.5"]},
            "headgear": {"nasal helm": ["NasalHelm", "Coif"], "coif": ["Coif"], "bare head": ["Hair.{face}"]},
        }
        dyes = {"crimson": (0.460, 0.045, 0.055), "black": (0.075, 0.070, 0.080), "bone": (0.640, 0.570, 0.450)}
        tints = {"livery": {name: {"SurcoatWool": dye, "ShieldPaint": dye} for name, dye in dyes.items()}}
        self.wardrobe = Wardrobe(self, choices, tints)
