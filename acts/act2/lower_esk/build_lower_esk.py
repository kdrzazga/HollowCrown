import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = str(folder), str(folder.parents[2])

from chancery import Chancery
from game.modelling.level_builder import LevelBuilder
from game.modelling.masonry import Masonry
from hay_yard import HayYard
from moor import MoorWreck
from old_tunnel import OldTunnel
from open_house import OpenHouse
from trap_fittings import TrapFittings


class LowerEskBuilder(LevelBuilder):
    def __init__(self):
        super().__init__(folder, "LowerEsk")
        self.deep = -1.0
        self.street = -4.0, 4.0
        self.town = 1.0, 92.0
        self.gate = -2.6, 2.6
        self.wall_height, self.gate_height = 7.0, 4.6
        self.square = (44.0, 66.0), (-14.0, 14.0)
        self.ruin = -280.0, 0.0
        self.crypt_house = (82.5, 92.5), (-14.0, -6.0)
        self.crypt_stairs = (91.0, 83.2), (-13.4, -11.8)
        self.crypt_steps = 26
        self.crypt_floor = -5.5
        self.catacombs = (70.0, 92.5), (-23.0, -11.2)
        self.biers, self.bier_y = (76.0, 80.0, 84.0, 88.0), -21.2
        self.chancery = Chancery(self.part, self.marker)
        self.wreck = MoorWreck(self.part, self.marker)
        self.yard = HayYard(self.part, self.marker)
        self.tunnel = OldTunnel(self.part, self.marker, self.crypt_floor)
        self.trap = TrapFittings(self.part, self.marker, self.crypt_floor)
        self.north_houses = (
            (2.0, 9.0, 6.5), (11.5, 7.0, 8.0), (19.5, 10.0, 6.0), (30.5, 6.5, 7.5), (38.0, 5.5, 6.0),
            (67.0, 8.0, 7.0),
        )
        self.south_houses = (
            (2.0, 7.5, 7.0), (10.5, 9.0, 6.0), (21.0, 8.0, 8.0), (30.0, 13.0, 6.5),
            (67.0, 6.0, 6.0), (74.0, 8.0, 7.5),
        )

        self.open_houses = {
            3: self.open_house(3, ("bread", "sausage", "chicken", "bread", "bread", "sausage", "chicken")),
            6: self.open_house(6, ("chicken", "bread", "sausage", "sausage", "chicken", "bread", "bread")),
        }

    def open_house(self, number, meal):
        x, width, height = self.north_houses[number - 1]
        return OpenHouse(number, (x, x + width), self.street[1] + 0.5, 22.0, height, self.facade(number), meal)

    def facade(self, number):
        return "ochreplaster" if number % 3 else "sandstone"

    def build(self):
        self.build_ground()
        self.build_city_wall()
        self.build_houses()
        self.build_square()
        self.chancery.build()
        self.wreck.build()
        self.yard.build()
        self.build_catacomb_door()
        self.build_forge()
        self.build_catacombs()
        self.tunnel.build()
        self.trap.build()
        self.build_ruin()
        self.build_lanterns()
        self.place_markers()
        self.create_parts()

    def build_ground(self):
        floor = Masonry(self.part("Solid_Ground_Approach"))
        floor.floor((-40, 0), (-24, 24), (self.deep, 0), "earth")
        self.part("Decor_Road").box((-40, 0), (-2.4, 2.4), (0, 0.015), "cobble")
        for number, x in enumerate(((0, 30), (30, 60), (60, 94)), 1):
            holes = [(self.crypt_stairs[0][::-1], self.crypt_stairs[1])] if number == 3 else []
            Masonry(self.part(f"Solid_Ground_Town_{number}")).floor(x, (-24, 24), (self.deep, 0), "cobble", holes)
        Masonry(self.part("Solid_Ground_Ruin")).floor((self.ruin[0] - 20, self.ruin[0] + 20), (-16, 16), (self.deep, 0), "moss")

    def build_city_wall(self):
        wall = Masonry(self.part("Solid_CityWall"))
        wall.wall_along_y((0, 1.2), (-24, 24), (0, self.wall_height), "sandstone", [(self.gate[0], self.gate[1], 0, self.gate_height)])
        towers = self.part("Solid_GateTowers")
        for y in (self.gate[0] - 1.6, self.gate[1] + 1.6):
            towers.block((0.6, y, 0), (3.2, 2.6, self.wall_height + 2.5), "sandstone")
        edges = self.part("Solid_TownEdge")
        edges.box((1.2, self.yard.x[0]), (24, 24.6), (0, self.wall_height), "sandstone")
        edges.box((1.2, 94), (-24.6, -24), (0, self.wall_height), "sandstone")
        edges.box((94, 94.6), (-24, self.yard.y[1]), (0, self.wall_height), "sandstone")
        moor = self.part("Solid_ApproachEdge")
        moor.box((-40.6, -40), (-24, 24), (0, 3.0), "sandstone")
        moor.box((-40, 0), (24, 24.6), (0, 3.0), "sandstone")
        moor.box((-40, 0), (-24.6, -24), (0, 3.0), "sandstone")

    def build_houses(self):
        for number, (x, width, height) in enumerate(self.north_houses, 1):
            self.house(f"North_{number}", (x, x + width), (self.street[1] + 0.5, 22.0), height, number, self.open_houses.get(number))
        for number, (x, width, height) in enumerate(self.south_houses, 1):
            self.house(f"South_{number}", (x, x + width), (-22.0, self.street[0] - 0.5), height, number)

    def house(self, name, x, y, height, number, opened=None):
        if opened:
            opened.build(self.part)
            self.marker(f"HouseLight_{number}", opened.lamp())
            for kind, place in opened.servings():
                self.serve(kind, place, number)
        else:
            self.part(f"Solid_House_{name}").box(x, y, (0, height), self.facade(number))
        front = y[0] if y[0] > 0 else y[1]
        outward = -1 if y[0] > 0 else 1
        middle = (x[0] + x[1]) / 2
        details = self.part(f"Decor_House_{name}")
        if not opened:
            details.box((middle - 0.6, middle + 0.6), tuple(sorted((front, front + outward * 0.08))), (0, 2.2), "darkgreywood")
        for offset in (-1.8, 1.8):
            if x[0] + 1 < middle + offset < x[1] - 1:
                details.box((middle + offset - 0.45, middle + offset + 0.45), tuple(sorted((front, front + outward * 0.06))), (3.0, 4.1), "iron")
        details.gable_roof(x, y, height, height + 2.6, "roof", "ochreplaster")

    def build_square(self):
        (west, east), (south, north) = self.square
        well = self.part("Solid_Well")
        middle = (west + east) / 2
        for x, y, size in ((middle, 1.3, (2.8, 0.3, 0.9)), (middle, -1.3, (2.8, 0.3, 0.9)), (middle - 1.25, 0, (0.3, 2.3, 0.9)), (middle + 1.25, 0, (0.3, 2.3, 0.9))):
            well.block((x, y, 0), size, "stone")
        for x in (middle - 1.2, middle + 1.2):
            well.block((x, 0, 0.9), (0.2, 0.2, 1.8), "darkgreywood")
        well.block((middle, 0, 2.7), (2.6, 0.24, 0.2), "darkgreywood")
        stalls = self.part("Solid_Stalls")
        for x, y in ((west + 3, north - 3), (west + 8, north - 3), (east - 4, south + 3), (east - 9, south + 3)):
            stalls.block((x, y, 0), (2.6, 1.4, 0.95), "planks")
            for dx in (-1.2, 1.2):
                stalls.block((x + dx, y, 0.95), (0.12, 0.12, 1.4), "greywood")
            stalls.block((x, y, 2.35), (2.9, 1.7, 0.08), "darkgreywood")
        sign = self.part("Decor_TavernSign")
        sign.block((70.0, self.street[1] - 0.3, 3.4), (0.1, 1.6, 0.1), "iron")
        sign.block((70.0, self.street[1] - 0.5, 2.5), (0.08, 1.0, 0.8), "darkgreywood")

    def build_catacomb_door(self):
        (west, east), (south, north) = self.crypt_house
        wall, height = 0.3, 3.4
        house = Masonry(self.part("Solid_CatacombHouse"))
        house.wall_along_x((west, east), (north - wall, north), (0, height), "sandstone", [(88.2, 89.8, 0, 2.4)])
        house.wall_along_x((west, east), (south, south + wall), (0, height), "sandstone")
        house.wall_along_y((west, west + wall), (south + wall, north - wall), (0, height), "sandstone")
        house.wall_along_y((east - wall, east), (south + wall, north - wall), (0, height), "sandstone")
        self.part("Solid_CatacombCeiling").box((west, east), (south, north), (height - 0.2, height), "darkgreywood")
        self.part("Decor_CatacombRoof").gable_roof((west, east), (south, north), height, height + 1.8, "roof", "sandstone")
        self.part("Decor_CatacombDoor").box((89.8, 89.88), (-6.0 + 0.02, -4.5), (0, 2.4), "iron")
        rails = Masonry(self.part("Solid_CatacombRails"))
        (top, bottom), side = self.crypt_stairs
        rails.rail_along_x((bottom, (bottom + top) / 2), side[1] + 0.05, 0)
        rails.rail_along_y(bottom - 0.05, side, 0)

    def build_catacombs(self):
        (west, east), (south, north) = self.catacombs
        floor, ceiling = self.crypt_floor, self.deep
        Masonry(self.part("Solid_CatacombFloor")).floor((west, east), (south, north), (floor - 0.6, floor), "tuff")
        walls = Masonry(self.part("Solid_CatacombWalls"))
        walls.wall_along_x((west - 0.4, east + 0.4), (north, north + 0.4), (floor, ceiling), "tuff")
        walls.wall_along_x((west - 0.4, east + 0.4), (south - 0.4, south), (floor, ceiling), "tuff")
        walls.wall_along_y((west - 0.4, west), (south, north), (floor, ceiling), "tuff", [self.tunnel.gap])
        walls.wall_along_y((east, east + 0.4), (south, north), (floor, ceiling), "tuff")
        (top, bottom), side = self.crypt_stairs
        self.part("Solid_CatacombStairs").stairs((top, 0), -1, side, self.crypt_steps, (top - bottom) / self.crypt_steps, floor / self.crypt_steps, floor, "tuff")
        pillars = self.part("Solid_CatacombPillars")
        for x in range(74, 91, 4):
            for y in (-15.6, -19.2):
                pillars.block((x, y, floor), (0.7, 0.7, ceiling - floor), "tuff")
        niches = self.part("Decor_CatacombNiches")
        for x in range(71, 92, 2):
            for level in (0.4, 1.3, 2.2, 3.1):
                niches.box((x + 0.15, x + 1.65), (south, south + 0.05), (floor + level, floor + level + 0.6), "iron")
                niches.block((x + 0.9, south + 0.25, floor + level), (1.2, 0.35, 0.12), "bone")
        for y in (-22, -20, -16, -14):
            for level in (0.6, 1.6, 2.6):
                niches.box((west, west + 0.05), (y + 0.15, y + 1.65), (floor + level, floor + level + 0.6), "iron")
                niches.block((west + 0.25, y + 0.9, floor + level), (0.35, 1.2, 0.1), "bone")
        biers = self.part("Solid_CatacombBiers")
        for x in self.biers:
            biers.block((x, self.bier_y, floor), (2.0, 0.9, 0.8), "tuff")
            biers.block((x, self.bier_y, floor + 0.8), (2.2, 1.1, 0.12), "limewash")
        heaps = self.part("Decor_CatacombHeaps")
        for x, y, size in ((72.0, -12.2, (1.6, 0.8, 0.25)), (71.2, -22.0, (1.1, 1.4, 0.2)), (91.4, -22.2, (1.4, 1.0, 0.18))):
            heaps.block((x, y, floor), size, "blanket")
        heaps.block((73.4, -13.6, floor), (0.5, 0.5, 0.5), "crate")
        heaps.block((90.2, -14.6, floor), (0.4, 0.4, 0.04), "limewash")

    def build_forge(self):
        forge = self.part("Solid_Forge")
        forge.box((45.6, 50.4), (-14.0, -13.7), (0, 3.0), "brick")
        for x in (45.7, 50.3):
            forge.block((x, -10.4, 0), (0.18, 0.18, 2.8), "darkgreywood")
        forge.box((45.4, 50.6), (-14.0, -10.2), (2.8, 2.95), "planks")
        forge.block((49.4, -12.9, 0), (1.4, 1.2, 0.85), "brick")
        forge.block((47.2, -11.6, 0), (0.35, 0.35, 0.55), "darkgreywood")
        forge.block((47.2, -11.6, 0.55), (0.7, 0.26, 0.24), "iron")
        tools = self.part("Decor_ForgeTools")
        tools.block((49.4, -12.9, 0.85), (0.9, 0.7, 0.08), "flame")
        for dx in (-1.2, -0.7, -0.2):
            tools.block((47.6 + dx, -13.6, 1.3), (0.05, 0.1, 0.7), "iron")
        tools.block((46.4, -12.6, 0), (0.8, 0.5, 0.75), "crate")
        tools.block((46.4, -12.6, 0.75), (0.6, 0.3, 0.06), "lead")

    def build_ruin(self):
        x, y = self.ruin
        ruin = Masonry(self.part("Solid_RuinWalls"))
        ruin.wall_along_x((x - 14, x + 14), (y + 8, y + 8.8), (0, 6.0), "ashstone", [(x - 6, x - 2, 0, 4.2), (x + 4, x + 7, 2.0, 6.0)])
        ruin.wall_along_y((x - 14.8, x - 14), (y - 6, y + 8.8), (0, 4.5), "ashstone", [(y - 1, y + 4, 2.5, 4.5)])
        ruin.wall_along_y((x + 14, x + 14.8), (y - 3, y + 8.8), (0, 5.2), "ashstone")
        beams = self.part("Decor_RuinBeams")
        for start, end in (((x - 9, y + 8.4, 5.4), (x - 4, y + 3, 0.2)), ((x + 2, y + 8.4, 5.8), (x + 6, y + 4, 0.3)), ((x - 13, y + 2, 4.0), (x - 9, y + 6, 0.2))):
            beams.tube((start, end), 0.18, 6, "darkgreywood")
        rubble = self.part("Solid_RuinRubble")
        for dx, dy, size in ((-8, 5, (2.2, 1.4, 0.8)), (5, 6, (1.6, 1.8, 0.6)), (-11, -3, (1.4, 1.0, 0.5)), (9, -2, (1.8, 1.2, 0.7))):
            rubble.block((x + dx, y + dy, 0), size, "ashstone")

    def ruin_flames(self):
        x, y = self.ruin
        return ((x - 8, y + 6.2), (x - 3.5, y + 3.4), (x + 5.5, y + 4.8), (x - 12.5, y + 3.0), (x + 9.5, y + 6.6), (x - 0.5, y + 7.4))

    def build_lanterns(self):
        for number, x in enumerate((8, 22, 36, 50, 60, 74, 91), 1):
            y = self.street[1] + 0.3 if number % 2 else self.street[0] - 0.3
            post = self.part(f"Decor_Lamp_{number}")
            post.block((x, y, 0), (0.14, 0.14, 3.0), "iron")
            post.block((x, y, 3.0), (0.3, 0.3, 0.35), "brass")
            self.marker(f"Light_Street_{number}", (x, y, 2.9))
        self.marker("Light_Gate", (2.4, 0, 3.8))
        self.marker("Light_Forge", (49.4, -12.9, 1.4))
        self.marker("Light_CryptHouse", (87.5, -9.5, 2.6))
        for number, (x, y) in enumerate(((88.0, -17.4), (80.0, -17.4), (72.5, -17.4), (84.0, -21.6)), 1):
            self.marker(f"Light_Crypt_{number}", (x, y, self.crypt_floor + 2.6))
        x, y = self.ruin
        for number, (dx, dy) in enumerate(((-6, 5), (6, 5)), 1):
            self.marker(f"Light_Ruin_{number}", (x + dx, y + dy, 1.2))

    def place_markers(self):
        x, y = self.ruin
        self.chancery.place_markers()
        self.wreck.place_markers()
        self.yard.place_markers()
        self.tunnel.place_markers()
        self.trap.place_markers()
        self.marker("GateGunnar", (-3.4, -1.1, 0), -90)
        self.marker("GateMara", (-5.6, 1.3, 0), -90)
        self.marker("Start_Player", (-26.0, 0.0, 0), -90)
        self.marker("ArrivalEnd", (20.0, 0.0, 0))
        self.marker("Ilsen", (87.0, -5.1, 0), 0)
        for number, (post_x, post_y) in enumerate(((89.0, -7.6), (89.0, -9.6)), 1):
            self.marker(f"Carrier_{number}", (post_x, post_y, 0), 180)
        self.marker("Tessaly", (72.5, 3.8, 0), 160)
        self.marker("Oduvar", (48.2, -10.9, 0), 10)
        self.marker("CatacombEntry", (87.0, -15.0, self.crypt_floor))
        for number, bier in enumerate(self.biers, 1):
            self.marker(f"FreshDead_{number}", (bier - 0.8, self.bier_y, self.crypt_floor + 0.92), -90)
        for number, (body_x, body_y, heading) in enumerate(((72.4, -14.2, 10), (71.6, -20.4, 200), (90.6, -16.8, 95)), 5):
            self.marker(f"FreshDead_{number}", (body_x, body_y, self.crypt_floor), heading)
        self.marker("Gunnar", (x - 1.8, y + 0.4, 0), -70)
        self.marker("Mara", (x + 1.6, y - 0.2, 0), 110)
        for number, place in enumerate(self.ruin_flames(), 1):
            self.marker(f"RuinFlame_{number}", (*place, 0.3))
        for number, (fx, fy, heading) in enumerate(((14.0, 2.6, 180), (26.0, -3.0, 30), (48.0, 8.0, 200), (52.0, -2.6, 90), (61.0, 5.0, -120), (70.0, 2.8, 160), (80.0, -2.4, 10)), 1):
            self.marker(f"Folk_{number}", (fx, fy, 0), heading)
        for index, place in enumerate(self.ways(), 1):
            self.marker(f"Way_{index}", place)
        for index, place in enumerate(self.promenade(), 1):
            self.marker(f"Stroll_{index}", place)

    def promenade(self):
        street = [(float(x), y, 0) for x in range(7, 92, 8) for y in (-2.4, 2.4)]
        square = [(x, y, 0) for x, y in ((47.0, 6.0), (47.0, -6.5), (63.0, 6.5), (63.0, -6.5), (47.5, 9.0), (53.0, 9.0), (57.5, -9.0), (62.5, -9.0), (55.0, 6.5), (55.0, -6.0))]
        return street + square + [(2.8, 0.0, 0), (-4.0, -1.2, 0), (-10.0, 1.4, 0)]

    def stair_way(self, step):
        (top, bottom), (south, north) = self.crypt_stairs
        run, rise = (top - bottom) / self.crypt_steps, self.crypt_floor / self.crypt_steps
        return top - (step + 0.5) * run, (south + north) / 2, (step + 1) * rise

    def ways(self):
        street = [(-30.0, 0.0, 0), (-12.0, 0.0, 0), (-2.0, 0.0, 0), (4.0, 0.0, 0)]
        street += [(float(x), 0.0, 0) for x in range(14, 92, 10)]
        (west, east), (south, north) = self.square
        street += [(west + 4, north - 7, 0), (west + 4, south + 7, 0), (east - 4, north - 7, 0), (east - 4, south + 7, 0)]
        crypt_house = [(89.0, -2.0, 0), (89.0, -7.4, 0), (89.0, -9.8, 0), (91.6, -10.4, 0), (91.4, -12.6, 0)]
        crypt_house += [self.stair_way(step) for step in (2, 7, 12, 17, 22)]
        floor = self.crypt_floor
        hall = [(82.9, -12.6, floor), (72.6, -17.4, floor), (72.6, -14.4, floor)]
        hall += [(x, y, floor) for x in (76.0, 80.0, 84.0, 88.0) for y in (-14.3, -17.4, -20.1)]
        houses = [way for house in self.open_houses.values() for way in house.ways()]
        return street + houses + crypt_house + hall + self.chancery.ways() + self.wreck.ways() + self.yard.ways()


if __name__ == "__main__":
    builder = LowerEskBuilder()
    builder.build()
    builder.save()
