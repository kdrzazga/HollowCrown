import math
import random
import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = str(folder), str(folder.parents[2])

from game.modelling.level_builder import LevelBuilder
from game.modelling.masonry import Masonry
from game.modelling.ornaments import Ornaments


class DeepvaultBuilder(LevelBuilder):
    def __init__(self):
        super().__init__(folder, "Deepvault")
        self.chance = random.Random(7)
        self.thick = 0.4
        self.deep = -6.0
        self.longest_piece = 11.0
        self.gate, self.gate_height = (-2.0, 2.0), 4.0
        self.adit, self.adit_height = (13.0, 14.4), 1.35
        self.adit_end = 46.6, 48.0
        self.steps, self.run = 24, 0.35
        self.stair_top = 50.0
        self.stair_foot = self.stair_top + self.steps * self.run
        self.walls = 0
        self.braziers = (
            (-4.0, 4.6, 0), (7.5, -4.8, 0), (16.5, 1.1, 0), (24.0, 7.4, 0), (24.0, -7.4, 0), (33.0, 7.6, 0), (33.0, -7.6, 0), (42.2, 5.0, 0), (42.2, -5.0, 0),
            (48.6, -1.4, 0), (60.2, 3.3, self.deep), (67.0, -3.3, self.deep),
        )
        self.veins = (62.5, -3.0, -3.6), (71.5, 3.0, -3.6), (79.0, 12.5, -3.0), (79.0, -12.5, -3.0), (88.0, 9.0, -2.0), (88.0, -9.0, -2.0), (92.6, 0.0, -2.6), (98.5, 5.0, -1.0), (98.5, -5.0, -1.0)

    def build(self):
        self.build_mine()
        self.build_adit()
        self.build_descent()
        self.build_gallery()
        self.build_heart_chamber()
        self.build_gate()
        self.build_mine_works()
        self.build_veins()
        self.place_markers()
        self.place_ways()
        self.create_parts()

    def pieces(self, span):
        count = max(1, math.ceil((span[1] - span[0]) / self.longest_piece))
        edges = [span[0] + (span[1] - span[0]) * step / count for step in range(count + 1)]
        return list(zip(edges, edges[1:]))

    def next_wall(self):
        self.walls += 1
        return self.part(f"Solid_Rock_{self.walls}")

    def slab(self, x, y, z, material):
        for across in self.pieces(x):
            for along in self.pieces(y):
                self.next_wall().box(across, along, z, material)

    def wall_x(self, x, y, z, material, openings=()):
        for piece in [x] if openings else self.pieces(x):
            Masonry(self.next_wall()).wall_along_x(piece, y, z, material, openings)

    def wall_y(self, x, y, z, material, openings=()):
        for piece in [y] if openings else self.pieces(y):
            Masonry(self.next_wall()).wall_along_y(x, piece, z, material, openings)

    def floor_and_roof(self, x, y, floor, height, ground="earth", roof="ashstone"):
        self.slab(x, y, (floor - self.thick, floor), ground)
        self.slab(x, y, (floor + height, floor + height + self.thick), roof)

    def build_mine(self):
        thick = self.thick
        self.floor_and_roof((-6.0, 10.0), (-6.0, 6.0), 0, 5.0)
        self.wall_y((-6.4, -6.0), (-6.4, 6.4), (0, 5), "ashstone")
        self.wall_x((-6.0, 10.0), (6.0, 6.4), (0, 5), "ashstone")
        self.wall_x((-6.0, 10.0), (-6.4, -6.0), (0, 5), "ashstone")
        self.wall_y((10.0, 10.4), (-6.4, 6.4), (0, 5), "ashstone", [(-1.5, 1.5, 0, 3)])
        self.floor_and_roof((10.0, 22.0), (-1.5, 1.5), 0, 3.0)
        self.wall_x((10.4, 21.6), (1.5, 1.5 + thick), (0, 3), "ashstone", [(*self.adit, 0, self.adit_height)])
        self.wall_x((10.4, 21.6), (-1.5 - thick, -1.5), (0, 3), "ashstone")
        self.floor_and_roof((22.0, 44.4), (-9.0, 9.0), 0, 7.0, "stone")
        self.wall_y((21.6, 22.0), (-9.4, 9.4), (0, 7), "ashstone", [(-1.5, 1.5, 0, 3)])
        self.wall_y((44.0, 44.4), (-9.4, 9.4), (0, 7), "stone", [(*self.gate, 0, self.gate_height)])
        for y in ((9.0, 9.4), (-9.4, -9.0)):
            self.wall_x((22.0, 44.0), y, (0, 7), "ashstone")

    def build_adit(self):
        (west, east), high = self.adit, self.adit_height
        start, end = self.adit_end
        self.floor_and_roof((west, east), (1.5, 13.4), 0, high)
        self.floor_and_roof((east, end), (12.0, 13.4), 0, high)
        self.floor_and_roof((start, end), (2.0, 12.0), 0, high)
        tall = 0, high
        self.wall_y((west - 0.4, west), (1.9, 13.8), tall, "tuff")
        self.wall_y((east, east + 0.4), (1.9, 12.0), tall, "tuff")
        self.wall_x((west, end + 0.4), (13.4, 13.8), tall, "tuff")
        self.wall_x((east + 0.4, start - 0.4), (11.6, 12.0), tall, "tuff")
        self.wall_y((start - 0.4, start), (2.4, 12.0), tall, "tuff")
        self.wall_y((end, end + 0.4), (2.4, 13.4), tall, "tuff")
        props = self.part("Decor_AditProps")
        for x in (18.0, 25.0, 32.0, 39.0):
            props.box((x, x + 0.12), (12.0, 13.4), (high - 0.08, high), "planks")
            for y in (12.02, 13.26):
                props.box((x, x + 0.12), (y, y + 0.12), (0, high - 0.08), "planks")

    def build_descent(self):
        deep, top, foot = self.deep, self.stair_top, self.stair_foot
        self.slab((44.4, top), (-2.0, 2.0), (-0.4, 0), "stone")
        self.slab((44.4, foot + 0.4), (-2.4, 2.4), (4.0, 4.4), "ashstone")
        self.wall_x((44.4, top), (2.0, 2.4), (0, 4), "ashstone", [(*self.adit_end, 0, self.adit_height)])
        self.wall_x((44.4, top), (-2.4, -2.0), (0, 4), "ashstone")
        for y in ((2.0, 2.4), (-2.4, -2.0)):
            self.wall_x((top, foot), y, (deep, 4), "ashstone")
        self.part("Solid_Stairs").stairs((top, 0), 1, (-2.0, 2.0), self.steps, self.run, deep / self.steps, deep - 0.4, "stone")
        self.wall_y((foot, foot + 0.4), (-4.4, 4.4), (deep, 4), "ashstone", [(-2.0, 2.0, deep, -2.0)])
        self.slab((foot, foot + 0.4), (-2.0, 2.0), (deep - 0.4, deep), "stone")

    def build_gallery(self):
        deep, start = self.deep, self.stair_foot + 0.4
        self.floor_and_roof((start, 74.4), (-4.0, 4.0), deep, 5.6)
        self.wall_x((start, 74.0), (4.0, 4.4), (deep, -0.4), "tuff")
        self.wall_x((start, 74.0), (-4.4, -4.0), (deep, -0.4), "tuff")
        for number, x in enumerate((60.6, 63.4, 66.2, 69.0, 71.8), 1):
            self.rib(f"Decor_GalleryRib_{number}", x, 3.7, 5.1, 0.24)
        spine = Ornaments(self.part("Decor_GallerySpine"))
        for step in range(11):
            spine.ball((59.8 + step * 1.35, 0, -0.75), 0.42, "godbone")

    def rib(self, name, x, half_width, height, radius):
        arc = [(x + 0.25 * math.sin(math.pi * step / 14), half_width * math.cos(math.pi * step / 14), self.deep + height * math.sin(math.pi * step / 14) ** 0.8) for step in range(15)]
        self.part(name).tube(arc, radius, 10, "godbone", smooth=True)

    def build_heart_chamber(self):
        deep = self.deep
        self.floor_and_roof((74.4, 106.0), (-15.0, 15.0), deep, 12.0)
        self.wall_y((74.0, 74.4), (-15.4, 15.4), (deep, 6), "tuff", [(-2.2, 2.2, deep, -1.8)])
        self.wall_y((106.0, 106.4), (-15.4, 15.4), (deep, 6), "tuff")
        for y in ((15.0, 15.4), (-15.4, -15.0)):
            self.wall_x((74.4, 106.0), y, (deep, 6), "tuff")
        for number, x in enumerate((77.0, 82.0, 87.0, 92.0), 1):
            self.rib(f"Decor_GreatRib_{number}", x, 14.2, 11.2, 0.55)
        spine = Ornaments(self.part("Decor_GreatSpine"))
        for step in range(12):
            spine.ball((75.5 + step * 2.0, 0, 5.2), 0.85, "godbone", 12)
        self.build_skull()
        stone = Ornaments(self.part("Solid_HeartStone"))
        stone.turned((95.0, 0, deep), [(1.9, 0), (1.7, 0.35), (1.1, 0.75), (0.02, 0.75)], "leyiron", 12)
        heart = Ornaments(self.part("Decor_Heart"))
        heart.turned((95.0, 0, deep + 1.0), [(0.04, 0), (0.85, 1.1), (1.05, 1.9), (0.60, 3.0), (0.03, 4.1)], "leyglow", 7)
        for angle in range(5):
            turn = angle * 2 * math.pi / 5 + 0.4
            heart.turned((95.0 + 1.25 * math.cos(turn), 1.25 * math.sin(turn), deep + 0.45), [(0.22, 0), (0.28, 0.5), (0.02, 1.2 + 0.25 * (angle % 3))], "leyglow", 6)

    def build_skull(self):
        skull = Ornaments(self.part("Solid_GodSkull"))
        skull.ball((106.5, 0, 0.6), 6.4, "godbone", 26)
        for side in (-1, 1):
            skull.ball((103.2, side * 3.6, -1.6), 1.4, "godbone", 16)
        skull.part.box((100.6, 104.0), (-2.6, 2.6), (self.deep, -4.2), "godbone")
        sockets = Ornaments(self.part("Decor_GodEyes"))
        for side in (-1, 1):
            sockets.ball((101.4, side * 2.4, 1.0), 1.45, "iron", 16)
            sockets.ball((100.4, side * 2.35, 1.0), 0.55, "leyglow", 12)
        sockets.ball((100.4, 0, -1.4), 0.75, "iron", 10)
        teeth = self.part("Solid_GodTeeth")
        for step in range(7):
            y = -2.1 + step * 0.7
            teeth.box((100.3, 100.8), (y - 0.29, y + 0.29), (-5.0, -3.6), "godbone")

    def build_gate(self):
        bars = self.part("Solid_GateBars")
        south, north = self.gate
        for step in range(13):
            y = south + 0.08 + step * (north - south - 0.16) / 12
            bars.box((44.16, 44.24), (y - 0.04, y + 0.04), (0.02, self.gate_height), "iron")
        for height in (0.55, 1.60, 2.6, 3.6):
            bars.box((44.145, 44.255), (south, north), (height - 0.05, height + 0.05), "iron")
        winch = Ornaments(self.part("Solid_Winch"))
        for y in (2.95, 3.85):
            winch.part.box((43.1, 43.8), (y - 0.06, y + 0.06), (0, 1.25), "planks")
        winch.part.tube(((43.45, 2.9, 1.05), (43.45, 3.9, 1.05)), 0.16, 12, "crate")
        winch.part.tube(((43.05, 2.75, 1.05), (43.85, 2.75, 1.05)), 0.035, 8, "iron")
        arch = self.part("Decor_GateArch")
        for y in ((-2.5, -2.0), (2.0, 2.5)):
            arch.box((43.7, 44.0), y, (0, 4.4), "leyiron")
        arch.box((43.7, 44.0), (-2.5, 2.5), (4.0, 4.4), "leyiron")

    def build_mine_works(self):
        timber = self.part("Solid_Timber")
        for x in (11.5, 16.5, 20.5):
            for y in ((-1.5, -1.32), (1.32, 1.5)):
                timber.box((x, x + 0.18), y, (0, 2.82), "planks")
            timber.box((x, x + 0.18), (-1.5, 1.5), (2.82, 3.0), "planks")
        for x in (28.0, 38.0):
            for y in (-5.5, 5.5):
                timber.box((x - 0.25, x + 0.25), (y - 0.25, y + 0.25), (0, 6.6), "planks")
            timber.box((x - 0.25, x + 0.25), (-9.0, 9.0), (6.6, 7.0), "planks")
        rails = self.part("Decor_Rails")
        for y in (-0.55, 0.55):
            rails.box((-5.0, 41.0), (y - 0.04, y + 0.04), (0.03, 0.10), "iron")
        for step in range(46):
            rails.box((-4.6 + step, -4.4 + step), (-0.8, 0.8), (0, 0.04), "planks")
        carts = self.part("Solid_Carts")
        ore = Ornaments(self.part("Decor_Ore"))
        for x, y in ((4.0, 3.2), (26.5, -4.2), (36.0, 3.9), (31.0, -7.0)):
            carts.box((x - 0.9, x + 0.9), (y - 0.6, y + 0.6), (0.15, 1.05), "iron")
            for piece in range(7):
                ore.ball((x + self.chance.uniform(-0.6, 0.6), y + self.chance.uniform(-0.35, 0.35), 1.08), self.chance.uniform(0.14, 0.27), "leyiron", 6)
        crates = self.part("Solid_Crates")
        for x, y, size in ((-4.6, -4.8, 1.1), (-3.4, -5.1, 0.8), (8.6, 4.9, 1.2), (24.0, 4.6, 1.1), (30.5, 2.6, 1.2), (34.5, -2.8, 1.2), (40.0, 7.6, 1.0), (40.0, -7.4, 1.2)):
            crates.block((x, y, 0), (size, size, size), "crate")
        for number, (x, y, size) in enumerate(((78.0, 9.5, 1.5), (80.5, -11.0, 1.9), (97.5, 11.0, 2.2), (99.0, -10.8, 2.4), (90.5, 13.2, 1.4)), 1):
            boulder = Ornaments(self.part(f"Solid_Boulder_{number}"))
            boulder.turned((x, y, self.deep), [(size * 0.8, 0), (size, size * 0.4), (size * 0.6, size * 0.95), (0.05, size * 1.1)], "tuff", 7)
        pans = Ornaments(self.part("Decor_Braziers"))
        for x, y, floor in self.braziers:
            pans.turned((x, y, floor), [(0.05, 0), (0.05, 0.7), (0.26, 0.85), (0.32, 1.10), (0.27, 1.10), (0.20, 0.92), (0.01, 0.92)], "iron", 12)
            pans.turned((x, y, floor + 0.95), [(0.22, 0), (0.15, 0.18), (0.02, 0.42)], "flame", 8)
        table = self.part("Solid_Table")
        table.block((40.6, -4.6, 0), (0.9, 1.8, 0.80), "planks")
        for kind, y in (("bread", -4.1), ("chicken", -4.6), ("sausage", -5.1)):
            self.serve(kind, (40.6, y, 0.80))

    def build_veins(self):
        for number, (x, y, height) in enumerate(self.veins, 1):
            if abs(y) < 2:
                continue
            side = 1 if y > 0 else -1
            wall = 4.0 if x < 74 else 15.0
            vein = Ornaments(self.part(f"Decor_Vein_{number}"))
            if abs(y) > 11 or x < 74:
                path = [(x + (step - 3) * 0.7, side * (wall - 0.03), self.deep + 0.6 + step * 0.55 + 0.3 * (step % 2)) for step in range(7)]
                vein.part.tube(path, 0.10, 6, "leyglow")
            for spike in range(4):
                vein.turned((x + self.chance.uniform(-1.0, 1.0), side * (wall - self.chance.uniform(0.35, 0.8)) if wall == 4.0 or abs(y) > 11 else y + self.chance.uniform(-0.7, 0.7), self.deep), [(0.16, 0), (0.20, 0.3), (0.01, self.chance.uniform(0.7, 1.5))], "leyglow", 6)

    def place_markers(self):
        deep = self.deep
        self.marker("Start_Player", (-3.5, 0, 0), -90)
        self.marker("Seat", (41.6, 0, 0), 90)
        for number, (x, y, heading) in enumerate(((39.4, -1.9, 90), (39.4, 1.9, 90), (31.6, -5.0, 80), (32.4, 5.4, 100), (26.0, 1.8, 90)), 1):
            self.marker(f"Guard_{number}", (x, y, 0), heading)
        self.marker("Winch", (43.45, 2.55, 1.2))
        self.marker("GateFar", (46.0, 0, 0), -90)
        self.marker("StairTop", (self.stair_top + 0.15, 0, 0))
        self.marker("StairFoot", (self.stair_foot + 0.5, 0, deep))
        self.marker("Choir", (88.0, 0, deep), 90)
        self.marker("Heart", (95.0, 0, deep + 1.4))
        self.marker("Envoy", (81.5, 6.8, deep), 120)
        self.marker("Bell", (81.5, -6.8, deep), 60)
        for number, (x, y, heading) in enumerate(((84.4, -9.0, 45), (83.0, -9.8, 40), (85.8, -8.2, 50)), 1):
            self.marker(f"Brother_{number}", (x, y, deep), heading)
        for number, (x, y, floor, heading) in enumerate(((5.6, -2.8, 0, 100), (28.6, 7.2, 0, 200), (19.0, -1.0, 0, 90), (61.8, -2.4, deep, -80), (65.0, 2.6, deep, -100), (69.8, -2.7, deep, -90), (72.6, 2.3, deep, -95), (77.4, 4.8, deep, -110), (77.6, -4.6, deep, -70)), 1):
            self.marker(f"Statue_{number}", (x, y, floor), heading)
        for number, (x, y, floor) in enumerate(self.braziers, 1):
            self.marker(f"Light_{number}", (x, y, floor + 1.7))
        for number, place in enumerate(self.veins, 1):
            self.marker(f"Light_Ley_{number}", place)
        self.marker("Light_Ley_Adit", (30.0, 12.7, 0.9))
        self.marker("Light_Ley_AditEnd", (47.3, 7.0, 0.9))

    def place_ways(self):
        upper = [(-3.0, 0.0), (2.0, 0.0), (2.0, -4.0), (7.0, 0.0), (12.4, 0.0), (18.0, 0.0), (23.4, 0.0)]
        upper += [(x, y) for x in (25.0, 29.4, 33.0, 37.0, 41.0) for y in (-6.2, 0.4, 6.4)] + [(42.8, 0.0), (42.8, 1.8), (46.0, 0.0), (49.0, 0.0)]
        lower = [(59.6, 0.0), (64.0, 0.0), (69.0, 0.0), (75.6, 0.0)] + [(x, y) for x in (79.5, 85.0, 91.0) for y in (-6.0, 5.6)]
        for index, (x, y, floor) in enumerate([(x, y, 0.0) for x, y in upper] + [(x, y, self.deep) for x, y in lower], 1):
            self.marker(f"Way_{index}", (x, y, floor))


if __name__ == "__main__":
    builder = DeepvaultBuilder()
    builder.build()
    builder.save()
