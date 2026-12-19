from pathlib import Path

from common.runtime.character import Villager
from common.runtime.wardrobe import Wardrobe


class Churchman(Villager):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "Churchman")
        self.title = "Churchman"
        self.set_general_speed(0.75)
        self.heights = {"short": 0.88, "middle": 0.97, "tall": 1.07}
        self.height = "middle"
        complexions = {"1": (1.15, 1.25, 1.36), "2": (1.27, 1.15, 1.22), "3": (1.05, 1.06, 1.08)}
        choices = {
            "face": {face: [f"Head.{face}", f"Hair.{face}"] for face in complexions},
            "hat": {"skullcap": ["Skullcap"], "tonsure": [], "mitre": ["Mitre"]},
        }
        tints = {
            "face": {face: {"BodySkin": tone} for face, tone in complexions.items()},
            "rank": {
                "priest": self.vestments((0.10, 0.10, 0.13), (0.45, 0.33, 0.10)),
                "canon": self.vestments((0.22, 0.05, 0.10), (0.50, 0.40, 0.20)),
                "inquisitor": self.vestments((0.30, 0.28, 0.25), (0.08, 0.08, 0.10)),
            },
        }
        self.wardrobe = Wardrobe(self, choices, tints)
        self.set_height(self.height)

    def vestments(self, cape, stole):
        return {"RankCape": cape, "Skullcap": cape, "RankStole": stole}

    def set_height(self, height):
        if height not in self.heights:
            raise ValueError(f"Unknown height {height!r}; expected one of {list(self.heights)}")
        self.height = height
        self.set_stature(self.heights[height])

    def next_height(self):
        names = list(self.heights)
        self.set_height(names[(names.index(self.height) + 1) % len(names)])
