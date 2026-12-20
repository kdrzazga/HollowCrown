import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = str(folder), str(folder.parents[2])

from game.modelling.houses import House
from game.modelling.key_ring import KeyRing
from game.modelling.level_builder import LevelBuilder
from house_row import HouseRow
from toll_building import TollBuilding


class TollhouseBuilder(LevelBuilder):
    def __init__(self):
        super().__init__(folder, "Tollhouse")
        self.deep = -3.0
        self.road = 26, 33
        self.water_level = -1.5
        self.fence = 3.2
        self.row = HouseRow(self.part)
        self.back_door = House(2, (52.7, 3.0), 2, 2, 3, "east", 0, ())
        self.toll = TollBuilding(1, (62, 14), ("bread", "", "sausage"))
        self.keys = KeyRing(self.part, self.marker, (49.0, 0.3, 1.58))

    def build(self):
        self.build_ground()
        self.build_walls()
        self.build_town()
        self.build_river()
        self.row.build()
        self.build_back_door()
        self.build_toll_building()
        self.keys.build()
        self.build_cargo()
        self.serve_food()
        self.build_lanterns()
        self.place_markers()
        self.create_parts()

    def build_ground(self):
        near, far = self.road
        for name, start, end, south in (("West_1", -42, -21, -6), ("West_2", -21, 0, -6), ("Strip_1", 0, 26, 12), ("Strip_2", 26, 53, 12), ("East_1", 53, 67, -2), ("East_2", 67, 80, -2)):
            ground = self.part(f"Solid_Ground_{name}")
            ground.box((start, end), (south, near), (self.deep, 0), "earth")
            ground.box((start, end), (near, far), (self.deep, 0), "cobble")
            ground.box((start, end), (far, 34), (self.deep, 0), "earth")
        floors = self.part("Solid_RowGround")
        for x, material in (((0, 9), "planks"), ((9, 20), "planks"), ((20, 32), "cobble"), ((43, 53), "planks")):
            floors.box(x, (0, 12), (self.deep, 0), material)

    def build_walls(self):
        near, far = self.road
        for name, x, south in (("West", (-42.4, -42), -6.4), ("Toll", (2, 2.4), 12)):
            wall = self.part(f"Solid_{name}Gate")
            wall.box(x, (south, near), (0, self.fence), "stone")
            wall.box(x, (far, 34), (0, self.fence), "stone")
            middle = sum(x) / 2
            for y in (near + 0.2, far - 0.2):
                wall.block((middle, y, 0), (0.7, 0.7, self.fence + 0.9), "stone")
            wall.box((middle - 0.08, middle + 0.08), (near, far), (0.05, self.fence), "planks")
            for height in (0.6, 2.5):
                wall.box((middle - 0.13, middle + 0.13), (near + 0.5, far - 0.5), (height, height + 0.14), "iron")
        south = self.part("Solid_SouthWalls")
        south.box((-42, 0), (-6.4, -6), (0, self.fence), "stone")
        south.box((-0.4, 0), (-6, 0), (0, self.fence), "stone")
        south.box((53, 80), (-2.4, -2), (0, self.fence), "stone")
        south.box((52.6, 53), (-2.4, 0), (0, self.fence), "stone")

    def build_town(self):
        left = -42
        for number, (width, height, material) in enumerate(((10, 6.2, "plaster"), (12, 7.4, "brick"), (9, 5.6, "plaster"), (13, 6.8, "plaster"), (11, 7.8, "brick"), (12, 6.0, "plaster"), (10, 7.2, "plaster"), (13, 5.8, "brick"), (12, 6.6, "plaster"), (10, 7.6, "plaster"), (10, 6.0, "brick")), 1):
            right = left + width
            self.part(f"Solid_Town_{number}").box((left, right), (34, 42), (0, height), material)
            details = self.part(f"Decor_Town_{number}")
            details.gable_roof((left, right), (34, 42), height, height + 3.0, "roof", material)
            for x in (left + width * 0.25, left + width * 0.75):
                for floor in (1.2, height - 2.2):
                    details.box((x - 0.5, x + 0.5), (33.95, 34), (floor, floor + 1.1), "iron")
            middle = (left + right) / 2
            details.box((middle - 0.72, middle + 0.72), (33.94, 34), (0, 2.27), "planks")
            details.box((middle - 0.60, middle + 0.60), (33.90, 33.94), (0.04, 2.15), "crate")
            left = right

    def build_river(self):
        near, far = self.road
        bank = self.part("Solid_RiverBank")
        bank.box((79.6, 80), (-2.4, near), (0, 1.4), "stone")
        bank.box((79.6, 80), (far, 34), (0, 1.4), "stone")
        barrier = self.part("Solid_TollBarrier")
        for y in (near + 0.2, far - 0.2):
            barrier.block((78.6, y, 0), (0.4, 0.4, 2.2), "stone")
        barrier.box((78.52, 78.68), (near, far), (0.10, 1.35), "planks")
        for height in (0.35, 1.05):
            barrier.box((78.48, 78.72), (near, far), (height, height + 0.1), "iron")
        barrier.box((78.4, 79.8), (near - 0.2, near), (0, 1.4), "stone")
        barrier.box((78.4, 79.8), (far, far + 0.2), (0, 1.4), "stone")
        bridge = self.part("Solid_Bridge")
        bridge.box((80, 104), (near + 0.5, far - 0.5), (-0.4, 0), "planks")
        for y in (near + 0.55, far - 0.65):
            for height in (0.5, 1.0):
                bridge.box((80, 104), (y, y + 0.1), (height, height + 0.1), "planks")
            for x in range(80, 105, 3):
                bridge.block((x, y + 0.05, -5), (0.25, 0.25, 6.1), "planks")
        self.part("Decor_FarBank").box((104, 130), (-40, 90), (-5, 0), "earth")
        self.part("Decor_Water").box((80, 104), (-60, 110), (self.water_level - 0.1, self.water_level), "water")

    def build_back_door(self):
        self.back_door.build_door(self.part("Solid_Exit_1"))
        self.marker("Exit_1", self.back_door.point(0, 0), self.back_door.facing)

    def build_toll_building(self):
        toll = self.toll
        shell, details = self.part("Solid_TollBuilding"), self.part("Decor_TollBuilding")
        toll.build_shell(shell)
        toll.build_front(details)
        (left, front, _), (right, back, _) = toll.point(-toll.width / 2, 0), toll.point(toll.width / 2, toll.depth)
        details.gable_roof((min(left, right), max(left, right)), (front, back), toll.height, toll.height + 3.0, "roof", "plaster")
        toll.build_door(self.part("Solid_Door_1"))
        toll.build_room(self.part("Solid_Room_1"))
        toll.build_ledger(self.part("Decor_Ledger"))
        self.marker("Door_1", toll.point(0, 0), toll.facing)
        self.marker("HouseLight_1", toll.lamp())
        self.marker("Ledger", toll.ledger, toll.facing)
        for kind, place in toll.servings():
            self.serve(kind, place, toll.number)

    def build_cargo(self):
        west, east = self.part("Solid_CargoWest"), self.part("Solid_CargoEast")
        self.row.cart(west, -16, 23.4)
        for x, y, floor, size in ((-14.0, -4.6, 0, 1.3), (-12.6, -4.7, 0, 1.2), (-13.4, -4.6, 1.3, 1.0), (-1.2, 1.0, 0, 1.1), (-40.6, 10.0, 0, 1.3), (-1.0, 24.6, 0, 1.2)):
            west.block((x, y, floor), (size, size, size), "crate")
        west.box((-28.0, -25.4), (2.0, 4.2), (0, 1.0), "straw")
        self.row.cart(east, 75, 20.0)
        for x, y, floor, size in ((54.4, 0.0, 0, 1.2), (55.6, 0.1, 0, 1.0), (59.6, 20.5, 0, 1.3), (73.5, 1.0, 0, 1.3), (74.9, 1.2, 0, 1.2), (30.0, 14.0, 0, 1.3), (12.0, 15.0, 0, 1.2)):
            east.block((x, y, floor), (size, size, size), "crate")
        for x, y in ((54.2, 8.6), (54.2, 9.4), (61.4, 15.0)):
            self.row.barrel(east, x, y)

    def serve_food(self):
        for kind, place in (("bread", (4.35, 7.0, 1.02)), ("sausage", (15.4, 0.95, 0.90)), ("chicken", (47.8, 7.6, 0.78)), ("bread", (48.8, 7.8, 0.78))):
            self.serve(kind, place)

    def build_lanterns(self):
        posts, lamps = self.part("Solid_LanternPosts"), self.part("Decor_Lanterns")
        for name, x, y in (("Meeting", -33.0, 23.6), ("Lane", -15.0, 12.0), ("Entry", -1.0, 8.6), ("TollRoad", 24.0, 24.6), ("BackYard", 57.0, 7.2), ("Tollhouse", 64.2, 12.6), ("Bridge", 77.0, 25.2), ("Courtyard", 26.4, 4.4)):
            posts.block((x, y, 0), (0.16, 0.16, 2.6), "iron")
            lamps.block((x, y, 2.6), (0.26, 0.26, 0.36), "flame")
            lamps.block((x, y, 2.96), (0.34, 0.34, 0.06), "iron")
            self.marker(f"Light_{name}", (x, y, 2.9))
        for name, x, y, ceiling in (("Shop", 2.4, 4.2, 2.9), ("ShopBack", 6.6, 7.0, 2.9), ("Workshop", 15.0, 3.4, 5.9), ("Gallery", 14.6, 9.4, 5.9), ("Store", 37.5, 5.8, 3.2), ("Cellar", 38.4, 6.0, -0.2), ("LastRoom", 47.0, 4.6, 2.9)):
            drop = 2.2 if name == "Workshop" else 0.75
            lamps.block((x, y, ceiling - drop), (0.24, 0.24, 0.32), "flame")
            lamps.block((x, y, ceiling - drop + 0.32), (0.04, 0.04, drop - 0.32), "iron")
            self.marker(f"Light_{name}", (x, y, ceiling - drop - 0.08))

    def place_markers(self):
        gallery, cellar = self.row.gallery, self.row.cellar
        self.marker("Start_Player", (-38.0, 20.0, 0), -90)
        self.marker("Caelan", (-34.8, 20.0, 0), 90)
        self.marker("KoobahMeeting", (-33.6, 21.4, 0), 130)
        self.marker("KoobahArrival", (-39.0, 31.0, 0), -90)
        self.marker("Soldier", (-1.8, 6.0, 0), 90)
        self.marker("SoldierExit", (-40.5, 29.5, 0), 90)
        rebels = (
            (7.2, 3.6, 0, 90), (5.9, 9.4, 0, 60), (14.8, 3.0, 0, 80), (17.8, 4.6, 0, 60), (12.8, 9.6, gallery, 180), (25.0, 3.4, 0, 90), (30.8, 3.6, 0, 90), (29.4, 7.6, 0, 80),
            (37.4, 5.0, 0, 90), (41.2, 3.8, 0, 80), (40.8, 9.8, 0, 60), (38.6, 7.4, cellar, 150),
        )
        for number, (x, y, z, heading) in enumerate(rebels, 1):
            self.marker(f"RowRebel_{number}", (x, y, z), heading)
        for number, (x, y, heading) in enumerate(((24.4, 6.6, 60), (28.4, 2.2, 80)), 1):
            self.marker(f"RowDog_{number}", (x, y, 0), heading)
        stages = ((2.0, 6.0, 0), (7.6, 2.4, 0), (10.3, 2.4, 0), (9.78, 6.5, 0), (16.9, 6.6, gallery), (21.2, 9.6, gallery), (21.1, 2.0, 0), (29.4, 4.6, 0), (33.4, 6.0, 0), (41.4, 8.5, 0))
        for number, stage in enumerate(stages, 1):
            self.marker(f"Advance_{number}", stage)
        self.marker("HouseEntry", (0.9, 6.0, 0), -90)
        self.marker("LastRoomEntry", (43.7, 8.5, 0), -90)
        self.marker("Koobah", (46.4, 6.0, 0), 45)
        for number, (x, y) in enumerate(((51.2, 4.0), (54.5, 4.0), (58.0, 4.0), (66.0, 5.0), (72.0, 8.0), (73.5, 16.0), (75.0, 24.0)), 1):
            self.marker(f"Escape_{number}", (x, y, 0))
        for number, (x, y) in enumerate(((54.6, 4.0), (56.0, 5.0), (56.2, 3.0)), 1):
            self.marker(f"Guard_{number}", (x, y, 0), 90)
        self.keys.place_markers()
        ways = (
            (-38, 20, 0), (-28, 20, 0), (-18, 17, 0), (-9, 11, 0), (-2.2, 6, 0), (-30, 8, 0), (-18, 5, 0), (-8, 1, 0), (-30, 29.5, 0), (-18, 29.5, 0), (-6, 29.5, 0), (-6, 20, 0),
            (1.6, 6, 0), (2.4, 2.4, 0), (7.6, 2.4, 0), (6.6, 4.4, 0), (6.6, 9.6, 0), (2.4, 9.4, 0),
            (10.3, 2.4, 0), (9.78, 5.0, 0), (9.78, 6.5, 0), (16.9, 6.6, gallery), (16.9, 9.6, gallery), (18.8, 9.6, gallery), (10.6, 9.4, gallery), (14.4, 2.6, 0), (18.4, 4.0, 0), (18.6, 8.6, 0), (14.6, 9.2, 0),
            (21.2, 9.6, gallery), (21.1, 8.6, gallery), (21.1, 2.0, 0), (24.6, 3.2, 0), (29.4, 4.6, 0), (30.6, 6.0, 0), (30.0, 8.6, 0), (23.2, 6.2, 0), (26.6, 10.8, 0),
            (33.3, 6.0, 0), (32.72, 3.0, 0), (32.72, 0.95, 0), (38.4, 0.95, cellar), (38.4, 5.0, cellar), (36.9, 9.2, cellar), (36.7, 11.05, cellar), (42.4, 11.05, 0), (41.4, 8.5, 0),
            (37.4, 6.2, 0), (37.4, 2.6, 0), (37.4, 9.4, 0), (40.6, 5.8, 0), (40.6, 9.6, 0),
            (44.4, 8.5, 0), (45.6, 5.0, 0), (45.4, 10.0, 0), (49.0, 1.6, 0), (51.2, 4.0, 0), (50.8, 9.8, 0), (54.5, 4.0, 0),
            (58.0, 4.0, 0), (58.6, 10.4, 0), (66.0, 5.0, 0), (72.0, 8.0, 0), (73.5, 16.0, 0), (75.0, 24.0, 0), (66.0, 29.5, 0), (57.0, 20.0, 0), (57.0, 29.5, 0), (45.0, 29.5, 0), (33.0, 29.5, 0), (20.0, 29.5, 0), (7.0, 29.5, 0), (45.0, 18.0, 0), (33.0, 18.0, 0), (20.0, 18.0, 0), (7.0, 18.0, 0),
            *self.toll.ways(),
        )
        for index, place in enumerate(ways, 1):
            self.marker(f"Way_{index}", place)


if __name__ == "__main__":
    builder = TollhouseBuilder()
    builder.build()
    builder.save()
