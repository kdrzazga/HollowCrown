from pathlib import Path

from common.runtime.character import StanceFighter
from common.runtime.wardrobe import Wardrobe


class GuardDog(StanceFighter):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "GuardDog")
        self.title = "Guard dog"
        self.fight_fade = 0.08
        coats = {"fawn": (0.50, 0.29, 0.14), "black": (0.05, 0.045, 0.045), "brindle": (0.25, 0.12, 0.055), "grey": (0.24, 0.24, 0.25)}
        gear = {"spiked collar": ["Collar"], "harness": ["Harness"], "collar and harness": ["Collar", "Harness"]}
        self.wardrobe = Wardrobe(self, {"gear": gear}, {"coat": {coat: {"DogCoat": tone} for coat, tone in coats.items()}})
