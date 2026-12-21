from game.modelling.masonry import Masonry


class Cloister:
    def __init__(self, part):
        self.part = part
        self.x, self.y = (22, 50), (4, 28)
        self.garth_x, self.garth_y = (25.5, 46.5), (7.5, 24.5)
        self.eaves, self.ceiling = 5.5, 3.4
        self.door = 2.4
        self.sickbeds = (38.0, -4.2), (42.4, -4.2), (44.6, -4.2), (40.2, 2.7), (46.8, -4.2)

    def build(self):
        self.build_floors()
        self.build_walls()
        self.build_arcade()
        self.build_well()
        self.build_refectory()
        self.build_infirmary()
        self.build_sickroom()
        self.build_chapter_house()
        self.build_library()
        self.build_collapse()
        self.build_roofs()

    def build_floors(self):
        deep = -3.8, 0
        walk = Masonry(self.part("Solid_CloisterWalk"))
        walk.floor(self.x, self.y, deep, "stone", [(self.garth_x, self.garth_y)])
        self.part("Solid_Garth").box(self.garth_x, self.garth_y, deep, "moss")
        for name, x, y, material in (("Refectory", (22, 36.2), (-6, 4), "planks"), ("Infirmary", (36.2, 50), (-6, 4), "stone"), ("ChapterHouse", (50, 60), (4, 15.2), "stone"), ("Library", (50, 60), (15.2, 28), "planks")):
            self.part(f"Solid_{name}Floor").box(x, y, deep, material)

    def build_walls(self):
        high = 0, self.eaves
        for name, x, y, openings in (
            ("CloisterSouth_1", (22, 36.2), (4, 4.5), [(28, 30, 0, self.door)]),
            ("CloisterSouth_2", (36.2, 50), (4, 4.5), [(42, 44, 0, self.door)]),
            ("RangeSouth_1", (22, 36.2), (-6, -5.5), [(28, 30, 0, self.door)]),
            ("RangeSouth_2", (36.2, 50), (-6, -5.5), []),
            ("ChapterSouth", (50, 60), (4, 4.5), []),
            ("LibraryNorth", (50, 60), (27.5, 28), [(52, 53.6, 0, self.door)]),
            ("LibrarySouth", (50, 59.5), (15, 15.4), [(56, 57.8, 0, self.door)]),
        ):
            Masonry(self.part(f"Solid_{name}")).wall_along_x(x, y, high, "stone", openings)
        for name, x, y, openings in (
            ("CloisterWest", (22, 22.5), (4.5, 28), [(14.5, 17, 0, 2.7)]),
            ("CloisterEast_1", (49.5, 50), (4.5, 15.2), [(9, 11, 0, self.door)]),
            ("CloisterEast_2", (49.5, 50), (15.2, 28), [(20, 22, 0, self.door)]),
            ("RefectoryWest", (22, 22.5), (-5.5, 4), []),
            ("InfirmaryWest", (36, 36.4), (-5.5, 4), [(-2, 0, 0, self.door)]),
            ("InfirmaryEast", (49.5, 50), (-5.5, 4), []),
            ("ChapterEast", (59.5, 60), (4.5, 15.2), []),
            ("LibraryEast", (59.5, 60), (15.2, 27.5), []),
        ):
            Masonry(self.part(f"Solid_{name}")).wall_along_y(x, y, high, "stone", openings)

    def build_arcade(self):
        (west, east), (south, north) = self.garth_x, self.garth_y
        for name, y in (("South", south), ("North", north)):
            side = self.part(f"Solid_Arcade{name}")
            Masonry(side).wall_along_x((west, east), (y - 0.15, y + 0.15), (0, 0.8), "stone", [(34.8, 37.2, 0, 0.8)])
            for x in (25.5, 28.6, 31.7, 34.6, 37.4, 40.3, 43.4, 46.5):
                side.block((x, y, 0), (0.42, 0.42, 3.2), "stone")
        for name, x in (("West", west), ("East", east)):
            side = self.part(f"Solid_Arcade{name}")
            Masonry(side).wall_along_y((x - 0.15, x + 0.15), (south, north), (0, 0.8), "stone", [(14.8, 17.2, 0, 0.8)])
            for y in (11.0, 14.6, 17.4, 21.0):
                side.block((x, y, 0), (0.42, 0.42, 3.2), "stone")

    def build_well(self):
        well = self.part("Solid_Well")
        for x, y, width, depth in ((36, 15.1, 2.2, 0.35), (36, 16.9, 2.2, 0.35), (35.08, 16, 0.35, 1.5), (36.92, 16, 0.35, 1.5)):
            well.block((x, y, 0), (width, depth, 0.85), "stone")
        well.box((35.2, 36.8), (15.2, 16.8), (0, 0.30), "water")
        for x in (34.95, 37.05):
            well.block((x, 16, 0), (0.14, 0.14, 2.4), "planks")
        well.box((34.9, 37.1), (15.92, 16.08), (2.4, 2.56), "planks")

    def table(self, part, x, y, width):
        part.block((x, y, 0.72), (width, 0.9, 0.08), "planks")
        for end in (-1, 1):
            part.block((x + end * (width / 2 - 0.3), y, 0), (0.12, 0.8, 0.72), "planks")
            part.block((x, y + end * 0.85, 0.40), (width - 0.2, 0.3, 0.06), "planks")
            for leg in (-1, 1):
                part.block((x + leg * (width / 2 - 0.4), y + end * 0.85, 0), (0.1, 0.26, 0.40), "planks")

    def build_refectory(self):
        room = self.part("Solid_Refectory")
        for y in (-3.4, 1.2):
            self.table(room, 25.6, y, 3.6)
            self.table(room, 32.8, y, 3.4)
        room.block((35.2, -4.7, 0), (1.0, 1.0, 1.0), "crate")

    def build_infirmary(self):
        room = self.part("Solid_Infirmary")
        for x in (38.0, 40.2, 42.4, 44.6, 46.8):
            self.bed(room, x, -4.2, -1, (x, -4.2) in self.sickbeds)
        for x in (38.0, 40.2):
            self.bed(room, x, 2.7, 1, (x, 2.7) in self.sickbeds)
        for x, y in ((39.1, -5.1), (41.3, -5.1), (43.5, -5.1), (45.7, -5.1), (39.1, 3.6)):
            room.block((x, y, 0), (0.5, 0.5, 0.62), "planks")
            for dx, dy in ((-0.12, 0.05), (0.08, -0.08)):
                self.bottle(room, x + dx, y + dy, 0.62)
        for x, y, z in ((48.8, -1.6, 0), (48.8, -2.8, 0), (48.8, -2.8, 1.0)):
            room.block((x, y, z), (1.1, 1.1, 1.0), "mercy")
        for row in range(3):
            for column in range(3):
                self.bottle(room, 48.5 + 0.3 * column, -1.9 + 0.3 * row, 1.0)
        for x, y in ((36.9, -3.6), (36.9, 2.0)):
            room.tube(((x, y, 0), (x, y, 0.45)), 0.24, 12, "planks")
            room.tube(((x, y, 0.45), (x, y, 0.46)), 0.20, 12, "water")

    def build_sickroom(self):
        walls = Masonry(self.part("Solid_Sickroom"))
        walls.wall_along_y((45.4, 45.6), (0.4, 4), (0, self.ceiling), "limewash")
        walls.wall_along_x((45.6, 49.5), (0.4, 0.6), (0, self.ceiling), "limewash", [(46.21, 47.39, 0, 2.14)])
        door = self.part("Solid_SickroomDoor")
        door.box((46.21, 47.39), (0.45, 0.53), (0.02, 2.13), "planks")
        for height in (0.35, 1.75):
            door.box((46.21, 47.15), (0.435, 0.545), (height, height + 0.08), "iron")
        door.box((47.18, 47.30), (0.435, 0.545), (0.94, 1.14), "iron")
        room = self.part("Solid_SickroomFurniture")
        room.block((48.3, 2.6, 0), (0.42, 0.42, 0.45), "planks")
        room.block((49.0, 1.3, 0), (0.8, 1.1, 0.75), "planks")
        room.block((49.0, 1.45, 0.75), (0.42, 0.55, 0.03), "paper")
        room.block((48.9, 1.0, 0.75), (0.20, 0.28, 0.07), "bookleather")
        room.tube(((49.2, 1.0, 0.75), (49.2, 1.0, 0.90)), 0.03, 8, "paper")
        room.block((49.2, 1.0, 0.90), (0.03, 0.03, 0.05), "flame")
        self.bottle(room, 48.75, 1.7, 0.75)
        room.block((46.4, 3.6, 0), (0.9, 0.7, 0.7), "crate")

    def bottle(self, part, x, y, z):
        part.tube(((x, y, z), (x, y, z + 0.15)), 0.045, 8, "elixir")
        part.tube(((x, y, z + 0.15), (x, y, z + 0.22)), 0.018, 8, "paper")

    def bed(self, part, x, y, head, taken):
        part.block((x, y, 0.26), (0.95, 2.0, 0.14), "planks")
        part.block((x, y, 0.40), (0.88, 1.9, 0.12), "straw")
        part.block((x, y + head * 0.76, 0.52), (0.66, 0.30, 0.06), "limewash")
        if taken:
            for width, length, bottom, height in ((0.93, 0.96, 0.52, 0.20), (0.82, 0.95, 0.72, 0.08), (0.66, 0.93, 0.80, 0.05)):
                part.block((x, y - head * 0.48, bottom), (width, length, height), "limewash")
        else:
            part.block((x, y - head * 0.3, 0.52), (0.93, 1.2, 0.05), "limewash")
        for end in (-1, 1):
            part.block((x, y + end * 0.98, 0), (0.95, 0.07, 0.75), "planks")

    def build_chapter_house(self):
        room = self.part("Solid_ChapterHouse")
        room.box((50.4, 59.2), (4.5, 5.0), (0, 0.45), "stone")
        room.box((59.0, 59.5), (5.0, 14.6), (0, 0.45), "stone")
        room.block((55.2, 9.8, 0), (0.7, 0.7, self.ceiling), "stone")
        room.block((57.6, 10, 0), (0.7, 0.9, 1.15), "planks")

    def build_library(self):
        room = self.part("Solid_Library")
        for x in (52.2, 54.6):
            for y in (17.5, 24.8):
                self.bookcase(room, x, y, 0.55, 2.8)
        self.bookcase(room, 59.1, 21.4, 0.6, 7.0)
        for y in (19.6, 23.4):
            room.block((57.0, y, 0.95), (1.1, 1.5, 0.07), "planks")
            for end in (-0.65, 0.65):
                room.block((57.0, y + end, 0), (0.9, 0.08, 0.95), "planks")
            room.block((57.0, y, 1.02), (0.4, 0.55, 0.04), "paper")

    def build_collapse(self):
        rubble = self.part("Solid_Collapse")
        for x, y, z, size in (
            (52.8, 27.2, 0, (1.9, 0.35, 0.40)), (52.6, 27.65, 0.1, (0.40, 1.5, 0.42)), (53.2, 27.5, 0.50, (0.36, 1.7, 0.40)), (52.8, 27.6, 0.90, (1.5, 0.38, 0.40)), (52.4, 27.7, 1.30, (0.5, 0.45, 0.45)), (53.1, 27.75, 1.30, (0.7, 0.35, 0.70)),
        ):
            rubble.block((x, y, z), size, "darkgreywood")
        rubble.block((52.8, 28.2, 0), (1.5, 0.7, 0.7), "stone")

    def blazes(self):
        return (52.8, 26.2), (40.0, 25.7), (54.2, 22.6), (30.6, 37.9), (45.4, 27.2), (48.9, 18.6), (32.6, 34.1), (56.4, 25.2), (38.6, 37.9), (40.6, 34.1), (35.6, 35.0), (24.4, 33.0), (42.0, 40.2), (48.2, 23.8), (30.0, 41.8)

    def bookcase(self, part, x, y, width, length):
        for end in (-1, 1):
            part.block((x, y + end * (length / 2 - 0.04), 0), (width, 0.08, 2.2), "planks")
        for height in (0.05, 0.75, 1.45, 2.15):
            part.block((x, y, height), (width, length, 0.05), "planks")
        for height in (0.10, 0.80, 1.50):
            part.block((x, y, height), (width * 0.8, length - 0.3, 0.48), "bookleather")

    def build_roofs(self):
        roof = Masonry(self.part("Decor_WalkRoof"))
        roof.floor((22.5, 49.5), (4.5, 28), (3.2, 3.4), "roof", [((25.3, 46.7), (7.3, 24.7))])
        for name, x, y in (("Refectory", (22.5, 36), (-5.5, 4)), ("Infirmary", (36.4, 49.5), (-5.5, 4)), ("Chapter", (50, 59.5), (4.5, 15)), ("Library", (50, 59.5), (15.4, 27.5))):
            ceiling = self.part(f"Decor_{name}Ceiling")
            ceiling.box(x, y, (self.ceiling, self.ceiling + 0.1), "planks")
            for beam in range(int(x[0]) + 3, int(x[1]), 3):
                ceiling.box((beam - 0.1, beam + 0.1), y, (self.ceiling - 0.22, self.ceiling), "planks")
        self.part("Decor_SouthRoof").gable_roof((22, 50), (-6, 4.5), self.eaves, 9.0, "roof", "stone")
        self.part("Decor_EastRoof").gable_roof((50, 60), (4, 28), self.eaves, 9.5, "roof", "stone")

    def ways(self):
        places = (
            (20.8, 15.8), (24.0, 15.8), (24.0, 6.0), (24.0, 26.2), (27, 26.2), (36, 26.2), (48.0, 26.2), (48.0, 21), (48.0, 16), (48.0, 10), (48.0, 6.0), (43, 6.0), (36, 6.0), (29, 6.0),
            (36, 23.4), (36, 20.0), (36, 12.0), (36, 8.8), (27.0, 16), (32.6, 16), (39.6, 16), (45.0, 16), (29, 11), (43, 11), (29, 21), (43, 21),
            (29, 2.6), (29, -1.1), (29, -4.6), (29, -7.4), (24.0, -1.1), (34.6, -1.0), (37.6, -1.0), (43, -0.8), (43, 2.6), (47.4, -0.6),
            (51.2, 10), (53.2, 7.0), (53.2, 12.8), (56.9, 13.2), (57.0, 7.0), (56.9, 16.8), (51.0, 21), (53.4, 21), (55.8, 21.5), (52.8, 26.8), (57.0, 26.2), (55.8, 17.2),
        )
        return [(*place, 0) for place in places]
