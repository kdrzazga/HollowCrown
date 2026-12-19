import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import FighterViewer, WardrobeControls
from GuardDog.guard_dog import GuardDog


class GuardDogViewer(WardrobeControls, FighterViewer):
    def __init__(self, character_class):
        moves = {"b": "bark", "c": "bite", "s": "maul", "p": "pounce", "arrow_down": "dodge_back"}
        super().__init__(character_class, moves, "D on guard / calm", "B bark   C bite   S bite and shake   P pounce   Down arrow  spring back")
        self.presets = {
            "1": (25.0, 6.0, 3.0, 0.48),
            "2": (20.0, 4.0, 1.9, 0.70),
            "3": (12.0, 2.0, 1.5, 0.82),
            "4": (180.0, 8.0, 3.0, 0.48),
            "5": (90.0, 5.0, 2.8, 0.48),
        }
        self.apply_preset("1")
        self.spinning = True

    def toggle_weapon(self):
        self.character.toggle_stance()


if __name__ == "__main__":
    GuardDogViewer(GuardDog).run()
