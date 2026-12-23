import math

from game.modelling.meals import Meal
from game.modelling.ornaments import Ornaments


class Feast:
    def __init__(self, builder):
        self.builder = builder
        self.x, self.y = (40.9, 42.3), (3.2, 8.8)
        self.top = 0.82
        self.middle = 41.6, 6.0
        self.meals = (
            ("chicken", 41.14, 4.0), ("bread", 41.14, 4.9), ("sausage", 41.14, 7.1), ("chicken", 41.14, 8.0),
            ("sausage", 42.06, 4.0), ("bread", 42.06, 4.9), ("bread", 42.06, 7.1), ("sausage", 42.06, 8.0),
        )

    def build(self):
        self.build_table()
        self.build_pig()
        self.build_wine()
        for kind, x, y in self.meals:
            self.builder.serve(kind, (x, y, self.top))

    def build_table(self):
        (west, east), (south, north) = self.x, self.y
        self.builder.part("Solid_Ballroom_FeastTable").box((west + 0.04, east - 0.04), (south + 0.04, north - 0.04), (0, self.top - 0.02), "mahogany")
        cloth = Ornaments(self.builder.part("Decor_Ballroom_FeastCloth"))
        cloth.part.box((west - 0.02, east + 0.02), (south - 0.02, north + 0.02), (self.top - 0.02, self.top), "creampaint")
        sides = (((west, south), (west, north), (-1, 0), 26), ((east, south), (east, north), (1, 0), 26), ((west, south), (east, south), (0, -1), 7), ((west, north), (east, north), (0, 1), 7))
        for start, end, out, folds in sides:
            cloth.curtain(start, end, out, self.top - 0.01, 0.06, "creampaint", folds, depth=0.025)
        cloth.part.box((west + 0.45, east - 0.45), (south, north), (self.top, self.top + 0.004), "redbrocade")

    def build_pig(self):
        x, y = self.middle
        plate = Ornaments(self.builder.part("Decor_Ballroom_PigPlate"))
        outline = [(x + 0.40 * math.cos(turn), y + 0.86 * math.sin(turn), self.top + 0.045) for turn in (2 * math.pi * step / 48 for step in range(48))]
        base = [(px, py, self.top + 0.02) for px, py, _ in outline]
        plate.part.solid(base, [tuple(range(48))], "steel")
        plate.part.tube(outline, 0.024, 8, "gilt", closed=True, smooth=True)
        pig = Meal(self.builder.part("Decor_Ballroom_Pig"), (x, y, self.top + 0.02))
        pig.lump((0, 0.05, 0.21), (0.21, 0.46, 0.20), "roast", rings=16, sides=28)
        pig.lump((0, 0.32, 0.22), (0.20, 0.24, 0.20), "roast", rings=12, sides=24)
        pig.lump((0, -0.30, 0.23), (0.17, 0.20, 0.17), "roast", rings=12, sides=24)
        pig.lump((0, -0.49, 0.24), (0.125, 0.17, 0.125), "roast", rings=12, sides=20)
        pig.lump((0, -0.64, 0.20), (0.066, 0.10, 0.060), "roast", rings=10, sides=16)
        pig.lump((0, -0.735, 0.20), (0.062, 0.016, 0.056), "crust", rings=8, sides=16)
        pig.lump((0, -0.735, 0.135), (0.044, 0.044, 0.042), "redvelvet", rings=8, sides=14)
        for side in (-1, 1):
            pig.lump((side * 0.024, -0.750, 0.205), (0.010, 0.006, 0.014), "iron", rings=5, sides=8)
            pig.lump((side * 0.078, -0.565, 0.300), (0.012, 0.012, 0.010), "iron", rings=5, sides=8)
            pig.lump((side * 0.105, -0.455, 0.355), (0.050, 0.022, 0.085), "crust", turn=side * -25, tilt=28, rings=8, sides=12)
            pig.lump((side * 0.185, 0.33, 0.11), (0.080, 0.17, 0.095), "roast", turn=side * 12, rings=10, sides=16)
            pig.lump((side * 0.185, -0.26, 0.09), (0.060, 0.14, 0.075), "roast", turn=side * -12, rings=10, sides=16)
            pig.tube(((side * 0.20, 0.24, 0.07), (side * 0.215, 0.10, 0.045), (side * 0.205, 0.00, 0.040)), 0.034, "roast")
            pig.tube(((side * 0.19, -0.34, 0.07), (side * 0.205, -0.47, 0.045), (side * 0.185, -0.56, 0.040)), 0.030, "roast")
            pig.lump((side * 0.203, -0.02, 0.040), (0.036, 0.034, 0.034), "crust", rings=6, sides=10)
            pig.lump((side * 0.180, -0.585, 0.038), (0.032, 0.032, 0.032), "crust", rings=6, sides=10)
        curl = [(0.030 * math.cos(turn), 0.545 + 0.010 * turn, 0.27 + 0.030 * math.sin(turn)) for turn in (step * 0.6 for step in range(16))]
        pig.tube(curl, 0.010, "crust")
        for step in range(22):
            turn = 2 * math.pi * step / 22
            place = 0.325 * math.cos(turn), 0.775 * math.sin(turn), 0.030
            if step % 3:
                pig.lump(place, (0.060, 0.045, 0.026), "hedge", turn=step * 47, rings=6, sides=9)
            else:
                pig.lump((place[0], place[1], 0.045), (0.040, 0.040, 0.038), "redvelvet" if step % 2 else "gilt", rings=7, sides=12)

    def build_wine(self):
        glasses = Ornaments(self.builder.part("Decor_Ballroom_Wine"))
        for step in range(7):
            y = self.y[0] + 0.45 + step * (self.y[1] - self.y[0] - 0.90) / 6
            for x in (self.x[0] + 0.52 - 0.40 * (step == 3), self.x[1] - 0.52 + 0.40 * (step == 3)):
                if 0 < abs(y - self.middle[1]) < 0.95:
                    x += -0.30 if x < self.middle[0] else 0.30
                self.pour(glasses, x, y)
        for y in (self.y[0] + 0.22, self.y[1] - 0.22):
            glasses.turned((self.middle[0], y, self.top), [(0.06, 0), (0.085, 0.03), (0.09, 0.12), (0.035, 0.20), (0.028, 0.28), (0.045, 0.31)], "steel")

    def pour(self, glasses, x, y):
        glasses.turned((x, y, self.top), [(0.034, 0), (0.034, 0.005), (0.006, 0.014), (0.006, 0.085), (0.020, 0.095)], "crystal", 12)
        glasses.turned((x, y, self.top + 0.092), [(0.012, 0), (0.034, 0.022), (0.038, 0.050)], "redvelvet", 12)
        rim = [(x + 0.036 * math.cos(turn), y + 0.036 * math.sin(turn), self.top + 0.172) for turn in (2 * math.pi * step / 12 for step in range(12))]
        glasses.part.tube(rim, 0.0025, 5, "crystal", closed=True)
        for start in range(0, 12, 3):
            px, py, pz = rim[start]
            glasses.part.tube(((px, py, pz), (x + (px - x) * 1.05, y + (py - y) * 1.05, pz - 0.032)), 0.0018, 4, "crystal")
