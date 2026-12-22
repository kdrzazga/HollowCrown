import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = str(folder), str(folder.parents[2])

from game.modelling.level_builder import LevelBuilder
from game.modelling.masonry import Masonry


class CrucibleBuilder(LevelBuilder):
    def __init__(self):
        super().__init__(folder, "Crucible")
        self.deep = -1.0
        self.close = (-38.0, 70.0), (-26.0, 30.0)
        self.bank_x = -30.6, -30.0
        self.tunnel = (-16.2, -14.4), 2.6
        self.nave = (8.0, 54.0), (-10.0, 14.0)
        self.nave_height = 17.0
        self.graveyard = (-24.0, -6.0), (-24.0, -6.0)
        self.buttresses = 14.0, 22.0, 30.0, 38.0, 46.0
        self.chapel = (34.0, 48.0), (-19.0, -10.0)
        self.chapel_height = 4.6
        self.stair_top, self.stair_side = 36.5, (-17.0, -15.0)
        self.steps, self.run = 30, 0.3
        self.lab_floor, self.lab_ceiling = -6.0, -1.0
        self.stair_foot = self.stair_top + self.steps * self.run
        self.corridor = (self.stair_foot, 48.5), (-17.0, -9.0)
        self.hall = (12.0, 52.0), (-9.0, 12.0)
        self.vat_rows = -5.0, 8.0
        self.vat_columns = tuple(16.0 + 3.0 * index for index in range(10))
        self.brother_vats = ((19.0, -5.0), (25.0, -5.0), (31.0, -5.0), (40.0, -5.0), (16.0, 8.0), (22.0, 8.0), (34.0, 8.0), (43.0, 8.0))
        self.prototype_vat = 13.6, 1.5
        self.desk = 48.5, 9.5

    def build(self):
        self.build_ground()
        self.build_close_walls()
        self.build_tunnel()
        self.build_cathedral()
        self.build_chapel()
        self.build_laboratory()
        self.build_graveyard()
        self.build_lanterns()
        self.place_markers()
        self.create_parts()

    def build_ground(self):
        (west, east), (south, north) = self.close
        stair_hole = ((self.stair_top, self.stair_foot), self.stair_side)
        Masonry(self.part("Solid_Ground")).floor((west, east), (south, north), (self.deep, 0), "earth", [stair_hole])
        paths = self.part("Decor_Paths")
        paths.box((-30.0, 6.0), (1.0, 3.6), (0, 0.015), "cobble")
        paths.box((-6.0, -3.0), (-14.0, 1.0), (0, 0.015), "cobble")
        paths.box((6.0, 33.6), (-14.0, -11.5), (0, 0.015), "cobble")
        paths.box((48.4, 60.0), (-14.0, -11.5), (0, 0.015), "cobble")
        paths.box((30.0, 34.0), (-17.0, -14.0), (0, 0.015), "cobble")

    def build_close_walls(self):
        (west, east), (south, north) = self.close
        height = 4.5
        walls = Masonry(self.part("Solid_CloseWalls"))
        walls.wall_along_x((west, east), (south - 0.6, south), (0, height), "ashstone")
        walls.wall_along_x((west, east), (north, north + 0.6), (0, height), "ashstone")
        walls.wall_along_y((east, east + 0.6), (south, north), (0, height), "ashstone")
        walls.wall_along_y((west - 0.6, west), (south, north), (0, height), "ashstone")
        (low, high), tunnel_height = self.tunnel
        walls.wall_along_y(self.bank_x, (south, north), (0, height), "ashstone", [(low, high, 0, tunnel_height)])

    def build_tunnel(self):
        (low, high), height = self.tunnel
        west, east = self.close[0][0], self.bank_x[0]
        shell = Masonry(self.part("Solid_TunnelWalls"))
        shell.wall_along_x((west, east), (low - 0.4, low), (0, height), "tuff")
        shell.wall_along_x((west, east), (high, high + 0.4), (0, height), "tuff")
        self.part("Solid_TunnelCeiling").box((west, east), (low - 0.4, high + 0.4), (height, height + 0.4), "tuff")
        self.part("Decor_TunnelGrate").box((self.bank_x[1], self.bank_x[1] + 0.06), (low - 0.25, low + 0.05), (0, height), "iron")

    def build_cathedral(self):
        (west, east), (south, north) = self.nave
        height = self.nave_height
        middle = (south + north) / 2
        self.part("Solid_Nave").box((west, east), (south, north), (0, height), "stone")
        self.part("Decor_NaveRoof").gable_roof((west, east), (south, north), height, height + 7.0, "roof", "stone")
        towers = self.part("Solid_Towers")
        for low, high in ((south - 2.0, south + 4.0), (north - 4.0, north + 2.0)):
            towers.box((west - 4.0, west + 2.0), (low, high), (0, height + 13.0), "stone")
        spires = self.part("Decor_Spires")
        for low, high in ((south - 2.0, south + 4.0), (north - 4.0, north + 2.0)):
            spires.gable_roof((west - 4.0, west + 2.0), (low, high), height + 13.0, height + 19.0, "roof", "stone")
        self.part("Solid_Apse").box((east, east + 6.0), (middle - 6.0, middle + 6.0), (0, height - 3.0), "stone")
        front = self.part("Decor_WestFront")
        front.box((west - 0.08, west), (middle - 2.0, middle + 2.0), (0, 6.5), "darkgreywood")
        front.box((west - 0.12, west), (middle - 2.3, middle + 2.3), (6.5, 6.9), "iron")
        front.block((west - 0.06, middle, 11.5), (0.12, 3.2, 3.2), "lead")
        buttresses = self.part("Solid_Buttresses")
        for x in self.buttresses:
            buttresses.block((x, south - 1.2, 0), (1.2, 2.4, 12.0), "stone")
            buttresses.block((x, north + 1.2, 0), (1.2, 2.4, 12.0), "stone")
        windows = self.part("Decor_NaveWindows")
        for x in self.buttresses:
            for side, face in ((south, south - 0.06), (north, north + 0.06)):
                windows.box((x + 2.6, x + 5.4), tuple(sorted((side, face))), (5.0, 12.5), "lead")

    def build_chapel(self):
        (west, east), (south, north) = self.chapel
        height, wall = self.chapel_height, 0.3
        low, high = self.stair_side
        walls = Masonry(self.part("Solid_ChapelWalls"))
        walls.wall_along_y((west, west + wall), (south, north), (0, height), "stone", [(low, high, 0, 2.6)])
        walls.wall_along_y((east - wall, east), (south, north), (0, height), "stone")
        walls.wall_along_x((west, east), (south, south + wall), (0, height), "stone")
        self.part("Solid_ChapelCeiling").box((west, east), (south, north), (height - 0.2, height), "darkgreywood")
        self.part("Decor_ChapelRoof").gable_roof((west, east), (south, north), height, height + 2.4, "roof", "stone")
        self.part("Solid_CryptDoor").box((west + 0.10, west + 0.18), (low, high), (0, 2.6), "iron")
        self.part("Decor_ChapelArch").box((west - 0.12, west), (low - 0.3, high + 0.3), (2.6, 3.0), "iron")
        rails = Masonry(self.part("Solid_ChapelRails"))
        rails.rail_along_x((self.stair_top + 1.0, self.stair_foot), high + 0.05, 0)
        rails.rail_along_x((self.stair_top + 1.0, self.stair_foot), low - 0.05, 0)
        rails.rail_along_y(self.stair_foot + 0.05, self.stair_side, 0)
        altar = self.part("Solid_ChapelAltar")
        altar.block((44.5, -12.0, 0), (2.4, 0.9, 1.0), "stone")
        altar.block((44.5, -12.0, 1.0), (2.6, 1.0, 0.1), "limewash")
        self.part("Decor_ChapelCandles").block((44.5, -12.0, 1.1), (0.5, 0.12, 0.3), "flame")

    def build_laboratory(self):
        floor, ceiling = self.lab_floor, self.lab_ceiling
        (west, east), (south, north) = self.hall
        (left, right), (near, far) = self.corridor
        low, high = self.stair_side
        Masonry(self.part("Solid_LabFloor")).floor((self.stair_top, right + 0.4), (low - 0.4, far), (floor - 0.6, floor), "limewash")
        Masonry(self.part("Solid_HallFloor")).floor((west - 0.4, east + 0.4), (south - 0.4, north + 0.4), (floor - 0.6, floor), "limewash")
        self.part("Solid_LabStairs").stairs((self.stair_top, 0), 1, self.stair_side, self.steps, self.run, floor / self.steps, floor, "stone")
        shaft = Masonry(self.part("Solid_StairWalls"))
        shaft.wall_along_x((self.stair_top - 0.4, right + 0.4), (low - 0.4, low), (floor, 0), "ashstone")
        shaft.wall_along_x((self.stair_top - 0.4, left), (high, high + 0.4), (floor, 0), "ashstone")
        shaft.wall_along_y((self.stair_top - 0.4, self.stair_top), self.stair_side, (floor, 0), "ashstone")
        shaft.wall_along_y((left - 0.4, left), (high, far), (floor, ceiling), "ashstone")
        shaft.wall_along_y((right, right + 0.4), (low, far), (floor, ceiling), "ashstone")
        self.part("Solid_CorridorCeiling").box((left - 0.4, right + 0.4), (high + 0.4, far), (ceiling - 0.2, ceiling), "ashstone")
        hall = Masonry(self.part("Solid_HallWalls"))
        hall.wall_along_x((west - 0.4, east + 0.4), (south - 0.4, south), (floor, ceiling), "ashstone", [(left, right, floor, floor + 3.0)])
        hall.wall_along_x((west - 0.4, east + 0.4), (north, north + 0.4), (floor, ceiling), "ashstone")
        hall.wall_along_y((west - 0.4, west), (south, north), (floor, ceiling), "ashstone")
        hall.wall_along_y((east, east + 0.4), (south, north), (floor, ceiling), "ashstone")
        self.part("Solid_HallCeiling").box((west - 0.4, east + 0.4), (south - 0.4, north + 0.4), (ceiling - 0.2, ceiling), "ashstone")
        pillars = self.part("Solid_HallPillars")
        for x in (14.5, 23.5, 32.5, 41.5, 49.5):
            for y in (-1.6, 4.6):
                pillars.block((x, y, floor), (0.6, 0.6, ceiling - floor), "ashstone")
        self.build_vat_plinths()
        self.build_desk()
        self.build_fire_pipe()

    def fire_pipe(self):
        return self.corridor[0][0], -9.7, self.lab_floor + 1.25

    def build_fire_pipe(self):
        wall, y, height = self.fire_pipe()
        mouth = wall + 0.5
        pipe = self.part("Decor_LabFirePipe")
        pipe.tube(((wall, y, height), (mouth, y, height)), 0.15, 16, "iron", smooth=True)
        pipe.tube(((wall, y, height), (wall + 0.06, y, height)), 0.20, 16, "iron")
        pipe.tube(((mouth - 0.01, y, height), (mouth + 0.004, y, height)), 0.12, 16, "water")
        pipe.tube(((wall + 0.02, y, height + 0.15), (wall + 0.02, y, self.lab_ceiling)), 0.05, 8, "brass")

    def build_vat_plinths(self):
        floor = self.lab_floor
        pipes = self.part("Decor_VatPipes")
        for row in self.vat_rows:
            back = row - 1.4 if row < 0 else row + 1.4
            pipes.tube(((self.vat_columns[0] - 1.5, back, self.lab_ceiling - 0.5), (self.vat_columns[-1] + 1.5, back, self.lab_ceiling - 0.5)), 0.12, 8, "brass")
            for x in self.vat_columns:
                pipes.tube(((x, back, self.lab_ceiling - 0.5), (x, back, floor + 2.9), (x, row, floor + 2.9)), 0.05, 6, "brass")
        x, y = self.prototype_vat
        wreck = self.part("Solid_PrototypeVat")
        wreck.block((x, y, floor), (1.4, 1.4, 0.17), "iron")
        shards = self.part("Decor_PrototypeShards")
        for dx, dy, size in ((0.5, 0.6, (0.4, 0.06, 0.5)), (-0.6, 0.3, (0.3, 0.05, 0.7)), (0.2, -0.7, (0.5, 0.05, 0.3)), (1.1, -0.2, (0.25, 0.05, 0.2))):
            shards.block((x + dx, y + dy, floor + 0.17), size, "lead")
        shards.block((x + 0.72, y, floor + 0.3), (0.04, 0.3, 0.2), "brass")

    def build_desk(self):
        x, y = self.desk
        floor = self.lab_floor
        desk = self.part("Solid_CrucibleDesk")
        desk.block((x, y, floor), (2.6, 1.1, 0.85), "darkgreywood")
        shelves = self.part("Solid_CrucibleShelves")
        shelves.block((x, 11.6, floor), (3.6, 0.6, 2.6), "darkgreywood")
        papers = self.part("Decor_CrucibleRegister")
        papers.block((x - 0.4, y, floor + 0.85), (0.6, 0.45, 0.06), "bookleather")
        papers.block((x + 0.5, y + 0.1, floor + 0.85), (0.5, 0.35, 0.01), "paper")
        jars = self.part("Decor_CrucibleJars")
        for dx in (-1.4, -0.9, -0.4, 0.4, 0.9, 1.4):
            for level in (0.9, 1.7):
                jars.block((x + dx, 11.5, floor + level), (0.22, 0.22, 0.32), "elixir")

    def build_graveyard(self):
        (west, east), (south, north) = self.graveyard
        fence = self.part("Solid_GraveyardWall")
        fence.box((west, east), (north, north + 0.4), (0, 0.9), "ashstone")
        fence.box((east, east + 0.4), (south, -16.6), (0, 0.9), "ashstone")
        fence.box((east, east + 0.4), (-12.6, north + 0.4), (0, 0.9), "ashstone")
        stones = self.part("Solid_Gravestones")
        for x in range(-22, -7, 3):
            for y in (-22.0, -19.5, -9.0):
                stones.block((x + 0.5 * (y > -12), y, 0), (0.7, 0.18, 0.9 + 0.1 * (x % 2)), "stone")
        stones.block((-20.5, -9.5, 0), (1.0, 2.0, 0.7), "stone")
        stones.block((-20.5, -9.5, 0.7), (0.24, 0.24, 2.2), "stone")
        tree = self.part("Decor_DeadYew")
        tree.tube(((-10.0, -21.5, 0), (-10.3, -21.2, 3.6), (-9.6, -20.6, 5.4)), 0.32, 8, "darkgreywood")
        tree.tube(((-10.2, -21.3, 3.2), (-12.0, -20.0, 4.8)), 0.12, 6, "darkgreywood")
        tree.tube(((-10.0, -21.0, 4.4), (-8.4, -22.4, 5.6)), 0.10, 6, "darkgreywood")

    def lamp_posts(self):
        return (-20.0, -7.0), (-6.5, -17.5), (2.0, -4.0), (24.0, -15.0), (31.0, -19.5), (2.0, 19.0), (-14.0, 4.5)

    def build_lanterns(self):
        for number, (post_x, post_y) in enumerate(self.lamp_posts(), 1):
            post = self.part(f"Decor_Lamp_{number}")
            post.block((post_x, post_y, 0), (0.14, 0.14, 3.0), "iron")
            post.block((post_x, post_y, 3.0), (0.3, 0.3, 0.35), "brass")
            self.marker(f"Light_Close_{number}", (post_x, post_y, 2.9))
        self.marker("Light_Tunnel", (-34.0, -15.3, 2.0))
        self.marker("Light_CryptDoor", (32.6, -16.0, 2.6))
        self.marker("Light_Chapel", (44.5, -12.0, 2.0))
        floor = self.lab_floor
        self.marker("Light_StairFoot", (self.stair_foot + 1.5, -16.0, floor + 2.6))
        self.marker("Light_Corridor", (self.stair_foot + 1.5, -10.5, floor + 2.6))
        for number, x in enumerate((17.0, 26.0, 35.0, 44.0), 1):
            self.marker(f"Light_Lab_{number}", (x, 1.5, floor + 3.6))
        self.marker("Light_Desk", (self.desk[0], self.desk[1] - 1.0, floor + 2.4))
        self.marker("Light_Prototype", (self.prototype_vat[0] + 1.0, self.prototype_vat[1], floor + 2.4))

    def place_markers(self):
        self.marker("Start_Player", (-36.5, -15.3, 0), -90)
        self.marker("ArrivalEnd", (-23.0, -15.3, 0))
        self.marker("Koobah", (-17.0, -14.2, 0), 100)
        self.marker("Captain", (-17.0, -14.2, 0), 100)
        for number, (post_x, post_y) in enumerate(((-15.4, -16.6), (-15.4, -12.0), (-14.0, -14.4), (-13.0, -17.4), (-13.0, -11.2), (-11.6, -15.6), (-11.6, -13.0), (-10.4, -14.4), (-10.4, -18.4), (-14.2, -18.6), (-14.2, -10.2), (-12.2, -19.4), (-12.2, -9.8), (-9.2, -16.8), (-9.2, -12.0)), 1):
            self.marker(f"Unbound_{number}", (post_x, post_y, 0), 95)
        low, high = self.stair_side
        floor = self.lab_floor
        self.marker("CryptDoor", (self.chapel[0][0] - 0.2, (low + high) / 2, 1.2))
        self.marker("Doorkeeper", (self.chapel[0][0] - 1.4, high + 1.0, 0), 120)
        self.marker("StairTop", (self.stair_top + 0.15, (low + high) / 2, 0))
        self.marker("StairFoot", (self.stair_foot + 0.5, (low + high) / 2, floor))
        self.marker("HallEntry", (47.0, -7.0, floor))
        self.marker("HallView", (40.0, 1.5, floor))
        for number, (x, y) in enumerate(self.brother_vats, 1):
            self.marker(f"Brother_{number}", (x, y, floor), 0 if y < 0 else 180)
        decor = [(x, y) for x in self.vat_columns for y in self.vat_rows if (x, y) not in self.brother_vats]
        for number, (x, y) in enumerate(decor, 1):
            self.marker(f"EmptyVat_{number}", (x, y, floor), 0 if y < 0 else 180)
        wall, pipe_y, pipe_height = self.fire_pipe()
        self.marker("LabFirePipe", (wall + 0.5, pipe_y, pipe_height))
        self.marker("HouseLight_LabPipe", (wall + 2.0, pipe_y, pipe_height))
        self.marker("PrototypePlate", (self.prototype_vat[0] + 0.75, self.prototype_vat[1], floor + 0.4))
        self.marker("AlchemicBombs", (self.desk[0] + 1.0, self.desk[1] - 0.15, floor + 0.95))
        for number, aside in enumerate((0.88, 1.12), 1):
            self.marker(f"BombRest_{number}", (self.desk[0] + aside, self.desk[1] - 0.15, floor + 0.935))
        self.marker("CrucibleRegister", (self.desk[0] - 0.4, self.desk[1] - 0.2, floor + 0.9))
        for number, (x, y, heading) in enumerate(((47.0, -6.0, 180), (30.0, 1.5, 90), (45.5, 7.4, 150)), 1):
            self.marker(f"LabWarden_{number}", (x, y, floor), heading)
        for squad, posts in self.soldier_squads().items():
            for number, (x, y, heading) in enumerate(posts, 1):
                self.marker(f"CloseSoldier_{squad}_{number}", (x, y, 0), heading)
        for number, (x, y, heading) in enumerate(((47.4, 8.2, 20), (50.0, 7.8, -30)), 1):
            self.marker(f"Alchemist_{number}", (x, y, floor), heading)
        for index, place in enumerate(self.ways(), 1):
            self.marker(f"Way_{index}", place)

    def ways(self):
        yard = [(x, y, 0) for x in (-26.0, -19.0, -12.0, -4.0, 2.0) for y in (-20.0, -14.0, -2.0, 8.0, 20.0)]
        around = [(x, y, 0) for x in (10.0, 18.0, 26.0, 34.0, 42.0, 50.0, 58.0, 64.0) for y in (-16.0, -22.0, 20.0, 26.0) if not self.inside_chapel(x, y)]
        ends = [(-34.0, -15.3, 0), (64.0, 3.0, 0), (64.0, 12.0, 0), (64.0, -6.0, 0), (2.0, -9.0, 0), (2.0, 13.0, 0), (31.0, -16.0, 0), (35.2, -16.0, 0)]
        return yard + around + ends + self.lab_ways()

    def soldier_squads(self):
        return {
            "SouthWest": [(10.0, -15.0, 90), (14.0, -20.0, 60), (18.0, -16.0, 90)],
            "SouthMiddle": [(24.0, -16.0, 90), (26.0, -21.0, 60), (29.0, -15.0, 90)],
            "NorthWest": [(10.0, 20.0, 90), (16.0, 25.0, 60), (20.0, 19.5, 90), (14.0, 27.0, 120)],
            "NorthEast": [(32.0, 19.0, 90), (38.0, 22.0, 60), (44.0, 25.0, 30)],
            "Back": [(62.0, 4.0, 90), (64.0, -3.0, 0), (64.0, 9.0, 180), (67.0, 2.0, -90)],
        }

    def inside_chapel(self, x, y):
        (west, east), (south, north) = self.chapel
        return west - 0.5 < x < east + 0.5 and south - 0.5 < y < north

    def stair_way(self, step):
        low, high = self.stair_side
        return self.stair_top + (step + 0.5) * self.run, (low + high) / 2, (step + 1) * self.lab_floor / self.steps

    def lab_ways(self):
        floor = self.lab_floor
        stairs = [self.stair_way(step) for step in (3, 9, 15, 21, 27)]
        corridor = [(self.stair_foot + 1.5, -16.0, floor), (self.stair_foot + 1.5, -12.0, floor), (47.0, -7.0, floor)]
        hall = [(float(x), y, floor) for x in range(14, 52, 4) for y in (-7.6, 1.5, 10.6)]
        return stairs + corridor + hall


if __name__ == "__main__":
    builder = CrucibleBuilder()
    builder.build()
    builder.save()
