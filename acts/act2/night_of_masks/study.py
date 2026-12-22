import math
import random

from mathutils import Vector

from game.modelling.ornaments import Ornaments


class Study:
    def __init__(self, builder):
        self.builder = builder
        self.x, self.y = builder.rooms["Study"]
        self.desk = 20.9, 19.2
        self.desk_top = 0.80
        self.chance = random.Random(41)
        self.bindings = "bookleather", "mahogany", "olivesilk", "redvelvet", "bluemarble", "crust"

    def build(self):
        self.build_shelves()
        self.build_desk()
        self.build_trim()
        self.build_globe()

    def build_shelves(self):
        (west, east), (_, north) = self.x, self.y
        case = self.builder.part("Solid_Study_Shelves")
        books = self.builder.part("Decor_Study_Books")
        case.box((west, east), (north - 0.03, north), (0, 2.9), "mahogany")
        for height in (0.0, 0.48, 0.96, 1.44, 1.92, 2.40, 2.88):
            case.box((west, east), (north - 0.40, north), (height, height + 0.04), "mahogany")
        bays = 6
        width = (east - west) / bays
        for bay in range(bays + 1):
            x = min(east - 0.03, max(west + 0.03, west + bay * width))
            case.box((x - 0.03, x + 0.03), (north - 0.42, north), (0, 2.96), "mahogany")
        for bay in range(bays):
            for height in (0.04, 0.52, 1.00, 1.48, 1.96, 2.44):
                self.fill_shelf(books, west + bay * width + 0.05, west + (bay + 1) * width - 0.05, north, height)

    def fill_shelf(self, books, start, end, north, height):
        x = start
        while x < end - 0.10:
            if self.chance.random() < 0.07:
                x += self.chance.uniform(0.10, 0.25)
                continue
            thick = min(self.chance.uniform(0.045, 0.095), end - x)
            books.box((x, x + thick - 0.004), (north - self.chance.uniform(0.27, 0.34), north - 0.03), (height, height + self.chance.uniform(0.26, 0.40)), self.chance.choice(self.bindings))
            x += thick

    def build_desk(self):
        x, y = self.desk
        desk = self.builder.part("Solid_Study_Desk")
        desk.block((x, y, self.desk_top - 0.06), (1.15, 2.30, 0.06), "mahogany")
        for side in (-0.80, 0.80):
            desk.block((x, y + side, 0), (0.95, 0.55, self.desk_top - 0.06), "mahogany")
        trim = Ornaments(self.builder.part("Decor_Study_DeskTrim"))
        west, along = Vector((-1, 0, 0)), Vector((0, 1, 0))
        for side in (-0.80, 0.80):
            for low in (0.08, 0.40):
                trim.panel((x - 0.475, y + side - 0.22, low), along, west, 0.44, 0.26, 0.010)
        trim.part.block((x, y, self.desk_top), (0.80, 1.40, 0.004), "olivesilk")
        for side in (-0.95, 0.95):
            trim.candle((x + 0.25, y + side, self.desk_top), 0.20)
        trim.part.block((x + 0.30, y + 0.45, self.desk_top), (0.30, 0.22, 0.012), "paper")
        trim.part.block((x + 0.26, y - 0.50, self.desk_top), (0.22, 0.30, 0.10), "bookleather")
        trim.armchair(x + 1.10, y, 0.0, math.pi / 2)
        roster = self.builder.part("Decor_Study_Roster")
        roster.block((x - 0.22, y, self.desk_top), (0.34, 0.46, 0.05), "redvelvet")
        for side in (-0.115, 0.115):
            roster.block((x - 0.22, y + side, self.desk_top + 0.05), (0.30, 0.21, 0.018), "paper")
        self.builder.marker("Roster", (x - 0.25, y, self.desk_top + 0.10))

    def build_trim(self):
        (west, east), (south, _) = self.x, self.y
        trim = Ornaments(self.builder.part("Decor_Study_Trim"))
        up_x, up_y = Vector((1, 0, 0)), Vector((0, 1, 0))
        for left, right in ((12.8, 14.9), (15.1, 17.1), (18.9, 21.2), (21.4, 23.7)):
            trim.panel((left, south, 0.9), up_x, up_y, right - left, 2.5)
        trim.panel((east, 16.3, 0.9), up_y, Vector((-1, 0, 0)), 5.0, 2.5)
        for x in (15.0, 21.3):
            trim.sconce((x, south, 2.1), (0, 1))
        trim.sconce((west, 17.4, 2.1), (1, 0))
        drape = Ornaments(self.builder.part("Decor_Study_Drapes"))
        drape.curtain((west + 0.10, 18.6), (west + 0.10, 21.2), (1, 0), 3.1, 0.03, "redvelvet", 12)
        drape.valance((west + 0.20, 18.5), (west + 0.20, 21.3), (1, 0), 3.3, 0.45, 4, "redbrocade")
        rug = self.builder.part("Decor_Study_Carpet")
        rug.tile = 4.0
        rug.box((15.6, 19.6), (17.2, 21.2), (0.0, 0.012), "carpet")

    def build_globe(self):
        x, y = 23.2, 17.0
        globe = Ornaments(self.builder.part("Solid_Study_Globe"))
        globe.turned((x, y, 0), [(0.24, 0), (0.22, 0.05), (0.05, 0.10), (0.06, 0.45), (0.03, 0.62)], "mahogany", 12)
        globe.ball((x, y, 0.92), 0.30, "bluemarble", 20)
        ring = [(x + 0.35 * math.cos(turn), y, 0.92 + 0.35 * math.sin(turn)) for turn in (2 * math.pi * step / 28 for step in range(28))]
        globe.part.tube(ring, 0.014, 6, "gilt", closed=True)
