import math
import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = str(folder), str(folder.parent)

from game.modelling.level_builder import LevelBuilder


class BombBuilder(LevelBuilder):
    def __init__(self):
        super().__init__(folder / "resources", "Bomb")
        self.sides = 24
        self.radius = 0.085

    def build(self):
        bomb = self.part("Bomb")
        self.turn(bomb, [(math.sin(angle) * self.radius, -math.cos(angle) * self.radius) for angle in self.steps(0.12, math.pi - 0.35, 14)], "elixir")
        for height in (-0.035, 0.035):
            girth = math.sqrt(self.radius ** 2 - height ** 2) + 0.004
            self.turn(bomb, [(girth, height - 0.007), (girth, height + 0.007)], "iron")
        self.turn(bomb, [(0.032, 0.076), (0.032, 0.105), (0.038, 0.108), (0.038, 0.118)], "iron")
        self.turn(bomb, [(0.026, 0.118), (0.022, 0.138)], "bookleather")
        bomb.tube(((0, 0, 0.136), (0.006, 0, 0.160), (0.020, 0, 0.180)), 0.005, 8, "rope", smooth=True)
        self.create_parts()

    @staticmethod
    def steps(first, last, count):
        return [first + (last - first) * step / (count - 1) for step in range(count)]

    def turn(self, part, profile, material):
        sides = self.sides
        corners = [(radius * math.cos(angle), radius * math.sin(angle), height) for radius, height in profile for angle in (2 * math.pi * side / sides for side in range(sides))]
        faces = [(ring * sides + side, ring * sides + (side + 1) % sides, (ring + 1) * sides + (side + 1) % sides, (ring + 1) * sides + side) for ring in range(len(profile) - 1) for side in range(sides)]
        faces += [tuple(reversed(range(sides))), tuple((len(profile) - 1) * sides + side for side in range(sides))]
        part.solid(corners, faces, material, smooth=True)


if __name__ == "__main__":
    builder = BombBuilder()
    builder.build()
    builder.save()
