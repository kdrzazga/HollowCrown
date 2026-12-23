import math
import random
import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = str(folder), str(folder.parents[2])

from game.modelling.level_builder import LevelBuilder
from game.modelling.masonry import Masonry
from game.modelling.ornaments import Ornaments
from rock import RockLining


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
        self.side_door = 78.4, 81.6
        self.rock = RockLining(self)
        self.descent, self.slope = (-206.0, -6.0), 0.04
        self.torches = [(-195.0 + 50.0 * number, 1 if number % 2 else -1) for number in range(4)]
        self.dog_torches = 1, 3
        self.braziers = (
            (-4.0, 4.6, 0), (7.5, -4.8, 0), (16.5, 1.1, 0), (24.0, 7.4, 0), (24.0, -7.4, 0), (33.0, 7.6, 0), (33.0, -7.6, 0), (42.2, 5.0, 0), (42.2, -5.0, 0),
            (48.6, -1.4, 0), (60.2, 3.3, self.deep), (67.0, -3.3, self.deep), (76.0, 4.9, self.deep), (76.0, -4.9, self.deep),
            (73.0, 12.2, self.deep), (87.0, 12.2, self.deep), (76.0, 21.2, self.deep), (84.0, 21.2, self.deep),
        )
        self.veins = (62.5, -3.0, -3.6), (71.5, 3.0, -3.6), (95.0, 12.5, -3.0), (95.0, -12.5, -3.0), (104.0, 9.0, -2.0), (104.0, -9.0, -2.0), (108.6, 0.0, -2.6), (114.5, 5.0, -1.0), (114.5, -5.0, -1.0)
        self.lone_glows = (73.5, -14.5, -3.0), (86.0, -14.5, -3.0), (79.8, -17.0, -1.5), (74.5, -24.0, -3.0), (85.5, -24.0, -3.0), (88.3, 0.0, -3.4)

    def build(self):
        self.build_long_descent()
        self.build_mine()
        self.build_adit()
        self.build_descent()
        self.build_gallery()
        self.build_crossroads()
        self.build_envoy_chamber()
        self.build_choir_chamber()
        self.build_heart_chamber()
        self.build_gate()
        self.build_mine_works()
        self.build_veins()
        self.place_markers()
        self.place_ways()
        self.create_parts()

    def ground_at(self, x):
        return self.slope * max(0.0, self.descent[1] - x)

    def sloped_box(self, part, x, y, z, material):
        corners = [(x[i], y[j], z[k] + self.ground_at(x[i])) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
        part.solid(corners, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], material)

    def build_long_descent(self):
        (start, end), length = self.descent, 25.0
        for number in range(round((end - start) / length)):
            span = start + number * length, start + (number + 1) * length
            bounds = self.next_wall("unseen")
            for y, z in (((-1.9, 1.9), (-0.4, 0)), ((-1.9, 1.9), (3.0, 3.4)), ((-1.9, -1.5), (0, 3.0)), ((1.5, 1.9), (0, 3.0))):
                self.sloped_box(bounds, span, y, z, "rock")
            self.rock.passage(f"Decor_Descent_{number + 1}", span, 1.5, 3.0, self.ground_at)
            works = self.part(f"Decor_DescentWorks_{number + 1}")
            for y in (-0.55, 0.55):
                self.sloped_box(works, span, (y - 0.04, y + 0.04), (0.03, 0.10), "iron")
            for step in range(20):
                x = span[0] + 0.6 + step * 1.25
                self.sloped_box(works, (x, x + 0.2), (-0.8, 0.8), (0, 0.04), "planks")
            for x in (span[0] + 4.0, span[0] + 16.5):
                for y in ((-1.52, -1.34), (1.34, 1.52)):
                    self.sloped_box(works, (x, x + 0.18), y, (0, 2.82), "planks")
                self.sloped_box(works, (x, x + 0.18), (-1.52, 1.52), (2.82, 3.0), "planks")
        doors = self.part("Solid_MineDoors")
        self.sloped_box(doors, (start - 0.2, start + 0.15), (-2.0, 2.0), (-0.2, 3.6), "planks")
        for height in (0.5, 1.5, 2.5):
            self.sloped_box(doors, (start + 0.15, start + 0.19), (-1.5, 1.5), (height, height + 0.12), "iron")
        for number, (x, side) in enumerate(self.torches, 1):
            self.build_torch(number, x, side)
        self.portal("Descent", "x", -6.2, 0, 3.0, 0, 3.0, "planks")

    def build_torch(self, number, x, side):
        floor = self.ground_at(x)
        torch = Ornaments(self.part(f"Decor_Torch_{number}"))
        torch.part.tube(((x, side * 1.9, floor + 1.65), (x, side * 1.22, floor + 1.75)), 0.022, 6, "iron")
        torch.part.tube(((x, side * 1.26, floor + 1.60), (x, side * 1.14, floor + 2.05)), 0.035, 8, "planks")
        torch.turned((x, side * 1.13, floor + 2.02), [(0.05, 0), (0.095, 0.08), (0.06, 0.22), (0.01, 0.38)], "flame", 8)

    def pieces(self, span):
        count = max(1, math.ceil((span[1] - span[0]) / self.longest_piece))
        edges = [span[0] + (span[1] - span[0]) * step / count for step in range(count + 1)]
        return list(zip(edges, edges[1:]))

    def next_wall(self, material):
        self.walls += 1
        return self.part(f"Solid_Bounds_{self.walls}" if material == "unseen" else f"Solid_Wall_{self.walls}")

    @staticmethod
    def surface(material):
        return "rock" if material == "unseen" else material

    def slab(self, x, y, z, material):
        for across in self.pieces(x):
            for along in self.pieces(y):
                self.next_wall(material).box(across, along, z, self.surface(material))

    def wall_x(self, x, y, z, material, openings=()):
        for piece in [x] if openings else self.pieces(x):
            Masonry(self.next_wall(material)).wall_along_x(piece, y, z, self.surface(material), openings)

    def wall_y(self, x, y, z, material, openings=()):
        for piece in [y] if openings else self.pieces(y):
            Masonry(self.next_wall(material)).wall_along_y(x, piece, z, self.surface(material), openings)

    def floor_and_roof(self, x, y, floor, height, ground="unseen", roof="unseen"):
        self.slab(x, y, (floor - self.thick, floor), ground)
        self.slab(x, y, (floor + height, floor + height + self.thick), roof)

    def cave(self, x, y, floor, height, openings=None, skip=(), roof="darkrock"):
        openings, thick = openings or {}, self.thick
        self.floor_and_roof(x, y, floor, height)
        tall = floor, floor + height
        for side, span in (("south", (y[0] - thick, y[0])), ("north", (y[1], y[1] + thick))):
            if side not in skip:
                self.wall_x((x[0] - thick, x[1] + thick), span, tall, "unseen", openings.get(side, ()))
        for side, span in (("west", (x[0] - thick, x[0])), ("east", (x[1], x[1] + thick))):
            if side not in skip:
                self.wall_y(span, (y[0], y[1]), tall, "unseen", openings.get(side, ()))
        self.rock.room(x, y, tall, openings, skip, roof=roof)

    def portal(self, name, axis, at, middle, width, floor, height, material, thick=0.3, deep=0.45):
        frame = self.part(f"Decor_Portal_{name}")
        left, right = middle - width / 2, middle + width / 2
        for span, z in (((left - thick, left), (floor, floor + height + thick)), ((right, right + thick), (floor, floor + height + thick)), ((left, right), (floor + height, floor + height + thick))):
            along = at - deep, at + deep
            frame.box(*((along, span) if axis == "x" else (span, along)), z, material)

    def build_mine(self):
        tunnel = -1.5, 1.5, 0, 3.0
        self.cave((-6.0, 10.0), (-6.0, 6.0), 0, 5.0, {"east": [tunnel], "west": [tunnel]})
        self.cave((10.0, 22.0), (-1.5, 1.5), 0, 3.0, {"north": [(*self.adit, 0, self.adit_height)]}, ("west", "east"))
        self.slab((21.4, 44.4), (-9.7, 9.7), (-0.4, 0), "stone")
        self.slab((22.0, 44.4), (-9.0, 9.0), (7.0, 7.4), "unseen")
        self.wall_y((21.6, 22.0), (-9.4, 9.4), (0, 7), "unseen", [tunnel])
        self.wall_y((44.0, 44.4), (-9.9, 9.9), (0, 7.7), "stone", [(*self.gate, 0, self.gate_height)])
        for y in ((9.0, 9.4), (-9.4, -9.0)):
            self.wall_x((22.0, 44.0), y, (0, 7), "unseen")
        self.rock.room((22.0, 44.0), (-9.0, 9.0), (0, 7.0), {"west": [tunnel]}, ("east", "floor"), roof="darkrock")
        self.portal("Tunnel", "x", 10.2, 0, 3.0, 0, 3.0, "planks")
        self.portal("Hall", "x", 21.8, 0, 3.0, 0, 3.0, "brick")
        self.portal("Adit", "y", 1.75, 13.7, 1.4, 0, self.adit_height, "planks", 0.14, 0.35)
        self.brick_repairs()

    def brick_repairs(self):
        repairs = self.part("Solid_BrickRepairs")
        for side in (-1, 1):
            wall = sorted((side * 8.72, side * 9.4))
            repairs.box((30.0, 34.0), wall, (0, 3.2), "brick")
            repairs.box((30.6, 32.8), wall, (3.2, 4.1), "brick")
        repairs.box((2.0, 5.0), (5.75, 6.5), (0, 2.4), "brick")
        repairs.box((2.4, 4.1), (5.75, 6.5), (2.4, 3.1), "brick")

    def build_adit(self):
        (west, east), high = self.adit, self.adit_height
        start, end = self.adit_end
        whole = lambda low, far: [(low, far, 0, high)]
        spacious, self.rock = self.rock, RockLining(self, 0.10, 0.06, 0.14, 0.6)
        self.cave((west, east), (1.9, 13.4), 0, high, {"east": whole(12.0, 13.4)}, ("south",))
        self.cave((east, start), (12.0, 13.4), 0, high, skip=("west", "east"))
        self.cave((start, end), (2.0, 13.4), 0, high, {"west": whole(12.0, 13.4)}, ("south",))
        self.rock = spacious
        self.slab((west, east), (1.5, 1.9), (-0.4, 0), "earth")
        self.slab((west, east), (1.5, 1.9), (high, high + 0.4), "rock")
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
        self.wall_y((foot, foot + 0.4), (-4.9, 4.9), (deep, 4), "ashstone", [(-2.0, 2.0, deep, -2.0)])
        self.slab((foot, foot + 0.4), (-2.0, 2.0), (deep - 0.4, deep), "stone")

    def build_gallery(self):
        deep, start = self.deep, self.stair_foot + 0.4
        self.cave((start, 74.4), (-4.0, 4.0), deep, 5.6, skip=("west", "east"))
        for number, x in enumerate((60.6, 63.4, 66.2, 69.0, 71.8), 1):
            self.rib(f"Decor_GalleryRib_{number}", x, 3.7, 5.1, 0.24)
        spine = Ornaments(self.part("Decor_GallerySpine"))
        for step in range(11):
            spine.ball((59.8 + step * 1.35, 0, -0.75), 0.42, "godbone")

    def build_crossroads(self):
        deep, high = self.deep, 3.6
        side_door, straight = (*self.side_door, deep, deep + high), (-2.0, 2.0, deep, deep + high)
        self.cave((74.4, 86.0), (-6.0, 6.0), deep, 6.5, {"west": [(-2.2, 2.2, deep, deep + 4.2)], "east": [straight], "north": [side_door], "south": [side_door]})
        self.cave((86.0, 90.4), (-2.0, 2.0), deep, high, skip=("west", "east"))
        self.cave(self.side_door, (6.0, 10.4), deep, high, skip=("south", "north"))
        self.cave(self.side_door, (-10.4, -6.0), deep, high, skip=("south", "north"))
        middle = sum(self.side_door) / 2
        width = self.side_door[1] - self.side_door[0]
        self.portal("Gallery", "x", 74.2, 0, 4.4, deep, 4.2, "stone", 0.35)
        self.portal("Heart", "x", 86.2, 0, 4.0, deep, high, "leyiron", 0.35)
        self.portal("Envoy", "y", 6.2, middle, width, deep, high, "brass", 0.35)
        self.portal("Choir", "y", -6.2, middle, width, deep, high, "godbone", 0.35)
        self.portal("HeartInside", "x", 90.2, 0, 4.0, deep, high, "stone", 0.35)
        self.portal("EnvoyInside", "y", 10.2, middle, width, deep, high, "brick", 0.35)
        self.portal("ChoirInside", "y", -10.2, middle, width, deep, high, "stone", 0.35)

    def build_envoy_chamber(self):
        deep = self.deep
        side_door = *self.side_door, deep, deep + 3.6
        self.cave((71.5, 88.5), (10.4, 23.0), deep, 5.0, {"south": [side_door]})
        works = self.part("Solid_BrickVault")
        works.box((73.5, 86.5), (22.45, 23.4), (deep, deep + 3.4), "brick")
        for x in (73.5, 79.7, 85.9):
            works.box((x, x + 0.6), (22.1, 22.45), (deep, deep + 3.7), "stone")
        carpet = self.part("Decor_EnvoyCarpet")
        carpet.box((76.8, 83.2), (13.5, 21.0), (deep, deep + 0.02), "blanket")
        for x in ((76.8, 76.95), (83.05, 83.2)):
            carpet.box(x, (13.5, 21.0), (deep + 0.02, deep + 0.03), "brass")
        desk = self.part("Solid_EnvoyDesk")
        desk.block((80.0, 20.4, deep), (2.6, 0.9, 0.82), "planks")
        desk.block((80.0, 20.4, deep + 0.82), (2.8, 1.05, 0.05), "bookleather")
        papers = self.part("Decor_EnvoyPapers")
        for x, y in ((79.4, 20.3), (80.0, 20.5), (80.7, 20.3)):
            papers.block((x, y, deep + 0.87), (0.26, 0.36, 0.012), "paper")
        chests = self.part("Solid_EnvoyChests")
        coins = Ornaments(self.part("Decor_EnvoyGold"))
        for x, y in ((74.6, 18.0), (74.6, 15.4), (85.4, 18.0), (85.4, 15.4)):
            chests.block((x, y, deep), (0.9, 1.3, 0.6), "planks")
            chests.block((x, y, deep + 0.6), (0.94, 1.34, 0.05), "brass")
            for _ in range(9):
                coins.ball((x + self.chance.uniform(-0.3, 0.3), y + self.chance.uniform(-0.45, 0.45), deep + 0.66), self.chance.uniform(0.07, 0.13), "brass", 8)

    def build_choir_chamber(self):
        deep = self.deep
        side_door = *self.side_door, deep, deep + 3.6
        self.cave((70.5, 88.0), (-28.0, -10.4), deep, 8.0, {"north": [side_door]})
        for number, y in enumerate((-14.0, -18.5, -23.0), 1):
            arc = [(79.3 + 8.0 * math.cos(math.pi * step / 14), y + 0.25 * math.sin(math.pi * step / 14), deep + 7.4 * math.sin(math.pi * step / 14) ** 0.8) for step in range(15)]
            self.part(f"Decor_ChoirRib_{number}").tube(arc, 0.36, 10, "godbone", smooth=True)
        dais = Ornaments(self.part("Decor_ChoirCircle"))
        dais.turned((80.0, -21.0, deep), [(2.6, 0), (2.6, 0.02), (2.35, 0.025), (0.02, 0.025)], "leyiron", 28)
        for number in range(9):
            angle = math.pi * (0.95 + 1.1 * number / 8)
            place = 80.0 + 4.6 * math.cos(angle), -21.0 + 4.6 * math.sin(angle), deep
            stone = Ornaments(self.part(f"Solid_ChoirStone_{number + 1}"))
            stone.turned(place, [(0.42, 0), (0.36, 1.0 + 0.2 * (number % 3)), (0.02, 1.7 + 0.3 * (number % 3))], "leyglow" if number % 3 == 1 else "rock", 6)

    def rib(self, name, x, half_width, height, radius):
        arc = [(x + 0.25 * math.sin(math.pi * step / 14), half_width * math.cos(math.pi * step / 14), self.deep + height * math.sin(math.pi * step / 14) ** 0.8) for step in range(15)]
        self.part(name).tube(arc, radius, 10, "godbone", smooth=True)

    def build_heart_chamber(self):
        deep = self.deep
        self.cave((90.4, 122.0), (-15.0, 15.0), deep, 12.0, {"west": [(-2.0, 2.0, deep, deep + 3.6)]})
        for number, x in enumerate((93.0, 98.0, 103.0, 108.0), 1):
            self.rib(f"Decor_GreatRib_{number}", x, 14.2, 11.2, 0.55)
        spine = Ornaments(self.part("Decor_GreatSpine"))
        for step in range(12):
            spine.ball((91.5 + step * 2.0, 0, 5.2), 0.85, "godbone", 12)
        self.build_skull()
        stone = Ornaments(self.part("Solid_HeartStone"))
        stone.turned((111.0, 0, deep), [(1.9, 0), (1.7, 0.35), (1.1, 0.75), (0.02, 0.75)], "leyiron", 12)
        heart = Ornaments(self.part("Decor_Heart"))
        heart.turned((111.0, 0, deep + 1.0), [(0.04, 0), (0.85, 1.1), (1.05, 1.9), (0.60, 3.0), (0.03, 4.1)], "leyglow", 7)
        for angle in range(5):
            turn = angle * 2 * math.pi / 5 + 0.4
            heart.turned((111.0 + 1.25 * math.cos(turn), 1.25 * math.sin(turn), deep + 0.45), [(0.22, 0), (0.28, 0.5), (0.02, 1.2 + 0.25 * (angle % 3))], "leyglow", 6)

    def build_skull(self):
        skull = Ornaments(self.part("Solid_GodSkull"))
        skull.ball((122.5, 0, 0.6), 6.4, "godbone", 26)
        for side in (-1, 1):
            skull.ball((119.2, side * 3.6, -1.6), 1.4, "godbone", 16)
        skull.part.box((116.6, 120.0), (-2.6, 2.6), (self.deep, -4.2), "godbone")
        sockets = Ornaments(self.part("Decor_GodEyes"))
        for side in (-1, 1):
            sockets.ball((117.4, side * 2.4, 1.0), 1.45, "iron", 16)
            sockets.ball((116.4, side * 2.35, 1.0), 0.55, "leyglow", 12)
        sockets.ball((116.4, 0, -1.4), 0.75, "iron", 10)
        teeth = self.part("Solid_GodTeeth")
        for step in range(7):
            y = -2.1 + step * 0.7
            teeth.box((116.3, 116.8), (y - 0.29, y + 0.29), (-5.0, -3.6), "godbone")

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
        for number, (x, y, size) in enumerate(((94.0, 9.5, 1.5), (96.5, -11.0, 1.9), (113.5, 11.0, 2.2), (115.0, -10.8, 2.4), (106.5, 13.2, 1.4), (72.6, -26.0, 1.5), (86.2, -26.4, 1.7)), 1):
            boulder = Ornaments(self.part(f"Solid_Boulder_{number}"))
            boulder.turned((x, y, self.deep), [(size * 0.8, 0), (size, size * 0.4), (size * 0.6, size * 0.95), (0.05, size * 1.1)], "rock", 7)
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
            wall = 4.1 if x < 74 else 15.1
            vein = Ornaments(self.part(f"Decor_Vein_{number}"))
            if abs(y) > 11 or x < 74:
                path = [(x + (step - 3) * 0.7, side * (wall - 0.03), self.deep + 0.6 + step * 0.55 + 0.3 * (step % 2)) for step in range(7)]
                vein.part.tube(path, 0.16, 6, "leyglow")
            for spike in range(4):
                vein.turned((x + self.chance.uniform(-1.0, 1.0), side * (wall - self.chance.uniform(0.35, 0.8)) if wall == 4.1 or abs(y) > 11 else y + self.chance.uniform(-0.7, 0.7), self.deep), [(0.16, 0), (0.20, 0.3), (0.01, self.chance.uniform(0.7, 1.5))], "leyglow", 6)

    def place_markers(self):
        deep = self.deep
        self.marker("Start_Player", (-203.0, 0, self.ground_at(-203.0)), -90)
        self.marker("Start_Mine", (-3.5, 0, 0), -90)
        for number, (x, side) in enumerate(self.torches, 1):
            self.marker(f"Light_Torch_{number}", (x, side * 0.85, self.ground_at(x) + 2.15))
        for number, torch in enumerate(self.dog_torches, 1):
            x, side = self.torches[torch]
            self.marker(f"TorchDog_{number}", (x, side * 0.5, self.ground_at(x)), 90)
        self.marker("Seat", (41.6, 0, 0), 90)
        for number, (x, y, heading) in enumerate(((39.4, -1.9, 90), (39.4, 1.9, 90), (31.6, -5.0, 80), (32.4, 5.4, 100), (26.0, 1.8, 90)), 1):
            self.marker(f"Guard_{number}", (x, y, 0), heading)
        self.marker("Winch", (43.45, 2.55, 1.2))
        self.marker("GateFar", (46.0, 0, 0), -90)
        self.marker("StairTop", (self.stair_top + 0.15, 0, 0))
        self.marker("StairFoot", (self.stair_foot + 0.5, 0, deep))
        self.marker("Choir", (80.0, -21.0, deep), 0)
        self.marker("Heart", (111.0, 0, deep + 1.4))
        self.marker("Envoy", (80.0, 18.6, deep), 180)
        self.marker("Bell", (98.0, -4.5, deep), 60)
        self.marker("Crossroads", (80.0, 0, deep))
        for number, (x, y, heading) in enumerate(((75.4, -15.4, -120), (74.6, -17.6, -100), (84.8, -16.0, 110)), 1):
            self.marker(f"Brother_{number}", (x, y, deep), heading)
        for number, (x, y, floor, heading) in enumerate(((5.6, -2.8, 0, 100), (28.6, 7.2, 0, 200), (19.0, -1.0, 0, 90), (61.8, -2.4, deep, -80), (65.0, 2.6, deep, -100), (69.8, -2.7, deep, -90), (72.6, 2.3, deep, -95), (84.4, 4.4, deep, 120), (72.6, -21.0, deep, -90)), 1):
            self.marker(f"Statue_{number}", (x, y, floor), heading)
        for number, (x, y, floor) in enumerate(self.braziers, 1):
            self.marker(f"Light_{number}", (x, y, floor + 1.7))
        for number, place in enumerate((*self.veins, *self.lone_glows), 1):
            self.marker(f"Light_Ley_{number}", place)
        self.marker("Light_Ley_Adit", (30.0, 12.7, 0.9))
        self.marker("Light_Ley_AditEnd", (47.3, 7.0, 0.9))

    def place_ways(self):
        upper = [(-3.0, 0.0), (2.0, 0.0), (2.0, -4.0), (7.0, 0.0), (12.4, 0.0), (18.0, 0.0), (23.4, 0.0)]
        upper += [(x, y) for x in (25.0, 29.4, 33.0, 37.0, 41.0) for y in (-6.2, 0.4, 6.4)] + [(42.8, 0.0), (42.8, 1.8), (46.0, 0.0), (49.0, 0.0)]
        lower = [(59.6, 0.0), (64.0, 0.0), (69.0, 0.0), (75.6, 0.0), (80.0, 0.0), (80.0, 8.0), (80.0, 12.5), (80.0, -8.0), (80.0, -13.0), (85.0, 0.0), (91.6, 0.0)] + [(x, y) for x in (95.5, 101.0, 107.0) for y in (-6.0, 5.6)]
        for index, (x, y, floor) in enumerate([(x, y, 0.0) for x, y in upper] + [(x, y, self.deep) for x, y in lower], 1):
            self.marker(f"Way_{index}", (x, y, floor))


if __name__ == "__main__":
    builder = DeepvaultBuilder()
    builder.build()
    builder.save()
