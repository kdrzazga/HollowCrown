import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = str(folder), str(folder.parents[2])

from abbey_church import AbbeyChurch
from cloister import Cloister
from game.modelling.level_builder import LevelBuilder
from game.modelling.masonry import Masonry


class AbbeyBuilder(LevelBuilder):
    def __init__(self):
        super().__init__(folder, "RavenmoorAbbey")
        self.deep = -3.8, 0
        self.church = AbbeyChurch(self.part)
        self.cloister = Cloister(self.part)
        self.drain = (-13, -8), self.church.tunnel_y

    def build(self):
        self.build_ground()
        self.build_drain()
        self.build_moor_edge()
        self.build_abbey_wall()
        self.church.build()
        self.cloister.build()
        self.build_graveyard()
        self.build_cargo()
        self.build_moor()
        self.serve_food()
        self.build_lanterns()
        self.place_markers()
        self.create_parts()

    def build_ground(self):
        tunnel = self.church.tunnel_y
        for name, x, y, material, holes in (
            ("MoorNorth_1", (-44, -22), (14, 52), "moss", []),
            ("MoorNorth_2", (-22, 0), (14, 52), "moss", [self.drain, ((-8, 0), tunnel)]),
            ("MoorSouth_1", (-44, -22), (-24, 14), "moss", []),
            ("MoorSouth_2", (-22, 0), (-24, 14), "moss", []),
            ("MoorEast_1", (0, 22), (-24, -12), "moss", []),
            ("MoorEast_2", (22, 50), (-24, -12), "moss", []),
            ("Forecourt_1", (0, 22), (-12, 8), "cobble", []),
            ("Forecourt_2", (0, 22), (8, 28), "cobble", []),
            ("Forecourt_3", (0, 20), (28, 52), "earth", [((0, 20), tunnel)]),
            ("KitchenYard", (22, 50), (-12, -6), "earth", []),
            ("Orchard", (20, 56), (44, 52), "moss", []),
            ("BehindChurch", (56, 60), (28, 44), "earth", [((56, 59.5), self.church.cell_y)]),
        ):
            Masonry(self.part(f"Solid_Ground_{name}")).floor(x, y, self.deep, material, holes)
        self.part("Solid_CellLid").box((56, 59.5), self.church.cell_y, (-0.3, 0), "earth")
        self.part("Decor_Path").box((-44, 0), (18.6, 21.4), (0, 0.015), "earth")

    def build_drain(self):
        (west, east), y = self.drain
        crypt = self.church.crypt
        self.part("Solid_DrainStairs").stairs((west, 0), 1, y, 16, (east - west) / 16, -0.2, crypt - 0.2, "stone")
        edge = Masonry(self.part("Solid_DrainEdge"))
        for near, far in ((y[0] - 0.3, y[0]), (y[1], y[1] + 0.3)):
            edge.wall_along_x((west, east + 0.3), (near, far), (0, 0.7), "stone")
        edge.wall_along_y((east, east + 0.3), y, (0, 0.7), "stone")
        for number, (x, cover) in enumerate((((-8, 0), "moss"), ((0, 10), "earth"), ((10, 20), "earth"), ((20, 34), None)), 1):
            tunnel = self.part(f"Solid_Drain_{number}")
            tunnel.box(x, y, (crypt - 0.6, crypt), "stone")
            if cover:
                tunnel.box(x, y, (-0.9, 0), cover)

    def build_moor_edge(self):
        for name, x, y in (
            ("West_1", (-44.6, -44), (-24, 14)), ("West_2", (-44.6, -44), (14, 52)), ("North_1", (-44, -22), (52, 52.6)), ("North_2", (-22, 0), (52, 52.6)),
            ("South_1", (-44, -22), (-24.6, -24)), ("South_2", (-22, 0), (-24.6, -24)), ("South_3", (0, 22), (-24.6, -24)), ("South_4", (22, 50), (-24.6, -24)), ("East", (50, 50.6), (-24, -12)),
        ):
            edge = self.part(f"Solid_MoorEdge_{name}")
            edge.box(x, y, (0, 3.0), "stone")
            along_x = x[1] - x[0] > 1
            start, end = x if along_x else y
            count = int((end - start) / 5)
            for step in range(count):
                middle = start + (step + 0.5) * (end - start) / count
                center = (middle, sum(y) / 2) if along_x else (sum(x) / 2, middle)
                width, depth = (2.6, 0.6) if along_x else (0.6, 2.6)
                edge.block((*center, 3.0), (width, depth, 0.5 + 0.7 * (step % 3)), "stone")

    def build_abbey_wall(self):
        high = 0, 4.5
        Masonry(self.part("Solid_AbbeyWallWest_1")).wall_along_y((0, 0.8), (-12, 18), high, "stone")
        Masonry(self.part("Solid_AbbeyWallWest_2")).wall_along_y((0, 0.8), (22, 52.8), high, "stone")
        gate = self.part("Solid_Gatehouse")
        gate.box((0, 0.8), (18, 22), (3.4, 4.5), "stone")
        for y in (16.6, 23.4):
            gate.block((0.4, y, 0), (2.8, 2.8, 6.6), "stone")
            gate.block((0.4, y, 6.6), (3.2, 3.2, 0.5), "stone")
        for number, x in enumerate(((0.8, 20), (20, 38), (38, 56.6)), 1):
            Masonry(self.part(f"Solid_AbbeyWallNorth_{number}")).wall_along_x(x, (52, 52.8), high, "stone")
        Masonry(self.part("Solid_AbbeyWallEast")).wall_along_y((56, 56.6), (44, 52), high, "stone")
        Masonry(self.part("Solid_AbbeyWallSouth_1")).wall_along_x((0.8, 22), (-12, -11.2), high, "stone")
        Masonry(self.part("Solid_AbbeyWallSouth_2")).wall_along_x((22, 50), (-12, -11.2), high, "stone", [(33, 36, 1.0, 4.5)])
        Masonry(self.part("Solid_AbbeyWallYard")).wall_along_y((50, 50.6), (-12, -6), high, "stone")
        rubble = self.part("Solid_Breach")
        for step in range(5):
            near, far = -14.5 + step * 0.5, -14.0 + step * 0.5
            rubble.box((33, 36), (near, far), (0, 0.2 * (step + 1)), "stone")
            rubble.box((33, 36), (-23.2 - far, -23.2 - near), (0, 0.2 * (step + 1)), "stone")
        for x, y, size in ((32.3, -13.3, 1.1), (36.8, -13.0, 1.3), (32.2, -10.3, 0.9), (36.9, -10.6, 1.0)):
            rubble.block((x, y, 0), (size, size, size * 0.8), "stone")

    def build_graveyard(self):
        graves, mounds = self.part("Solid_Graves"), self.part("Decor_Mounds")
        for row, y in enumerate((39.5, 43.0, 46.5)):
            for column, x in enumerate((4.0, 7.0, 10.0, 13.0)):
                height = 0.8 + 0.12 * ((row * 3 + column) % 4)
                graves.block((x, y, 0), (0.75, 0.18, height), "stone")
                mounds.block((x, y - 1.1, 0), (0.8, 1.8, 0.12), "earth")
                if (row + column) % 3 == 0:
                    graves.block((x, y, height), (0.20, 0.18, 0.45), "stone")
                    graves.block((x, y, height + 0.16), (0.60, 0.18, 0.14), "stone")

    def build_cargo(self):
        yard = self.part("Solid_ForecourtCargo")
        for x, y, size in ((3.0, 12.6, 1.3), (4.4, 12.4, 1.1), (3.4, 27.0, 1.2), (19.0, 2.0, 1.3), (18.8, 24.6, 1.2)):
            yard.block((x, y, 0), (size, size, size), "crate")
        yard.box((8.0, 13.0), (-9.0, -6.0), (0, 1.1), "straw")
        kitchen = self.part("Solid_KitchenCargo")
        for x, y, size in ((24.0, -10.2, 1.2), (25.3, -10.3, 1.0), (45.0, -7.6, 1.3), (46.4, -7.5, 1.1), (41.0, -10.4, 1.2)):
            kitchen.block((x, y, 0), (size, size, size), "crate")

    def build_moor(self):
        orchard = self.part("Solid_Orchard")
        for x, y in ((34.6, 48.4), (38, 50.0), (44, 48.2), (49, 50.0), (53, 47.6)):
            orchard.tube(((x, y, 0), (x + 0.1, y, 1.6), (x + 0.3, y + 0.1, 2.8)), 0.16, 8, "greywood")
            for dx, dy in ((0.9, 0.3), (-0.7, 0.5), (0.2, -0.9)):
                orchard.tube(((x + 0.2, y, 2.3), (x + 0.2 + dx, y + dy, 3.4)), 0.07, 6, "greywood")
        rocks = self.part("Solid_MoorRocks")
        for x, y, size in ((-30, 34, 2.2), (-27.8, 33.2, 1.3), (-17, 6, 1.9), (-34, 4, 2.4), (-9, -8, 2.0), (10, -19, 1.8), (22, -16.4, 1.5), (-20, 44, 2.0), (-38, -12, 2.1), (41, -20, 1.7)):
            rocks.block((x, y, 0), (size, size * 0.8, size * 0.6), "stone")

    def serve_food(self):
        for kind, place in (("bread", (25.0, -3.4, 0.80)), ("sausage", (32.4, 1.2, 0.80)), ("chicken", (33.4, -3.3, 0.80)), ("bread", (57.0, 24.0, 1.02))):
            self.serve(kind, place)

    def build_lanterns(self):
        posts, lamps = self.part("Solid_LanternPosts"), self.part("Decor_Lanterns")
        for name, x, y in (("Path", -32.0, 22.4), ("Moor", -14.0, 17.6), ("Gate", -2.4, 23.8), ("Forecourt", 10.0, 15.0), ("ChurchDoor", 18.0, 33.0), ("CloisterDoor", 20.0, 18.2), ("Graves", 16.0, 44.5), ("Yard", 31.0, -8.6), ("Breach", 37.6, -15.4), ("Orchard", 42.0, 46.4)):
            posts.block((x, y, 0), (0.16, 0.16, 2.6), "iron")
            lamps.block((x, y, 2.6), (0.26, 0.26, 0.36), "flame")
            lamps.block((x, y, 2.96), (0.34, 0.34, 0.06), "iron")
            self.marker(f"Light_{name}", (x, y, 2.9))
        for name, x, y, ceiling in (
            ("WalkNorth", 36, 27.2, 3.2), ("WalkSouth", 36, 5.3, 3.2), ("WalkWest", 23.2, 18.6, 3.2), ("WalkEast", 48.8, 14.0, 3.2), ("Refectory", 29.2, -1.0, 3.4), ("Infirmary", 43, -0.8, 3.4), ("Sickroom", 47.4, 2.4, 3.4), ("Chapter", 55.2, 12.2, 3.4), ("Library", 55.8, 21.5, 3.4),
            ("Tower", 29.0, 45.2, 3.8), ("Crypt", 44, 36.2, -0.3), ("CryptStairs", 52.4, 40.6, -0.3), ("Cell", 57.6, 36.5, -0.3), ("Drain_1", 2, 33.9, -0.9), ("Drain_2", 18, 33.9, -0.9),
        ):
            lamps.block((x, y, ceiling - 0.20), (0.05, 0.05, 0.20), "iron")
            lamps.block((x, y, ceiling - 0.25), (0.26, 0.26, 0.05), "iron")
            lamps.block((x, y, ceiling - 0.50), (0.20, 0.20, 0.25), "flame")
            self.marker(f"Light_{name}", (x, y, ceiling - 0.6))
        for name, x, y, z in (("FireNave", 43.8, 30.8, 2.0), ("FireAisle", 37.0, 30.6, 1.6), ("FireAltar", 53.6, 41.2, 2.2), ("NaveWest", 24.6, 36, 3.0), ("Sanctuary", 52.0, 36, 3.0)):
            self.marker(f"Light_{name}", (x, y, z))

    def outdoor_ways(self):
        moor = (
            (-40, 20), (-28, 20), (-12, 20), (-2.6, 20), (-20, 34), (-14.4, 33.9), (-16, 26), (-12, 44), (-4, 48), (-24, 49), (-30, 40), (-38, 44), (-36, 30), (-24, 12), (-13, 10), (-6, 2), (-38, 12),
            (-24, 0), (-34, -4), (-14, -6), (-12, -16), (-24, -12), (-34, -18), (-3, -18), (8, -16), (17, -18), (26, -18), (34.5, -16), (44, -18),
        )
        court = (2.6, 20), (10, 20), (16.4, 20), (16.4, 30), (10, 27), (10, 10), (16.4, 10), (10, 0), (18, -9.4), (4, -4)
        yard = (34.5, -8.2), (22.8, -8.4), (43, -8.8), (48.4, -9.4)
        north = (16.4, 36), (16.4, 41.2), (8.5, 36.0), (8.5, 41.2), (2.4, 41.2), (2.4, 49), (8.5, 49), (16.4, 49), (18.8, 51), (32.2, 51), (32.2, 46.2), (40.9, 45.4), (47, 46), (54, 49.8)
        return [(34.5, -11.6, 1.0), *((*place, 0) for places in (moor, court, yard, north) for place in places)]

    def place_markers(self):
        self.marker("Start_Player", (-40, 20, 0), -90)
        self.marker("Altar", (53.0, 36, 1.45), 90)
        self.marker("Caelan", (48.3, 2.57, 0), 140)
        self.marker("LeadPage", (57.0, 19.6, 1.10))
        self.marker("LeadCell", (57.25, 36.5, self.church.crypt))
        self.marker("Collapse", (52.8, 27.7, 0))
        for number, place in enumerate(self.church.flames(), 1):
            self.marker(f"Flame_{number}", (*place, 0.30))
        for number, place in enumerate(self.cloister.blazes(), 1):
            self.marker(f"Blaze_{number}", (*place, 0.05))
        self.marker("SickroomDoor", (46.8, 0.4, 0), 180)
        self.marker("Mercy", (48.2, -2.2, 1.2))
        for number, (x, heading) in enumerate(((40, -90), (44, 90), (48, -90)), 1):
            feet = x - 0.80 if heading < 0 else x + 0.80
            self.marker(f"Victim_{number}", (feet, 31.2, self.church.crypt + 0.92), heading)
        for number, x in enumerate((40.4, 43.6), 1):
            self.marker(f"Monk_{number}", (x, 32.15, self.church.crypt), 180)
        self.marker("Warden", (-37.5, 20, 0), 90)
        self.marker("Mara", (-35.6, 21.2, 0), 100)
        self.marker("MaraPost", (31.0, 49.4, 0), 180)
        self.marker("MaraExit", (18.8, 51.0, 0))
        for number, place in enumerate(((26.0, 41.4, 11.1), (32.0, 41.0, 11.5), (38.0, 41.4, 11.1)), 1):
            self.marker(f"RoofFire_{number}", place)
        for number, (x, y) in enumerate(((-37.1, 21.8), (-36.9, 18.9)), 1):
            self.marker(f"Soldier_{number}", (x, y, 0), 90)
        self.place_rebels()
        self.place_the_sick()
        self.marker("Mine", (0.4, 20, 0))
        for index, place in enumerate((*self.outdoor_ways(), *self.church.ways(), *self.cloister.ways()), 1):
            self.marker(f"Way_{index}", place)

    def place_rebels(self):
        loft = self.church.loft
        rebels = (
            (-15.5, 36.5, 0, 120), (31.0, -17.5, 0, 150), (36.0, -18.0, 0, 200),
            (10.0, 24.0, 0, 110), (12.0, 12.0, 0, 60), (17.5, 31.0, 0, 130), (6.0, 3.0, 0, 20),
            (43.6, -10.2, 0, 60), (27.9, -1.1, 0, -90), (34.6, 3.1, 0, 120),
            (24.0, 18.0, 0, 100), (36.0, 27.3, 0, 180), (48.0, 12.5, 0, 0), (54.6, 21.2, 0, 90),
            (24.0, 38.0, 0, 90), (46.4, 38.9, 0, 90), (22.9, 33.0, loft, -90), (40.0, 42.1, loft, 180),
        )
        for number, (x, y, z, heading) in enumerate(rebels, 1):
            self.marker(f"AbbeyRebel_{number}", (x, y, z), heading)
        for number, (x, y) in enumerate(((-28.0, 20.3), (-19.0, 19.4), (-11.0, 20.4)), 1):
            self.marker(f"RoadRebel_{number}", (x, y, 0), 90)
        for number, (x, y) in enumerate(((-7.0, 20.0), (-6.6, 21.4), (-6.6, 18.6)), 1):
            self.marker(f"Rally_{number}", (x, y, 0))
        for number, (x, y, heading) in enumerate(((12.0, 19.0, 90), (27.0, -8.0, -90), (41.0, 19.0, 90)), 1):
            self.marker(f"AbbeyDog_{number}", (x, y, 0), heading)

    def place_the_sick(self):
        for number, (x, y) in enumerate(self.cloister.sickbeds, 1):
            head = 1 if y > 0 else -1
            self.marker(f"Bed_{number}", (x, y - head * 0.84, 0.53), 0 if head > 0 else 180)
        for name, x, y, heading in (("Carer_1", 41.1, 2.4, 90), ("Carer_2", 43.5, -3.5, 90), ("Sick_1", 39.1, -2.7, -30), ("Sick_2", 44.9, 1.6, 110)):
            self.marker(name, (x, y, 0), heading)


if __name__ == "__main__":
    builder = AbbeyBuilder()
    builder.build()
    builder.save()
