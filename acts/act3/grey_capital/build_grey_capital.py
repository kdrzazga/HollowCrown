import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = str(folder), str(folder.parents[2])

from game.modelling.level_builder import LevelBuilder
from game.modelling.masonry import Masonry
from game.modelling.ornaments import Ornaments


class GreyCapitalBuilder(LevelBuilder):
    def __init__(self):
        super().__init__(folder, "GreyCapital")
        self.city = (-38.0, 62.0), (-30.0, 44.0)
        self.outside = (62.0, 92.0), (-30.0, 16.0)
        self.wall_x = 62.0, 62.8
        self.wall_height = 7.0
        self.gate, self.gate_height = (-2.0, 2.0), 4.2
        self.lane, self.lane_height = (-25.0, -22.0), 2.4
        self.shelter = (-27.0, -13.0), (4.4, 14.0)
        self.shelter_door = -20.9, -19.5
        self.shelter_height = 3.2
        self.wells = (12.0, 0.0), (5.0, 30.0)
        self.braziers = (-32.0, 2.9), (-9.0, -2.9), (1.0, 11.0), (22.5, 11.5), (0.5, -11.5), (24.0, -5.5), (36.0, 2.9), (50.8, 3.2), (59.8, -3.3), (-5.5, 24.5), (14.5, 35.0), (66.0, 4.0), (79.0, 3.4)
        self.shaft, self.shaft_depth = ((73.4, 76.6), (-7.6, -4.4)), 9.0

    def build(self):
        self.build_ground()
        self.build_houses()
        self.build_shelter()
        self.build_city_wall()
        self.build_wells()
        self.build_props()
        self.build_outside()
        self.place_markers()
        self.place_dead()
        self.place_ways()
        self.create_parts()

    def build_ground(self):
        (west, east), (south, north) = self.city
        ground = Masonry(self.part("Solid_Ground"))
        for x in range(int(west), int(east), 20):
            for y in range(int(south), int(north), 37):
                ground.floor((x, x + 20), (y, y + 37), (-0.4, 0), "cobble")
        Masonry(self.part("Solid_Moor")).floor((east, self.outside[0][1]), self.outside[1], (-0.4, 0), "earth", [self.shaft])
        ash = Ornaments(self.part("Decor_AshDrifts"))
        for x, y, radius in ((-30, -3.2, 1.5), (-10, 3.3, 1.3), (3, -9, 2.0), (17, 6, 1.8), (9.5, 2.5, 1.4), (33, -3.0, 1.5), (45, 3.0, 1.6), (2, 26, 1.7), (12, 34, 1.6), (21.5, -17, 1.2), (30, -23.3, 1.4), (41, -23.6, 1.3), (52, -23.4, 1.4)):
            ash.turned((x, y, 0), [(radius, 0.004), (radius * 0.7, 0.05), (radius * 0.3, 0.10), (0.02, 0.12)], "plaster", 18)

    def blocks(self):
        return (
            ((-38, -27), (4, 18), 8.5, "plaster"), ((-27, -13), (14, 18), 9.5, "sandstone"), ((-13, -2), (4, 22), 8.0, "brick"),
            ((-2, 4), (14, 22), 9.0, "plaster"), ((7, 26), (14, 22), 8.5, "ochreplaster"), ((-14, -8), (22, 38), 8.0, "plaster"),
            ((-14, 24), (38, 44), 9.0, "brick"), ((18, 24), (22, 38), 8.0, "sandstone"),
            ((26, 38), (4, 16), 9.0, "brick"), ((38, 50), (4, 16), 8.0, "plaster"), ((50, 62), (4, 16), 6.5, "stone"),
            ((-38, -26), (-18, -4), 8.0, "brick"), ((-26, -14), (-18, -4), 9.5, "ochreplaster"), ((-14, -2), (-18, -4), 8.5, "plaster"),
            ((-2, 9), (-22, -14), 9.0, "sandstone"), ((9, 20), (-22, -14), 8.0, "plaster"), ((23, 26), (-22, -14), 8.0, "brick"),
            ((26, 38), (-22, -4), 8.5, "plaster"), ((38, 50), (-22, -4), 9.5, "brick"), ((50, 62), (-22, -4), 6.5, "stone"),
            ((17, 62), (-30, -25), 7.0, "brick"), ((17, 20), (-25, -22), 7.0, "brick"),
        )

    def build_houses(self):
        for number, (x, y, height, material) in enumerate(self.blocks(), 1):
            self.part(f"Solid_House_{number}").box(x, y, (0, height), material)
            if x[1] - x[0] > 5:
                self.part(f"Decor_HouseRoof_{number}").gable_roof(x, y, height, height + 0.32 * (y[1] - y[0]), "roof", material)
        fronts = (
            (4.0, 1, (-35.5, -31.0, -10.5, -5.0, 29.0, 34.5, 41.0, 46.5)), (-4.0, -1, (-35.0, -29.5, -23.0, -17.0, -11.0, -5.0, 29.0, 34.5, 41.0, 46.5)),
            (14.0, 1, (1.0, 10.0, 15.0, 21.0)), (-14.0, -1, (1.0, 6.0, 12.0, 17.5)), (38.0, 1, (-4.0, 2.0, 8.0, 14.0)),
        )
        for row, (y, inward, places) in enumerate(fronts, 1):
            windows, beams = self.part(f"Decor_Windows_{row}"), self.part(f"Decor_Doors_{row}")
            face = lambda deep: tuple(sorted((y, y - inward * deep)))
            for index, x in enumerate(places):
                beams.box((x - 0.62, x + 0.62), face(0.07), (0, 2.2), "darkgreywood")
                beams.box((x - 0.75, x + 0.75), face(0.12), (2.2, 2.36), "planks")
                if index % 3 != 2:
                    self.cross(beams, x, face)
                for aside in (-1.7, 1.7):
                    windows.box((x + aside - 0.42, x + aside + 0.42), face(0.04), (1.2, 2.2), "flame" if (index + row) % 5 == 0 and aside > 0 else "lead")
                    for board in (1.35, 1.75):
                        beams.box((x + aside - 0.56, x + aside + 0.56), face(0.09), (board, board + 0.16), "planks")
                    windows.box((x + aside - 0.40, x + aside + 0.40), face(0.04), (4.2, 5.4), "lead")
                beams.box((x - 2.5, x + 2.5), face(0.10), (3.3, 3.5), "planks")

    @staticmethod
    def cross(part, x, face):
        part.box((x - 0.07, x + 0.07), face(0.085), (0.75, 1.85), "blood")
        part.box((x - 0.35, x + 0.35), face(0.085), (1.30, 1.44), "blood")

    def build_shelter(self):
        (west, east), (south, north) = self.shelter
        height = self.shelter_height
        self.part("Solid_ShelterUpper").box((west, east), (4.0, north), (height, 9.5), "sandstone")
        self.part("Decor_ShelterRoof").gable_roof((west, east), (4.0, 18.0), 9.5, 14.0, "roof", "sandstone")
        walls = Masonry(self.part("Solid_ShelterFront"))
        walls.wall_along_x((west, east), (4.0, south), (0, height), "sandstone", [(*self.shelter_door, 0, 2.2)])
        room = self.part("Decor_ShelterRoom")
        room.box((west, east), (south, north), (0, 0.02), "planks")
        room.box((west, east), (north - 0.03, north), (0, height), "limewash")
        for x in ((west, west + 0.03), (east - 0.03, east)):
            room.box(x, (south, north), (0, height), "limewash")
        for x in (-23.5, -20.2, -16.9):
            room.box((x - 0.09, x + 0.09), (south, north), (height - 0.2, height), "planks")
        beds = self.part("Solid_ShelterBeds")
        for x in (-25.6, -23.4, -16.6, -14.4):
            beds.block((x, 12.6, 0), (1.0, 2.1, 0.40), "planks")
            beds.block((x, 12.6, 0.40), (0.94, 2.0, 0.10), "straw")
            beds.block((x, 12.2, 0.50), (0.98, 1.2, 0.05), "blanket")
        beds.block((-20.2, 13.3, 0), (1.6, 0.8, 0.80), "planks")
        for kind, x in (("bread", -20.45), ("sausage", -19.95)):
            self.serve(kind, (x, 13.15, 0.80))
        candles = Ornaments(self.part("Decor_ShelterCandles"))
        for x in (-20.7, -19.7):
            candles.turned((x, 13.3, 0.80), [(0.03, 0), (0.025, 0.18)], "limewash", 8)
            candles.turned((x, 13.3, 0.98), [(0.004, 0), (0.014, 0.025), (0.003, 0.07)], "flame", 8)
        sign = self.part("Decor_ShelterSign")
        sign.box((self.shelter_door[0] - 0.15, self.shelter_door[1] + 0.15), (3.88, 4.0), (2.2, 2.36), "planks")
        sign.box((-19.2, -18.5), (3.94, 4.0), (1.2, 2.1), "limewash")
        sign.box((-18.92, -18.78), (3.90, 3.94), (1.35, 1.95), "brass")
        sign.box((-19.08, -18.62), (3.90, 3.94), (1.62, 1.74), "brass")

    def build_city_wall(self):
        walls = Masonry(self.part("Solid_CityWall"))
        walls.wall_along_y(self.wall_x, self.outside[1], (0, self.wall_height), "stone", [(*self.lane, 0, self.lane_height), (*self.gate, 0, self.gate_height)])
        walls.wall_along_y((-38.6, -38.0), (-4.0, 4.0), (0, self.wall_height), "stone")
        towers = self.part("Solid_GateTowers")
        for y in ((-5.6, -2.6), (2.6, 5.6)):
            towers.box((62.8, 65.0), y, (0, 9.5), "stone")
            for step in range(3):
                towers.box((62.9 + step * 0.8, 63.3 + step * 0.8), y, (9.5, 10.1), "stone")
        west = self.part("Decor_WestGate")
        west.box((-38.0, -37.9), (-2.2, 2.2), (0, 4.4), "darkgreywood")
        for height in (0.8, 2.2, 3.6):
            west.box((-37.92, -37.86), (-2.2, 2.2), (height, height + 0.16), "iron")
        bars = self.part("Solid_GateBars")
        middle = sum(self.wall_x) / 2
        south, north = self.gate
        for step in range(13):
            y = south + 0.08 + step * (north - south - 0.16) / 12
            bars.box((middle - 0.04, middle + 0.04), (y - 0.04, y + 0.04), (0.02, self.gate_height), "iron")
        for height in (0.55, 1.60, 2.6, 3.6):
            bars.box((middle - 0.055, middle + 0.055), (south, north), (height - 0.05, height + 0.05), "iron")
        winch = Ornaments(self.part("Solid_Winch"))
        for y in (2.75, 3.65):
            winch.part.box((61.2, 61.9), (y - 0.06, y + 0.06), (0, 1.25), "planks")
        winch.part.tube(((61.55, 2.7, 1.05), (61.55, 3.7, 1.05)), 0.16, 12, "crate")
        winch.part.tube(((61.55, 2.55, 0.65), (61.55, 2.55, 1.45)), 0.035, 8, "iron")
        winch.part.tube(((61.15, 2.55, 1.05), (61.95, 2.55, 1.05)), 0.035, 8, "iron")

    def build_wells(self):
        for number, (x, y) in enumerate(self.wells, 1):
            well = Ornaments(self.part(f"Solid_Well_{number}"))
            well.turned((x, y, 0), [(1.25, 0), (1.25, 0.85), (0.95, 0.85), (0.95, 0.45), (0.02, 0.45)], "stone", 20)
            top = Ornaments(self.part(f"Decor_WellTop_{number}"))
            top.turned((x, y, 0), [(0.95, 0.62), (0.02, 0.63)], "water" if number == 2 else "limewash", 20)
            for side in (-1.1, 1.1):
                top.part.box((x + side - 0.07, x + side + 0.07), (y - 0.07, y + 0.07), (0.8, 2.5), "planks")
            top.part.tube(((x - 1.2, y, 2.2), (x + 1.2, y, 2.2)), 0.08, 10, "crate")
            top.part.tube(((x, y, 2.2), (x, y, 1.2)), 0.02, 6, "rope")
            top.turned((x, y, 0.95), [(0.13, 0), (0.17, 0.28)], "planks", 12)
            top.part.gable_roof((x - 1.3, x + 1.3), (y - 1.0, y + 1.0), 2.5, 3.2, "roof", "planks")
        x, y = self.wells[1]
        self.part("Decor_WellCover").box((x - 1.2, x + 1.2), (y - 1.2, y + 1.2), (0.86, 0.94), "darkgreywood")
        rest = self.part("Decor_WellCoverRest")
        rest.box((x - 1.2, x + 1.2), (y + 1.36, y + 1.44), (0, 2.0), "darkgreywood")

    def cart(self, x, y, load):
        cart = self.part("Solid_Carts")
        cart.box((x - 1.4, x + 1.4), (y - 0.75, y + 0.75), (0, 0.75), "planks")
        for side in (-0.75, 0.75):
            cart.box((x - 1.4, x + 1.4), (y + side - 0.04, y + side + 0.04), (0.75, 1.10), "planks")
        wheels = self.part("Decor_CartWheels")
        for along in (-0.8, 0.8):
            for side in (-0.90, 0.90):
                wheels.tube(((x + along, y + side - 0.05, 0.45), (x + along, y + side + 0.05, 0.45)), 0.45, 16, "darkgreywood")
        for along, material in load:
            cart.block((x + along, y, 0.75), (0.62, 0.9, 0.5), material)

    def build_props(self):
        self.cart(8.8, 34.2, ((-0.8, "ashstone"), (0.0, "ashstone")))
        self.cart(-28.0, -2.7, ((-0.7, "crate"), (0.6, "straw")))
        self.cart(20.0, 9.0, ((-0.6, "straw"),))
        chest = self.part("Decor_MercyCase")
        chest.block((9.6, 34.2, 0.75), (0.60, 0.42, 0.30), "mercy")
        chest.block((9.6, 34.2, 1.05), (0.64, 0.46, 0.05), "brass")
        self.part("Decor_SealedOrder").block((8.8, 33.7, 1.255), (0.24, 0.32, 0.012), "paper")
        barricade = self.part("Solid_Barricade")
        for low, high in ((-4.0, -1.3), (1.3, 4.0)):
            barricade.box((51.0, 51.6), (low, high), (0, 1.10), "crate")
            barricade.box((50.9, 51.0), (low, high), (0.3, 0.5), "planks")
            barricade.box((50.9, 51.0), (low, high), (0.8, 1.0), "planks")
        goods = self.part("Solid_StreetGoods")
        for x, y, size in ((-34.0, -3.2, 1.1), (-3.2, 3.3, 0.9), (24.8, 12.6, 1.2), (25.0, -12.8, 1.1), (40.0, -3.3, 1.0), (43.2, 3.3, 0.8), (57.0, 3.3, 0.9), (-6.8, 36.6, 1.1), (16.6, 23.6, 1.0)):
            goods.block((x, y, 0), (size, size, size), "crate")
        fires = Ornaments(self.part("Decor_Braziers"))
        for x, y in self.braziers:
            fires.turned((x, y, 0), [(0.05, 0), (0.05, 0.7), (0.26, 0.85), (0.32, 1.10), (0.27, 1.10), (0.20, 0.92), (0.01, 0.92)], "iron", 12)
            fires.turned((x, y, 0.95), [(0.22, 0), (0.15, 0.18), (0.02, 0.42)], "flame", 8)

    def build_outside(self):
        (west, east), (south, north) = self.outside
        rocks = self.part("Solid_MoorRocks")
        rocks.box((62.8, east), (north, north + 1.0), (0, 5.0), "tuff")
        rocks.box((62.8, east), (south - 1.0, south), (0, 5.0), "tuff")
        rocks.box((east, east + 1.0), (south, north), (0, 3.5), "tuff")
        for x, y, size in ((70, -12, 2.4), (74, 9, 2.0), (80, -8, 2.8), (84, 11, 2.2), (71, -26, 2.0), (82, -22, 3.0)):
            rocks.block((x, y, 0), (size, size * 0.8, size * 0.7), "tuff")
        self.part("Decor_MineRoad").box((62.8, east), (-1.8, 1.8), (0, 0.012), "cobble")
        post = self.part("Solid_MineSign")
        post.block((73.0, 2.8, 0), (0.16, 0.16, 2.3), "planks")
        post.box((72.3, 74.3), (2.66, 2.72), (1.6, 2.1), "planks")

        self.build_shaft()

    def build_shaft(self):
        (west, east), (south, north) = self.shaft
        depth = self.shaft_depth
        pit = self.part("Solid_Shaft")
        for x, y in (((west - 0.3, west), (south, north)), ((east, east + 0.3), (south, north)), ((west, east), (south - 0.3, south)), ((west, east), (north, north + 0.3))):
            pit.box(x, y, (-depth, -0.4), "tuff")
        pit.box((west, east), (south, north), (-depth - 0.3, -depth), "tuff")
        boards, width = self.part("Solid_ShaftBoards"), (north - south) / 8
        boards.box((west - 0.15, east + 0.15), (south - 0.15, north + 0.15), (-0.05, 0.01), "darkgreywood")
        for row in range(8):
            boards.box((west - 0.15, east + 0.15), (south + row * width + 0.02, south + (row + 1) * width - 0.02), (-0.03, 0.03), "darkgreywood" if row % 3 else "planks")
        broken = self.part("Decor_BrokenBoards")
        for row, (left, right) in enumerate(((0.5, 0.3), (0.3, 0.7), (0.8, 0.2), (0.4, 0.5), (0.2, 0.4), (0.6, 0.6), (0.3, 0.3), (0.7, 0.5))):
            y = south + row * width + 0.02, south + (row + 1) * width - 0.02
            broken.box((west - 0.15, west + left), y, (-0.03, 0.03), "darkgreywood")
            broken.box((east - right, east + 0.15), y, (-0.03, 0.03), "darkgreywood")
        frame = self.part("Solid_ShaftWindlass")
        for y in (south + 0.2, north - 0.2):
            frame.box((east + 0.5, east + 0.66), (y - 0.08, y + 0.08), (0, 1.9), "planks")
        frame.tube(((east + 0.58, south, 1.7), (east + 0.58, north, 1.7)), 0.10, 10, "crate")

    def place_markers(self):
        self.marker("Koobah", (-32.9, 0.5, 0), 90)
        self.marker("KoobahDoor", (-31.0, 3.5, 0), 0)
        self.marker("Gunnar", (81.0, 0.2, 0), 90)
        self.marker("KoobahDoomed", (79.0, 0.2, 0), -90)
        self.marker("Shaft", (75.0, -6.0, 0))
        self.marker("ShaftEdge", (75.0, -2.6, 0), 180)
        self.marker("Start_Player", (-35.0, 0.0, 0), -90)
        self.marker("WellMan", (14.4, 1.0, 0), 80)
        self.marker("Host", (-20.2, 11.6, 0), 180)
        self.marker("Rescue", (-20.2, 9.4, 0), 0)
        for number, (x, y, heading) in enumerate(((-24.4, 9.0, -120), (-16.0, 9.6, 130), (-15.0, 6.6, 60)), 1):
            self.marker(f"Survivor_{number}", (x, y, 0), heading)
        for number, (x, y, heading) in enumerate(((56.6, 0.0, 90), (53.4, -2.2, 90), (53.4, 2.2, 90), (59.6, -2.2, 90), (59.4, 2.0, 90)), 1):
            self.marker(f"GateGuard_{number}", (x, y, 0), heading)
        for number, (x, y, heading) in enumerate(((2.0, 27.0, 160), (8.6, 27.2, 200), (6.0, 34.6, 170)), 1):
            self.marker(f"Poisoner_{number}", (x, y, 0), heading)
        self.marker("Inquisitor", (3.0, 30.6, 0), -105)
        for number, (x, y, heading) in enumerate(((22.0, 3.0, 90), (22.4, -2.6, 90)), 1):
            self.marker(f"Purge_{number}", (x, y, 0), heading)
        self.marker("GateBars", (62.4, 0.0, 0))
        self.marker("Winch", (61.45, 2.55, 1.1))
        self.marker("SealedOrder", (8.8, 33.6, 1.3))
        self.marker("MercyCase", (9.6, 34.0, 1.1))
        self.marker("SecondWell", (5.0, 30.0, 1.0))
        self.marker("LaneMouth", (21.5, -15.0, 0))
        for number, (x, y) in enumerate(self.braziers, 1):
            self.marker(f"Light_{number}", (x, y, 1.7))
        self.marker("Light_Shelter", (-20.2, 11.0, 2.2))

    def place_dead(self):
        statues = (
            (-24.0, 1.4, 100), (-12.0, -1.6, -70), (-6.0, 1.8, 170), (4.0, 5.0, -120), (8.2, -3.6, -30), (17.0, -7.0, 40), (30.0, -1.4, 90), (39.0, 1.6, 70), (-3.0, 33.0, -90), (21.4, -20.0, 0), (35.0, -23.0, 90), (47.0, -24.0, 80),
        )
        bodies = (
            (-31.0, -1.6, 40), (-21.5, -2.8, 95), (-16.0, 2.0, 200), (-8.4, 0.4, 310), (0.6, -5.0, 20), (2.6, 9.0, 130), (9.0, 9.4, 260), (14.6, -10.4, 75), (18.4, 3.4, 330), (28.0, 2.2, 100), (33.4, 0.6, 15), (44.6, -1.8, 280), (6.4, 18.0, 175), (0.0, 36.0, 60),
        )
        dogs = (-18.4, -0.6, 60), (5.4, 1.6, 200), (37.0, -2.4, 120), (13.0, 25.4, 30)
        for name, places in (("Statue", statues), ("Dead", bodies), ("DeadDog", dogs)):
            for number, (x, y, heading) in enumerate(places, 1):
                self.marker(f"{name}_{number}", (x, y, 0), heading)

    def place_ways(self):
        west = [(float(x), y) for x in range(-34, 0, 6) for y in (-1.5, 1.5)]
        shelter = [(-20.2, 2.4), (-20.2, 6.0), (-20.2, 9.6), (-24.0, 7.0), (-16.6, 7.4)]
        square = [(0.5, y) for y in (-9.0, 0.0, 9.0)] + [(x, y) for x in (6.0, 12.0, 18.0, 23.5) for y in (-11.0, -5.0, 4.6, 11.0)] + [(8.6, 0.0), (16.0, 0.0), (24.0, 0.0)]
        yard = [(5.5, 13.0), (5.5, 18.0), (5.5, 23.5), (-1.0, 26.0), (-1.0, 31.0), (3.0, 35.5), (11.8, 27.0), (12.5, 31.5), (11.8, 36.4), (6.4, 32.8), (8.4, 30.0)]
        east = [(float(x), y) for x in (28, 34, 40, 46) for y in (-1.5, 1.5)] + [(49.5, 0.0), (52.8, 0.0), (55.5, -2.6), (55.5, 2.6), (58.0, 0.0), (60.6, 0.0), (60.4, 2.4)]
        lane = [(21.5, -12.5), (21.5, -18.0), (21.5, -23.5)] + [(float(x), -23.5) for x in range(27, 62, 6)] + [(62.4, -23.5), (66.0, -23.5), (67.0, -14.0), (67.5, -7.0)]
        moor = [(64.0, 0.0), (68.0, 0.0), (74.0, 0.0), (80.0, 0.0), (86.0, 0.0), (76.0, -14.0), (72.2, -9.0), (72.2, -3.4), (78.2, -3.4), (78.2, -9.4)]
        for index, (x, y) in enumerate((*west, *shelter, *square, *yard, *east, *lane, *moor), 1):
            self.marker(f"Way_{index}", (x, y, 0))


if __name__ == "__main__":
    builder = GreyCapitalBuilder()
    builder.build()
    builder.save()
