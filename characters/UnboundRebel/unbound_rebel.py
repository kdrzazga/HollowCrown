from pathlib import Path

from common.runtime.character import Clubman
from common.runtime.wardrobe import Wardrobe


class UnboundRebel(Clubman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "UnboundRebel")
        self.title = "Unbound rebel"
        self.set_stature(0.96)
        self.set_general_speed(0.8)
        choices = {
            "face": {"1": ["Head.1"], "2": ["Head.2"], "3": ["Head.3"], "4": ["Head.4"], "5": ["Head.5"]},
            "headgear": {"bare head": ["Hair.{face}"], "hood": ["Hood"], "headscarf": ["Bandana", "Hair.{face}"]},
        }
        tints = {
            "face": {
                "1": {"BodySkin": (1.0, 1.0, 1.0)},
                "2": {"BodySkin": (1.22, 1.13, 1.15)},
                "3": {"BodySkin": (0.95, 0.85, 0.84)},
                "4": {"BodySkin": (1.05, 0.94, 0.90)},
                "5": {"BodySkin": (1.31, 1.26, 1.35)},
            },
            "rags": {
                "linen": {"TunicLinen": (1.0, 1.0, 1.0), "RagTrousers": (1.0, 1.0, 1.0)},
                "mud": {"TunicLinen": (0.46, 0.36, 0.28), "RagTrousers": (1.25, 1.05, 0.85)},
                "ash": {"TunicLinen": (0.44, 0.50, 0.62), "RagTrousers": (0.80, 0.72, 0.66)},
            },
        }
        self.wardrobe = Wardrobe(self, choices, tints)
