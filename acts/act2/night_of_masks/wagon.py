import math

from game.modelling.ornaments import Ornaments


class ParkedWagon:
    def __init__(self, builder, wall_face):
        self.builder = builder
        self.wall_face = wall_face
        self.x = -17.0, -13.6
        self.y = wall_face - 1.45, wall_face - 0.22
        self.bed, self.board = 1.25, 0.10
        self.wheel, self.rim = 0.52, 0.045
        self.axles = -16.3, -14.3

    def build(self):
        self.build_hull()
        self.build_body()
        self.build_goods()
        self.build_wheels()
        self.build_shafts()

    def build_hull(self):
        (west, east), south = self.x, self.y[0]
        self.builder.part("Solid_WagonHull").box((west, east + 0.05), (south - 0.05, self.wall_face), (0, self.bed), "planks")

    def build_body(self):
        (west, east), (south, north) = self.x, self.y
        body = self.builder.part("Decor_Wagon")
        body.box((west, east), (south, north), (self.bed - self.board, self.bed), "planks")
        body.box((west, east), (south - 0.05, south), (self.bed - 0.16, self.bed + 0.26), "planks")
        body.box((east, east + 0.05), (south - 0.05, north), (self.bed - 0.16, self.bed + 0.40), "planks")
        for x in (west + 0.06, -15.3, east - 0.06):
            body.box((x - 0.05, x + 0.05), (south - 0.10, south - 0.05), (self.bed - 0.25, self.bed + 0.32), "crate")
        for y in (south + 0.28, north - 0.28):
            body.box((west + 0.05, east), (y - 0.06, y + 0.06), (self.bed - 0.26, self.bed - self.board), "crate")

    def build_goods(self):
        south, north = self.y
        goods = self.builder.part("Solid_WagonCrates")
        goods.box((-14.95, -13.85), (north - 0.95, north + 0.08), (self.bed, 1.92), "crate")
        goods.box((-18.15, -17.10), (south + 0.10, south + 1.12), (0, 0.65), "crate")

    def build_wheels(self):
        south, north = self.y
        wheels = Ornaments(self.builder.part("Decor_WagonWheels"))
        for x in self.axles:
            wheels.part.tube(((x, south - 0.16, self.wheel), (x, north + 0.14, self.wheel)), 0.045, 8, "crate")
            wheels.part.box((x - 0.07, x + 0.07), (south + 0.20, north - 0.20), (self.wheel, self.bed - 0.26), "crate")
            for y in (south - 0.14, north + 0.10):
                turns = [2 * math.pi * step / 24 for step in range(24)]
                for radius, thick, material in ((self.wheel - 0.05, self.rim, "planks"), (self.wheel - 0.012, 0.012, "iron")):
                    wheels.part.tube([(x + radius * math.cos(turn), y, self.wheel + radius * math.sin(turn)) for turn in turns], thick, 6, material, closed=True, smooth=True)
                wheels.part.tube(((x, y - 0.07, self.wheel), (x, y + 0.07, self.wheel)), 0.085, 10, "crate")
                for turn in turns[::3]:
                    wheels.part.tube(((x, y, self.wheel), (x + 0.46 * math.cos(turn), y, self.wheel + 0.46 * math.sin(turn))), 0.022, 6, "planks")

    def build_shafts(self):
        east = self.x[1]
        shafts = self.builder.part("Decor_WagonShafts")
        for y in (self.y[0] + 0.25, self.y[1] - 0.25):
            shafts.tube(((east - 0.3, y, self.bed - 0.18), (east + 1.0, y, 0.55), (east + 2.1, y, 0.05)), 0.04, 8, "planks", smooth=True)
