import math
import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = str(folder), str(folder.parents[2])

import bpy
from mathutils import Vector

from ballroom import Ballroom
from feast import Feast
from game.modelling.level_builder import LevelBuilder
from game.modelling.masonry import Masonry
from game.modelling.ornaments import Ornaments
from game.modelling.palace_materials import PalaceMaterials
from game.modelling.pictures import Pictures
from royal_bedroom import RoyalBedroom
from study import Study
from wagon import ParkedWagon


class NightOfMasksBuilder(LevelBuilder):
    def __init__(self):
        super().__init__(folder, "NightOfMasks")
        self.materials.materials |= PalaceMaterials(self.materials).materials
        pictures = Pictures(folder / "resources", self.materials)
        self.materials.materials |= {
            "ceilingpainting": pictures.material("ceiling.png", (2048, 1024), 0.85),
            "grunwald": pictures.material("battle_of_grunwald.png", (2048, 1024), 0.70),
            "monalisa": pictures.material("mona_lisa.png", (1024, 2048), 0.70),
            "pearlgirl": pictures.material("girl_with_pearl.png", (1024, 1024), 0.70),
        }
        self.skin = 0.25
        self.palace, self.palace_height = ((-7.5, 48.5), (-0.5, 24.5)), 10.0
        self.town = (-42.0, 64.0), (-39.0, 43.0)
        self.park_north = 33.0
        self.garden = (-24.0, 54.0), (-28.0, -0.5)
        self.gate = 4.5, 7.5
        self.rooms = {
            "Ballroom": ((0.0, 48.0), (0.0, 12.0)),
            "Foyer": ((-7.0, -0.5), (2.0, 10.0)),
            "Hall": ((0.0, 40.0), (12.5, 15.5)),
            "Bedroom": ((2.0, 12.0), (16.0, 24.0)),
            "Study": ((12.5, 24.0), (16.0, 22.0)),
            "Passage": ((12.5, 24.0), (22.5, 23.7)),
            "ShortHall": ((24.5, 27.5), (16.0, 24.0)),
            "Kitchen": ((28.0, 38.0), (16.0, 24.0)),
        }
        self.hall_height = 5.6
        self.crawl = 22.65, 23.55, 0.0, 1.42

    def build(self):
        self.build_grounds()
        self.build_palace_shell()
        self.build_rooms()
        self.build_doors()
        self.build_wardrobes()
        Ballroom(self).build()
        Feast(self).build()
        RoyalBedroom(self).build()
        Study(self).build()
        self.build_foyer()
        self.build_hall()
        self.build_passage()
        self.build_short_hall()
        self.build_kitchen()
        self.build_garden()
        self.build_forecourt()
        self.build_town()
        self.place_people()
        self.place_lights()
        self.place_ways()
        self.create_parts()

    def room(self, name, height, wall, floor, ceiling, **openings):
        (west, east), (south, north) = self.rooms[name]
        skin = self.skin
        shell = Masonry(self.part(f"Solid_{name}_Walls"))
        shell.wall_along_x((west - skin, east + skin), (south - skin, south), (0, height), wall, openings.get("south", ()))
        shell.wall_along_x((west - skin, east + skin), (north, north + skin), (0, height), wall, openings.get("north", ()))
        shell.wall_along_y((west - skin, west), (south, north), (0, height), wall, openings.get("west", ()))
        shell.wall_along_y((east, east + skin), (south, north), (0, height), wall, openings.get("east", ()))
        self.part(f"Solid_{name}_Floor").box((west - skin, east + skin), (south - skin, north + skin), (-0.4, 0.0), floor)
        if ceiling:
            self.part(f"Solid_{name}_Ceiling").box((west - skin, east + skin), (south - skin, north + skin), (height, height + 0.1), ceiling)

    def build_rooms(self):
        self.room("Ballroom", 9.4, "creammarble", "parquet", None, south=[(16.3, 18.7, 0, 3.4)], north=[(6.7, 8.3, 0, 2.8), (31.7, 33.3, 0, 2.8)], west=[(4.5, 7.5, 0, 3.2)])
        self.room("Foyer", 5.0, "creammarble", "whitemarble", "creampaint", west=[(5.4, 6.6, 0, 2.25)], east=[(4.5, 7.5, 0, 3.2)])
        self.room("Hall", self.hall_height, "wallsilk", "parquet", "creampaint", south=[(6.7, 8.3, 0, 2.8), (31.7, 33.3, 0, 2.8)], north=[(8.8, 10.0, 0, 2.25), (17.4, 18.6, 0, 2.25), (34.4, 35.6, 0, 2.25)])
        self.room("Bedroom", 5.0, "wallsilk", "parquet", "creampaint", south=[(8.8, 10.0, 0, 2.25)], east=[self.crawl])
        self.room("Study", 4.0, "mahogany", "parquet", "mahogany", south=[(17.4, 18.6, 0, 2.25)])
        self.room("Passage", 1.42, "brick", "stone", "planks", west=[self.crawl], east=[self.crawl])
        self.room("ShortHall", 3.2, "limewash", "tiles", "planks", north=[(25.4, 26.6, 0, 2.25)], west=[self.crawl], east=[(18.4, 19.6, 0, 2.25)])
        self.room("Kitchen", 3.6, "limewash", "tiles", "planks", south=[(34.4, 35.6, 0, 2.25)], west=[(18.4, 19.6, 0, 2.25)])

    def build_doors(self):
        doors = {
            "Front": (-7.25, 6.0, 90), "Bedroom": (9.4, 15.75, 0), "Study": (18.0, 15.75, 0),
            "Service": (35.0, 15.75, 0), "Kitchen": (27.75, 19.0, 90), "Rear": (26.0, 24.25, 0),
        }
        for name, (x, y, heading) in doors.items():
            self.marker(f"PalaceDoor_{name}", (x, y, 0), heading)
            leaf = self.part(f"Solid_PalaceDoor_{name}")
            fine = name in ("Front", "Bedroom", "Study")
            across = heading == 0
            span = lambda low, high, deep: ((x + low, x + high), (y - deep, y + deep)) if across else ((x - deep, x + deep), (y + low, y + high))
            leaf.box(*span(-0.59, 0.59, 0.045), (0.01, 2.23), "mahogany" if fine else "planks")
            for low, high in ((-0.47, -0.05), (0.05, 0.47)):
                for bottom, top in ((0.20, 0.95), (1.15, 2.05)):
                    leaf.box(*span(low, high, 0.060), (bottom, top), "creampaint" if fine else "crate")
            leaf.box(*span(-0.52, -0.44, 0.10), (1.02, 1.08), "gilt" if fine else "iron")

    def build_wardrobes(self):
        for number, (x, out) in enumerate(((24.5, 1), (12.0, -1)), 1):
            pivot, free = 22.05, 23.68
            self.marker(f"Wardrobe_{number}", (x, pivot, 0), 0)
            self.marker(f"WardrobeHandle_{number}", (x + out * 0.35, 23.1, 1.0))
            body = self.part(f"Solid_Wardrobe_{number}")
            near, far = sorted((x + out * 0.02, x + out * 0.60))
            body.box((near, far), (pivot, free), (0.0, 2.25), "mahogany")
            trim = "gilt" if number == 2 else "darkgreywood"
            front = x + out * 0.60
            slim = lambda low, high: tuple(sorted((front + out * low, front + out * high)))
            for low, high in ((pivot + 0.06, pivot + 0.79), (pivot + 0.84, free - 0.06)):
                body.box(slim(0, 0.025), (low, high), (0.32, 2.08), "mahogany")
                body.box(slim(0.025, 0.035), (low + 0.10, high - 0.10), (0.46, 1.94), trim)
                body.box(slim(0.035, 0.045), (low + 0.14, high - 0.14), (0.50, 1.90), "mahogany")
            body.box(tuple(sorted((x + out * 0.02, x + out * 0.68))), (pivot - 0.05, free + 0.05), (2.25, 2.36), trim)
            scratch = self.part(f"Decor_WardrobeScratch_{number}")
            for radius in (1.45, 1.55, 1.62):
                points = [(x + out * radius * math.sin(turn), pivot + radius * math.cos(turn), 0.004) for turn in (0.35 + step * 0.07 for step in range(15))]
                scratch.tube(points, 0.006, 4, "crumb")

    def build_palace_shell(self):
        (west, east), (south, north) = self.palace
        skin, top = self.skin, self.palace_height
        for name, along, y, openings in (("South", (west, east), (south, south + skin), [(16.3, 18.7, 0, 3.4)]), ("North", (west, east), (north - skin, north), [(25.4, 26.6, 0, 2.25)])):
            Masonry(self.part(f"Solid_Facade{name}")).wall_along_x(along, y, (0, top), "ochreplaster", openings)
        Masonry(self.part("Solid_FacadeWest")).wall_along_y((west, west + skin), (south + skin, north - skin), (0, top), "ochreplaster", [(5.4, 6.6, 0, 2.25)])
        Masonry(self.part("Solid_FacadeEast")).wall_along_y((east - skin, east), (south + skin, north - skin), (0, top), "ochreplaster")
        self.part("Decor_PalaceRoof").gable_roof((west, east), (south, north), top, top + 4.5, "roof", "ochreplaster")
        trim = self.part("Decor_FacadeTrim")
        for low, high, grown in ((0.0, 0.5, 0.10), (5.3, 5.6, 0.14), (9.5, 10.0, 0.30)):
            for x, y in (((west - grown, 16.2), (south - grown, south)), ((18.8, east + grown), (south - grown, south)), ((west - grown, 25.3), (north, north + grown)), ((26.7, east + grown), (north, north + grown)), ((west - grown, west), (south, 5.2)), ((west - grown, west), (6.8, north)), ((east, east + grown), (south, north))):
                trim.box(x, y, (low, high), "whitemarble")
        for x in (16.0, 25.2):
            if x < 20:
                trim.box((16.2, 18.8), (south - 0.30, south), (9.5, 10.0), "whitemarble")
                trim.box((16.2, 18.8), (south - 0.14, south), (5.3, 5.6), "whitemarble")
            else:
                trim.box((25.3, 26.7), (north, north + 0.30), (9.5, 10.0), "whitemarble")
        along, sideways = Vector((1, 0, 0)), Vector((0, 1, 0))
        south_windows = Ornaments(self.part("Decor_FacadeSouthWindows"))
        north_windows = Ornaments(self.part("Decor_FacadeNorthWindows"))
        west_windows = Ornaments(self.part("Decor_FacadeWestWindows"))
        for step in range(11):
            x = -4.5 + step * 5.0
            if abs(x - 17.5) > 3 and x < east - 1:
                south_windows.arched_window((x, south, 0), along, Vector((0, -1, 0)), 1.9, 3.4, 0.9, "warmglass")
            if x < east - 1:
                south_windows.arched_window((x, south, 0), along, Vector((0, -1, 0)), 1.5, 8.0, 6.3, "warmglass")
                north_windows.arched_window((x, north, 0), along, Vector((0, 1, 0)), 1.4, 8.0, 6.3, "warmglass")
                if abs(x - 26) > 2:
                    north_windows.arched_window((x, north, 0), along, Vector((0, 1, 0)), 1.4, 3.2, 1.5, "warmglass" if step % 2 else "moonglass")
        for y in (1.5, 11.5, 16.0, 21.0):
            west_windows.arched_window((west, y, 0), sideways, Vector((-1, 0, 0)), 1.8, 3.4, 0.9, "warmglass")
        for y in (1.5, 6.0, 11.5, 16.0, 21.0):
            west_windows.arched_window((west, y, 0), sideways, Vector((-1, 0, 0)), 1.5, 8.0, 6.3, "warmglass")
        porch = Ornaments(self.part("Solid_Porch"))
        for y in (4.4, 7.6):
            porch.turned((west - 1.6, y, 0), [(0.34, 0), (0.34, 0.25), (0.24, 0.32), (0.22, 2.0), (0.19, 3.3), (0.32, 3.5)], "whitemarble")
        porch.part.box((west - 2.1, west), (3.8, 8.2), (3.5, 3.9), "whitemarble")
        porch.part.box((west - 0.10, west), (5.25, 5.40), (0, 2.4), "whitemarble")
        porch.part.box((west - 0.10, west), (6.60, 6.75), (0, 2.4), "whitemarble")

    def build_grounds(self):
        (west, east), (south, north) = self.town
        gate_x, garden_south = self.garden[0][0], self.garden[1][0]
        Masonry(self.part("Solid_Street")).floor((west, gate_x), (south, north), (-0.4, 0), "cobble")
        self.part("Solid_SouthStreet").box((gate_x, east), (south, garden_south), (-0.4, 0), "cobble")
        self.part("Solid_NorthStreet").box((gate_x, east), (self.park_north, north), (-0.4, 0), "cobble")
        self.part("Solid_EastStreet").box((self.garden[0][1], east), (garden_south, self.park_north), (-0.4, 0), "cobble")
        east, north = self.garden[0][1], self.park_north
        self.part("Solid_Lawn").box((gate_x, east), (garden_south, -4.0), (-0.4, 0), "lawn")
        self.part("Solid_LawnNorth").box((-7.5, east), (-4.0, -0.5), (-0.4, 0), "lawn")
        self.part("Solid_LawnEast").box((48.5, east), (-0.5, 12.0), (-0.4, 0), "lawn")
        self.part("Solid_ForecourtGround").box((gate_x, -7.5), (-4.0, north), (-0.4, 0), "gravel")
        self.part("Solid_YardGround").box((-7.5, east), (24.5, north), (-0.4, 0), "gravel")
        self.part("Solid_YardEastGround").box((48.5, east), (12.0, 24.5), (-0.4, 0), "gravel")
        walls = Masonry(self.part("Solid_ParkWalls"))
        walls.wall_along_x((gate_x, east), (garden_south - 0.3, garden_south), (0, 2.6), "stone")
        walls.wall_along_y((gate_x - 0.3, gate_x), (garden_south - 0.3, north), (0, 2.9), "stone", [(*self.gate, 0, 2.9)])
        walls.wall_along_y((east, east + 0.3), (garden_south - 0.3, north), (0, 2.9), "stone")
        walls.wall_along_x((gate_x - 0.3, east + 0.3), (north, north + 0.3), (0, 2.9), "stone")
        walls.wall_along_x((gate_x, -7.5), (-4.0, -3.7), (0, 2.9), "stone")
        walls.wall_along_x((48.5, east), (12.0, 12.3), (0, 2.9), "stone")
        gate = Ornaments(self.part("Solid_GatePosts"))
        for y in self.gate:
            side = -0.35 if y == self.gate[0] else 0.35
            gate.part.block((gate_x - 0.15, y + side, 0), (0.7, 0.7, 3.4), "whitemarble")
            gate.ball((gate_x - 0.15, y + side, 3.72), 0.32, "gilt")
        ParkedWagon(self, garden_south - 0.3).build()
        self.build_garden_bars()
        self.part("Solid_Compost").box((-15.0, -12.8), (garden_south + 0.02, garden_south + 1.7), (0, 1.25), "straw")
        self.part("Solid_EscapeCrateSmall").box((-14.5, -13.4), (garden_south + 1.74, garden_south + 2.8), (0, 0.62), "crate")
        self.part("Solid_EscapeCrateTall").box((-12.76, -11.6), (garden_south + 0.02, garden_south + 1.2), (0, 1.92), "crate")

    def build_garden_bars(self):
        x, south, north, top = -7.6, -3.7, -0.5, 2.9
        bars = Ornaments(self.part("Solid_GardenBars"))
        for y in (south + 0.08, north - 0.08):
            bars.part.box((x - 0.08, x + 0.08), (y - 0.08, y + 0.08), (0, top + 0.1), "iron")
            bars.ball((x, y, top + 0.19), 0.11, "gilt")
        for height in (0.14, 0.55, 1.6, top - 0.25):
            bars.part.box((x - 0.022, x + 0.022), (south, north), (height - 0.04, height + 0.04), "iron")
        count = 20
        for step in range(1, count):
            y = south + step * (north - south) / count
            bars.turned((x, y, 0), [(0.018, 0), (0.018, top - 0.10), (0.042, top), (0.004, top + 0.18)], "iron", 6)

    def build_garden(self):
        hedges = (
            ((-22.0, 4.0), (-22.5, -21.5)), ((7.0, 28.0), (-22.5, -21.5)),
            ((-18.0, 12.0), (-15.5, -14.5)), ((15.0, 40.0), (-15.5, -14.5)),
            ((-22.0, 10.0), (-9.0, -8.0)), ((25.0, 51.0), (-9.0, -8.0)),
            ((11.2, 12.0), (-13.0, -6.5)), ((23.0, 23.8), (-13.0, -6.5)),
        )
        for number, (x, y) in enumerate(hedges, 1):
            self.part(f"Solid_Hedge_{number}").box(x, y, (0, 1.75), "hedge")
        fountain = Ornaments(self.part("Solid_Fountain"))
        fountain.turned((17.5, -11.0, 0), [(1.7, 0), (1.7, 0.45), (1.55, 0.50), (1.45, 0.42), (0.3, 0.40), (0.22, 1.3), (0.8, 1.55), (0.75, 1.62), (0.15, 1.6), (0.10, 2.1)], "whitemarble", 24)
        terrace = self.part("Solid_Terrace")
        terrace.box((12.0, 23.0), (-5.5, -0.5), (0, 0.03), "whitemarble")
        rail = Ornaments(self.part("Solid_TerraceRail"))
        for start, end in ((12.0, 15.8), (19.2, 23.0)):
            rail.part.box((start, end), (-5.5, -5.25), (0.80, 0.92), "whitemarble")
            for step in range(9):
                rail.turned((start + 0.2 + step * (end - start - 0.4) / 8, -5.38, 0.03), [(0.08, 0), (0.05, 0.10), (0.09, 0.32), (0.05, 0.60), (0.08, 0.77)], "whitemarble", 8)
        posts = Ornaments(self.part("Decor_GardenLamps"))
        for x, y in self.garden_lamps():
            posts.part.tube(((x, y, 0), (x, y, 2.5)), 0.05, 8, "iron")
            posts.ball((x, y, 2.66), 0.15, "warmglass")

    def garden_lamps(self):
        return ((-8.0, -18.5), (20.0, -18.5), (4.0, -11.5), (30.0, -11.5), (13.0, -4.6), (22.0, -4.6), (0.0, -4.5), (36.0, -20.0), (47.0, -12.0))

    def build_forecourt(self):
        torches = Ornaments(self.part("Decor_ForecourtLamps"))
        for x, y in self.forecourt_lamps():
            torches.part.tube(((x, y, 0), (x, y, 2.3)), 0.06, 8, "iron")
            torches.ball((x, y, 2.45), 0.15, "warmglass")
        yard = self.part("Solid_YardGoods")
        for x, y, size in ((20.5, 25.3, (1.2, 0.9, 0.9)), (21.8, 25.2, (0.9, 0.8, 0.7)), (30.0, 25.4, (1.4, 1.0, 1.0)), (32.0, 25.3, (0.8, 0.8, 1.3)), (-3.0, 25.5, (1.6, 1.0, 1.1))):
            yard.block((x, y, 0), size, "crate")
        for x in (33.4, 34.3):
            Ornaments(yard).turned((x, 25.3, 0), [(0.30, 0), (0.38, 0.45), (0.30, 0.95)], "planks", 12)
        carpet = self.part("Decor_ForecourtCarpet")
        carpet.box((-22.0, -7.6), (5.2, 6.8), (0, 0.012), "redvelvet")

    def forecourt_lamps(self):
        return ((-22.5, 3.2), (-22.5, 8.8), (-10.5, 3.0), (-10.5, 9.0), (-14.0, 24.0), (8.0, 28.0), (28.5, 27.0))

    def build_town(self):
        (west, east), (south, north) = self.town
        backs = Masonry(self.part("Solid_TownWest"))
        backs.wall_along_y((west - 0.5, west), (south, north), (0, 9.0), "brick")
        Masonry(self.part("Solid_TownSouth")).wall_along_x((west, east), (south - 0.5, south), (0, 9.0), "brick")
        far = Masonry(self.part("Solid_TownNorth"))
        far.wall_along_x((west, east), (north, north + 0.5), (0, 9.0), "brick")
        far.wall_along_y((east, east + 0.5), (south, north), (0, 9.0), "brick")
        windows = self.part("Decor_TownWindows")
        beams = self.part("Decor_TownBeams")
        for step in range(12):
            y = south + 4 + step * 6.3
            for height in (1.6, 4.6):
                for x in ((west, west + 0.04), (east - 0.04, east)):
                    windows.box(x, (y, y + 0.9), (height, height + 1.2), "warmglass" if (step + int(height) + (x[0] > 0)) % 3 else "moonglass")
            for x in ((west, west + 0.12), (east - 0.12, east)):
                beams.box(x, (y - 2.2, y - 1.9), (0, 9.0), "planks")
        for step in range(17):
            x = west + 3 + step * 6.2
            for height in (1.6, 4.6):
                for y in ((south, south + 0.04), (north - 0.04, north)):
                    windows.box((x, x + 0.9), y, (height, height + 1.2), "warmglass" if (step + int(height) + (y[0] > 0)) % 4 else "moonglass")
            for y in ((south, south + 0.12), (north - 0.12, north)):
                beams.box((x - 2.2, x - 1.9), y, (0, 9.0), "planks")
        for x, y in self.street_lamps():
            beams.tube(((x, y, 0), (x, y, 2.6)), 0.06, 8, "iron")
            Ornaments(beams).ball((x, y, 2.75), 0.15, "warmglass")

    def street_lamps(self):
        return (-34.0, 9.5), (-30.0, -14.0), (-20.0, -34.0), (8.0, -34.0), (36.0, -34.0), (59.4, -14.0), (59.4, 14.0), (40.0, 38.0), (10.0, 38.0), (-16.0, 38.0)

    def build_foyer(self):
        x, y = self.rooms["Foyer"]
        decor = Ornaments(self.part("Decor_Foyer_Trim"))
        decor.cornice(x, y, 5.0, 0.30)
        for left in (-6.6, -4.6, -2.6):
            for wall, out in ((y[0], Vector((0, 1, 0))), (y[1], Vector((0, -1, 0)))):
                decor.panel((left, wall, 0.9), Vector((1, 0, 0)), out, 1.7, 3.0)
        for px in (-5.6, -1.7):
            decor.sconce((px, y[0], 2.3), (0, 1))
            decor.sconce((px, y[1], 2.3), (0, -1))
        Ornaments(self.part("Decor_Foyer_Chandelier")).chandelier((-3.75, 6.0, 3.1), 5.0, 0.7, 2, 10)

    def build_hall(self):
        x, y = self.rooms["Hall"]
        for number, (west, east) in enumerate(((0.0, 12.7), (12.7, 25.4), (25.4, 40.0)), 1):
            decor = Ornaments(self.part(f"Decor_Hall_Trim_{number}"))
            decor.part.box((west + (0.8 if number == 1 else 0), east - (0.8 if number == 3 else 0)), (13.3, 14.7), (0, 0.012), "redvelvet")
            for low, high, deep in ((self.hall_height - 0.35, self.hall_height, 0.16), (0.0, 0.14, 0.04)):
                decor.part.box((west, east), (y[1] - deep, y[1]), (low, high), "gilt" if high > 1 else "mahogany")
        trim = Ornaments(self.part("Decor_Hall_Panels"))
        for left, right in ((0.4, 3.0), (3.4, 6.2), (11.0, 13.6), (14.0, 16.8), (36.6, 39.4)):
            trim.panel((left, y[1], 0.9), Vector((1, 0, 0)), Vector((0, -1, 0)), right - left, 2.8)
        for left, right in ((0.4, 3.0), (9.4, 12.0), (12.4, 15.0), (15.4, 18.0), (18.4, 21.0), (21.4, 24.0), (24.4, 27.0), (27.4, 30.0), (34.4, 37.0)):
            trim.panel((left, y[0], 0.9), Vector((1, 0, 0)), Vector((0, 1, 0)), right - left, 2.8)
        for px in (4.8, 12.3, 20.2, 33.4):
            trim.sconce((px, y[1], 2.4), (0, -1))
        trim.sconce((27.2, y[0], 2.4), (0, 1))
        width, height, (sharp_width, sharp_height) = 9.87, 4.26, (1253, 566)
        trimmed = (1 - sharp_width / sharp_height * height / width) / 2
        painting = Ornaments(self.part("Decor_Hall_BattleOfGrunwald"))
        painting.framed(Vector((21.7, y[1], 0.55)), Vector((1, 0, 0)), Vector((0, -1, 0)), width, height, "grunwald", 2.0, max(0.0, trimmed))

    def build_passage(self):
        dust = self.part("Decor_Passage_Beams")
        for step in range(7):
            x = 13.4 + step * 1.6
            dust.box((x, x + 0.12), (22.5, 23.7), (1.34, 1.42), "planks")
            for y in (22.5, 23.64):
                dust.box((x, x + 0.12), (y, y + 0.06), (0, 1.34), "planks")

    def build_short_hall(self):
        goods = self.part("Decor_ShortHall_Goods")
        for y in (16.6, 17.2, 17.8):
            goods.box((24.52, 24.62), (y, y + 0.08), (1.5, 1.58), "iron")
            goods.box((24.62, 24.72), (y - 0.18, y + 0.26), (0.7, 1.5), "blanket")
        self.part("Solid_ShortHall_Bench").block((26.9, 16.6, 0), (0.9, 0.45, 0.46), "planks")
        lamp = Ornaments(goods)
        lamp.sconce((26.0, 16.0, 2.0), (0, 1), 1)

    def build_kitchen(self):
        (west, east), (south, north) = self.rooms["Kitchen"]
        hearth = self.part("Solid_Kitchen_Hearth")
        hearth.box((31.0, 31.4), (north - 0.9, north), (0, 2.0), "brick")
        hearth.box((33.4, 33.8), (north - 0.9, north), (0, 2.0), "brick")
        hearth.box((30.9, 33.9), (north - 1.0, north), (2.0, 3.6), "brick")
        fire = Ornaments(self.part("Decor_Kitchen_Fire"))
        for x in (32.0, 32.4, 32.8):
            fire.part.tube(((x - 0.35, north - 0.55, 0.10), (x + 0.35, north - 0.35, 0.12)), 0.07, 8, "crate")
            fire.turned((x, north - 0.45, 0.15), [(0.10, 0), (0.16, 0.14), (0.07, 0.36), (0.005, 0.60)], "flame", 8)
        fire.turned((32.4, north - 0.45, 0.80), [(0.10, 0), (0.30, 0.08), (0.34, 0.26), (0.28, 0.40)], "iron")
        fire.part.tube(((31.2, north - 0.45, 1.45), (33.6, north - 0.45, 1.45)), 0.025, 6, "iron")
        fire.part.tube(((32.4, north - 0.45, 1.20), (32.4, north - 0.45, 1.45)), 0.015, 6, "iron")
        table = self.part("Solid_Kitchen_Table")
        table.block((33.0, 20.2, 0.80), (3.4, 1.2, 0.08), "planks")
        for x in (31.5, 34.5):
            for y in (19.75, 20.65):
                table.block((x, y, 0), (0.12, 0.12, 0.80), "planks")
        self.serve("chicken", (32.2, 20.2, 0.88))
        self.serve("bread", (33.2, 20.0, 0.88))
        self.serve("sausage", (34.0, 20.4, 0.88))
        shelves = self.part("Solid_Kitchen_Shelves")
        shelves.box((east - 0.45, east), (17.6, 22.6), (0, 0.9), "planks")
        jars = Ornaments(self.part("Decor_Kitchen_Jars"))
        for height in (1.45, 2.05):
            jars.part.box((east - 0.32, east), (17.6, 22.6), (height - 0.05, height), "planks")
            for step in range(9):
                jars.turned((east - 0.17, 17.9 + step * 0.55, height), [(0.08, 0), (0.10, 0.12), (0.06, 0.22), (0.07, 0.25)], "steel" if step % 3 else "brick", 10)
        jars.part.tube(((29.0, 21.4, 2.6), (30.6, 21.4, 2.6)), 0.02, 6, "iron")
        for step in range(4):
            jars.turned((29.2 + step * 0.42, 21.4, 2.10), [(0.13, 0), (0.15, 0.12), (0.15, 0.16)], "brass", 12)
            jars.part.tube(((29.2 + step * 0.42, 21.4, 2.26), (29.2 + step * 0.42, 21.4, 2.6)), 0.008, 4, "iron")

    def place_people(self):
        self.marker("Start_Player", (-38.0, 6.0, 0), -90)
        self.marker("ArrivalEnd", (-33.6, 6.0, 0))
        self.marker("Tessaly", (-31.6, 5.2, 0), 80)
        self.marker("KoobahStreet", (-31.4, 7.0, 0), 105)
        self.marker("KoobahInside", (27.0, 20.7, 0), 0)
        self.marker("RearDoor", (26.0, 24.6, 0))
        for number, y in enumerate((3.6, 8.4), 1):
            self.marker(f"GateGuard_{number}", (-23.0, y, 0), 90)
        for number, (x, y, heading) in enumerate(((-12.0, -11.8, 90), (2.0, -18.5, 90), (25.0, -18.5, 90), (9.6, -11.5, 90)), 1):
            self.marker(f"GardenGuard_{number}", (x, y, 0), heading)
        for number, (x, y, heading) in enumerate(((44.2, 2.3, 90), (44.2, 9.7, 90), (0.9, 3.2, -90), (0.9, 8.8, -90)), 1):
            self.marker(f"BallGuard_{number}", (x, y, 0), heading)
        self.marker("HallGuard_1", (19.6, 14.9, 0), 180)
        self.marker("NinthBell", (16.9, 19.9, 0), -98)
        for number, (x, y, heading) in enumerate(((44.0, 18.0, 0), (45.2, 18.0, 0), (42.8, 18.0, 0)), 1):
            self.marker(f"DukeWaiting_{number}", (x, y, 0), heading)
        for number, (x, y) in enumerate(((-4.0, 3.4), (-5.4, 3.2), (-2.6, 3.2)), 1):
            self.marker(f"DukeArrival_{number}", (x, y, 0), -40)
        for number, (x, y, heading) in enumerate(((19.2, 6.0, -90), (24.4, 9.0, -90), (23.8, 3.4, -90), (19.0, 8.6, 90)), 1):
            self.marker(f"DukeStation_{number}", (x, y, 0), heading)
        self.marker("Envoy", (36.9, 9.8, 0), -90)
        self.marker("Synod", (38.2, 9.8, 0), 90)
        couples = ((6.0, 4.0), (6.4, 8.4), (11.5, 6.0), (16.0, 3.6), (16.4, 8.6), (22.0, 6.0), (26.5, 3.8), (27.0, 8.4))
        for number, (x, y) in enumerate(couples, 1):
            self.marker(f"GuestLord_{number}", (x, y - 0.55, 0), 0)
            self.marker(f"GuestLady_{number}", (x, y + 0.55, 0), 180)
        for number, (x, y, heading) in enumerate(((32.4, 22.0, 0), (31.0, 19.2, -20)), 1):
            self.marker(f"Cook_{number}", (x, y, 0), heading)

    def place_lights(self):
        for number, x in enumerate((5.0, 15.0, 25.0, 35.0, 44.0), 1):
            self.marker(f"Light_Ballroom_{number}", (x, 6.0, 4.6))
        self.marker("Light_Foyer_1", (-3.75, 6.0, 3.0))
        for number, x in enumerate((4.8, 12.3, 20.2, 33.4), 1):
            self.marker(f"Light_Hall_{number}", (x, 14.6, 2.6))
        self.marker("Light_Hall_5", (26.6, 12.9, 2.9))
        self.marker("Light_Bedroom_1", (7.4, 19.6, 2.9))
        self.marker("Light_Bedroom_2", (3.23, 23.2, 1.5))
        self.marker("Light_Bedroom_3", (6.77, 23.2, 1.5))
        self.marker("Light_Study_1", (20.9, 19.2, 1.5))
        self.marker("Light_Study_2", (15.6, 17.6, 2.3))
        self.marker("Light_Passage_1", (12.7, 23.1, 0.9))
        self.marker("Light_Passage_2", (23.8, 23.1, 0.9))
        self.marker("Light_ShortHall_1", (26.0, 17.0, 2.3))
        self.marker("Light_Kitchen_1", (32.4, 22.4, 1.2))
        self.marker("Light_Kitchen_2", (33.0, 18.6, 2.8))
        for number, (x, y) in enumerate((*self.garden_lamps(), *self.forecourt_lamps(), *self.street_lamps()), 1):
            self.marker(f"Light_Lamp_{number}", (x, y, 2.6))

    def place_ways(self):
        street = [(-27.0, y) for y in (-33.0, -22.0, -10.0, 6.0, 18.0, 28.0)] + [(x, -33.0) for x in (-15.0, -3.0, 9.0, 21.0, 33.0, 45.0, 58.0)] + [(58.0, y) for y in (-20.0, -7.0, 6.0, 19.0, 37.0)] + [(x, 37.0) for x in (-27.0, -14.0, -1.0, 12.0, 25.0, 38.0, 48.0)]
        yard = [(-22.0, 6.0), (-16.0, 6.0), (-10.0, 12.0), (-16.0, 18.0), (-16.0, 28.5), (-4.0, 28.5), (8.0, 28.5), (17.0, 28.5), (26.0, 28.5), (26.0, 25.6), (39.0, 28.5), (51.0, 28.5), (51.0, 16.0)]
        service = [(26.0, 23.0), (26.0, 19.0), (27.0, 19.0), (29.0, 19.0), (30.0, 17.2), (35.0, 17.2), (30.0, 22.6), (36.2, 22.0)]
        hall = [(35.0, 14.0), (32.5, 14.0), (26.0, 14.0), (20.0, 14.0), (13.0, 14.0), (9.4, 14.0), (7.5, 14.0), (2.0, 14.0)]
        study = [(18.0, 14.0), (18.0, 17.0), (19.0, 18.6), (14.6, 18.8), (18.9, 20.6), (22.6, 20.9)]
        bedroom = [(9.4, 17.0), (10.0, 19.4), (7.0, 20.0)]
        ball = [(7.5, 10.8), (32.5, 10.8), (-1.5, 6.0), (1.5, 6.0), (17.5, 1.2), (17.5, -1.6), (17.5, -4.6)] + [(float(x), y) for x in (4, 9, 14, 19, 24, 29, 33, 39) for y in (2.4, 6.0, 9.8)] + [(41.6, 1.7), (41.6, 10.3), (43.6, 3.0), (43.6, 9.0)]
        lanes = [(float(x), y) for x in range(-20, 53, 8) for y in (-25.0, -18.5, -11.8)] + [(5.5, -22.0), (13.5, -15.0), (5.5, -18.5), (13.5, -18.5), (13.5, -11.8), (17.5, -7.0), (21.5, -11.8), (-23.0, -18.5), (42.0, -5.0), (52.5, -5.0), (51.0, 6.0), (30.0, -5.0), (0.0, -5.0), (9.0, -5.0), (36.0, -22.0), (43.0, -15.0), (52.5, -11.0)]
        for index, (x, y) in enumerate((*street, *yard, *service, *hall, *study, *bedroom, *ball, *lanes), 1):
            self.marker(f"Way_{index}", (x, y, 0))


if __name__ == "__main__":
    builder = NightOfMasksBuilder()
    builder.build()
    builder.save()
