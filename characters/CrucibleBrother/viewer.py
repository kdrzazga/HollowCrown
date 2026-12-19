import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import VillagerViewer
from CrucibleBrother.brother import CrucibleBrother


class CrucibleBrotherViewer(VillagerViewer):
    def __init__(self):
        super().__init__(CrucibleBrother, {"h": "look_at_hands", "o": "see_own_face", "t": "talk", "b": "beg", "f": "cower"})
        self.presets["1"] = (25.0, 5.0, 6.0, 1.30)
        self.apply_preset("1")
        self.spinning = True

    def help_lines(self):
        return f"{super().help_lines()}\nE break out of the vat / return to it"

    def bind_controls(self):
        super().bind_controls()
        self.accept("e", self.character.toggle_vat)


if __name__ == "__main__":
    CrucibleBrotherViewer().run()
