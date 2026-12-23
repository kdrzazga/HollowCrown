import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = str(folder), str(folder.parent)

from game.modelling.level_builder import LevelBuilder
from game.modelling.ornaments import Ornaments


class MercyBuilder(LevelBuilder):
    def __init__(self):
        super().__init__(folder / "resources", "Mercy")

    def build(self):
        vial = Ornaments(self.part("Mercy"))
        vial.turned((0, 0, 0), [(0.030, 0), (0.036, 0.006), (0.036, 0.095), (0.030, 0.112), (0.015, 0.124), (0.015, 0.150)], "elixir", 24)
        vial.turned((0, 0, 0.146), [(0.019, 0), (0.019, 0.010)], "brass", 24)
        vial.turned((0, 0, 0.156), [(0.014, 0), (0.016, 0.026)], "bookleather", 24)
        vial.turned((0, 0, 0.032), [(0.0375, 0), (0.0375, 0.042)], "paper", 24)
        vial.turned((0, -0.034, 0.053), [(0.001, -0.012), (0.012, 0), (0.001, 0.012)], "blood", 16)
        self.create_parts()


if __name__ == "__main__":
    builder = MercyBuilder()
    builder.build()
    builder.save()
