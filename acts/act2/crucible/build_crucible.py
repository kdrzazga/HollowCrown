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
        self.crypt_door = 41.0, 43.0

    def build(self):
        self.build_ground()
        self.build_close_walls()
        self.build_tunnel()
        self.build_cathedral()
        self.build_graveyard()
        self.build_lanterns()
        self.place_markers()
        self.create_parts()

    def build_ground(self):
        (west, east), (south, north) = self.close
        Masonry(self.part("Solid_Ground")).floor((west, east), (south, north), (self.deep, 0), "earth")
        paths = self.part("Decor_Paths")
        paths.box((-30.0, 6.0), (1.0, 3.6), (0, 0.015), "cobble")
        paths.box((-6.0, -3.0), (-14.0, 1.0), (0, 0.015), "cobble")
        paths.box((6.0, 60.0), (-14.0, -11.5), (0, 0.015), "cobble")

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
        self.build_crypt_door()

    def build_crypt_door(self):
        (left, right), south = self.crypt_door, self.nave[1][0]
        hood = self.part("Solid_CryptHood")
        hood.box((left - 0.6, right + 0.6), (south - 2.6, south), (2.4, 2.8), "stone")
        hood.box((left - 0.6, left), (south - 2.6, south), (0, 2.4), "stone")
        hood.box((right, right + 0.6), (south - 2.6, south), (0, 2.4), "stone")
        self.part("Decor_CryptDoor").box((left, right), (south - 0.08, south), (0, 2.4), "iron")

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
        return (-20.0, -7.0), (-6.5, -17.5), (2.0, -4.0), (24.0, -15.0), (40.0, -15.0), (2.0, 19.0), (-14.0, 4.5)

    def build_lanterns(self):
        for number, (post_x, post_y) in enumerate(self.lamp_posts(), 1):
            post = self.part(f"Decor_Lamp_{number}")
            post.block((post_x, post_y, 0), (0.14, 0.14, 3.0), "iron")
            post.block((post_x, post_y, 3.0), (0.3, 0.3, 0.35), "brass")
            self.marker(f"Light_Close_{number}", (post_x, post_y, 2.9))
        self.marker("Light_Tunnel", (-34.0, -15.3, 2.0))
        self.marker("Light_CryptDoor", (42.0, -12.8, 2.2))

    def place_markers(self):
        self.marker("Start_Player", (-36.5, -15.3, 0), -90)
        self.marker("ArrivalEnd", (-23.0, -15.3, 0))
        self.marker("Koobah", (-17.0, -14.2, 0), 100)
        self.marker("Captain", (-17.0, -14.2, 0), 100)
        for number, (post_x, post_y) in enumerate(((-15.4, -16.6), (-15.4, -12.0), (-14.0, -14.4), (-13.0, -17.4), (-13.0, -11.2), (-11.6, -15.6), (-11.6, -13.0), (-10.4, -14.4)), 1):
            self.marker(f"Unbound_{number}", (post_x, post_y, 0), 95)
        self.marker("CryptDoor", (42.0, -11.4, 0))
        for index, place in enumerate(self.ways(), 1):
            self.marker(f"Way_{index}", place)

    def ways(self):
        yard = [(x, y, 0) for x in (-26.0, -19.0, -12.0, -4.0, 2.0) for y in (-20.0, -14.0, -2.0, 8.0, 20.0)]
        around = [(x, y, 0) for x in (10.0, 18.0, 26.0, 34.0, 42.0, 50.0, 58.0, 64.0) for y in (-16.0, -22.0, 20.0, 26.0)]
        ends = [(-34.0, -15.3, 0), (64.0, 3.0, 0), (64.0, 12.0, 0), (64.0, -6.0, 0), (2.0, -9.0, 0), (2.0, 13.0, 0)]
        return yard + around + ends


if __name__ == "__main__":
    builder = CrucibleBuilder()
    builder.build()
    builder.save()
