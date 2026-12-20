from game.modelling.masonry import Masonry


class AbbeyChurch:
    def __init__(self, part):
        self.part = part
        self.x, self.y = (20, 56), (28, 44)
        self.wall, self.top = 0.6, 9.0
        self.loft = 4.0
        self.crypt = -3.2
        self.crypt_x, self.crypt_y = (34, 55), (30, 43)
        self.cell_x, self.cell_y = (55, 59.5), (33.5, 39.5)
        self.tunnel_y = 33, 34.8
        self.stairwell = (46, 50.8), (41.2, 42.8)
        self.columns = 24, 28, 32, 36, 40, 44, 48
        self.sections = (20, 34), (34, 46), (46, 56)

    @property
    def cellars(self):
        return [(self.crypt_x, self.crypt_y), (self.cell_x, self.cell_y), ((-8, self.crypt_x[0]), self.tunnel_y)]

    def build(self):
        self.build_floors()
        self.build_walls()
        self.build_columns()
        self.build_sanctuary()
        self.build_loft()
        self.build_tower()
        self.build_crypt()
        self.build_tombs()
        self.build_pews()
        self.build_roof()
        self.build_windows()
        self.build_fire()

    def build_floors(self):
        for number, x in enumerate(self.sections, 1):
            floor = Masonry(self.part(f"Solid_ChurchFloor_{number}"))
            floor.floor(x, self.y, (-3.8, 0), "stone", self.within(x, self.cellars))
            lids = (
                (self.crypt_x, self.crypt_y, -0.3, [self.stairwell]),
                ((-8, 34), self.tunnel_y, -0.9, []),
                (self.cell_x, self.cell_y, -0.3, []),
            )
            for lid_x, lid_y, low, holes in lids:
                span = self.overlap(x, lid_x)
                if span:
                    floor.floor(span, lid_y, (low, 0), "stone", self.within(span, holes))

    @staticmethod
    def overlap(first, second):
        low, high = max(first[0], second[0]), min(first[1], second[1])
        return (low, high) if low < high else None

    def within(self, x, holes):
        pieces = [(self.overlap(x, hole[0]), hole[1]) for hole in holes]
        return [piece for piece in pieces if piece[0]]

    def build_walls(self):
        (west, east), (south, north), thick = self.x, self.y, self.wall
        Masonry(self.part("Solid_ChurchWest")).wall_along_y((west, west + thick), self.y, (0, self.top), "stone", [(34.6, 37.4, 0, 3.4)])
        Masonry(self.part("Solid_ChurchEast")).wall_along_y((east - thick, east), self.y, (0, self.top), "stone")
        openings = {"North": [(28, 29.8, self.loft, 6.4), (40, 41.8, 0, 2.5)], "South": [(26, 28, 0, 2.7), (52, 53.6, 0, 2.4)]}
        for side, y in (("North", (north - thick, north)), ("South", (south, south + thick))):
            for number, x in enumerate(self.sections, 1):
                inside = [opening for opening in openings[side] if x[0] <= opening[0] < x[1]]
                Masonry(self.part(f"Solid_Church{side}_{number}")).wall_along_x(x, y, (0, self.top), "stone", inside)

    def build_columns(self):
        for x in self.columns:
            column = self.part(f"Solid_Columns_{x}")
            for y in (32, 40):
                column.block((x, y, 0), (1.2, 1.2, 0.35), "stone")
                column.block((x, y, 0.35), (0.8, 0.8, self.top - 0.95), "stone")
                column.block((x, y, self.top - 0.6), (1.2, 1.2, 0.6), "stone")

    def build_sanctuary(self):
        dais = self.part("Solid_Sanctuary")
        dais.box((49.0, 55.4), (33, 39), (0, 0.2), "limewash")
        dais.box((49.4, 55.4), (33, 39), (0.2, 0.4), "limewash")
        dais.block((53.4, 36, 0.4), (1.1, 2.6, 0.9), "stone")
        dais.block((53.4, 36, 1.3), (1.3, 2.9, 0.12), "limewash")
        altar = self.part("Decor_Altar")
        altar.block((53.4, 36, 1.42), (0.7, 2.0, 0.02), "blanket")
        for y in (35.1, 36.9):
            altar.block((53.5, y, 1.42), (0.07, 0.07, 0.42), "brass")
            altar.block((53.5, y, 1.84), (0.05, 0.05, 0.12), "flame")
        altar.block((53.6, 36, 1.42), (0.10, 0.10, 1.10), "brass")
        altar.block((53.6, 36, 2.10), (0.10, 0.62, 0.10), "brass")

    def build_loft(self):
        west, deck = Masonry(self.part("Solid_LoftWest")), (self.loft - 0.2, self.loft)
        west.floor((20.6, 25), (28.6, 43.4), deck, "planks")
        west.rail_along_y(24.95, (28.6, 40.6), self.loft)
        for number, x in enumerate(((25, 38), (38, 52)), 1):
            gallery = Masonry(self.part(f"Solid_LoftNorth_{number}"))
            gallery.floor(x, (40.6, 43.4), deck, "planks")
            gallery.rail_along_x(x, 40.65, self.loft)
        gallery.rail_along_y(51.95, (40.65, 43.4), self.loft)

    def build_tower(self):
        self.part("Decor_TowerFloor").box((20.6, 30.4), (44, 49.4), (0, 0.015), "stone")
        walls = Masonry(self.part("Solid_Tower"))
        height = 0, 14.0
        walls.wall_along_y((20, 20.6), (44, 50), height, "stone", [(45.4, 47.0, 0, 2.4)])
        walls.wall_along_y((30.4, 31), (44, 50), height, "stone")
        walls.wall_along_x((20.6, 30.4), (49.4, 50), height, "stone")
        walls.wall_along_x((20.6, 30.4), (43.4, 44), (self.top, height[1]), "stone")
        inside = self.part("Solid_TowerStairs")
        inside.stairs((21.6, 0), 1, (47.9, 49.4), 20, 0.30, 0.20, 0, "planks")
        landing = Masonry(inside)
        landing.floor((27.6, 30.4), (44, 49.4), (self.loft - 0.2, self.loft), "planks")
        landing.rail_along_y(27.65, (44, 47.9), self.loft)
        details = self.part("Decor_TowerTop")
        details.gable_roof((20, 31), (43.4, 50), height[1], 18.0, "roof", "stone")
        details.box((20.6, 30.4), (46.5, 46.8), (11.6, 11.9), "planks")
        details.tube(((25.5, 46.65, 11.6), (25.5, 46.65, 10.9), (25.5, 46.65, 10.2)), 0.55, 14, "brass")
        details.tube(((25.5, 46.65, 10.25), (25.5, 46.65, 10.1)), 0.72, 14, "brass")

    def build_crypt(self):
        floor = Masonry(self.part("Solid_CryptFloor"))
        deep = self.crypt - 0.6, self.crypt
        floor.floor(self.crypt_x, self.crypt_y, deep, "stone")
        floor.floor(self.cell_x, self.cell_y, deep, "stone")
        (west, east), (south, north) = self.crypt_x, self.crypt_y
        height = self.crypt, -0.3
        tunnel, cell = (*self.tunnel_y, self.crypt, -0.9), (35.8, 36.9, self.crypt, -1.2)
        for name, side, opening in (("West", (west, west + 0.3), tunnel), ("East", (east - 0.3, east), cell)):
            Masonry(self.part(f"Solid_Crypt{name}")).wall_along_y(side, self.crypt_y, height, "stone", [opening])
        for name, side in (("North", (north - 0.2, north)), ("South", (south, south + 0.3))):
            Masonry(self.part(f"Solid_Crypt{name}")).wall_along_x((west + 0.3, east - 0.3), side, height, "stone")
        x, y = self.stairwell
        self.part("Solid_CryptStairs").stairs((x[0], 0), 1, y, 16, 0.3, -0.2, self.crypt - 0.2, "stone")
        rails = Masonry(self.part("Solid_CryptRails"))
        rails.rail_along_x((x[0], x[1] + 0.1), y[0] - 0.05, 0)
        rails.rail_along_y(x[1] + 0.05, y, 0)

    def build_tombs(self):
        inside = self.part("Solid_CryptTombs")
        for pillar in (38, 42, 46, 50):
            for side in (33.6, 38.6):
                inside.block((pillar, side, self.crypt), (0.8, 0.8, 2.9), "stone")
        for tomb in (36.4, 40, 44, 48):
            inside.block((tomb, 31.2, self.crypt), (2.0, 0.9, 0.8), "stone")
            inside.block((tomb, 31.2, self.crypt + 0.8), (2.2, 1.1, 0.12), "limewash")
        for place, size, level in (((53.1, 36.3), 1.1, 0), ((53.1, 37.4), 1.0, 0), ((53.1, 35.3), 0.9, 0), ((53.1, 36.6), 0.9, 1.1)):
            inside.block((*place, self.crypt + level), (size, size, size), "crate")
        cell = self.part("Solid_HiddenCell")
        cell.block((58.6, 36.5, self.crypt), (0.8, 1.8, 0.85), "planks")
        cell.block((56.6, 39.05, self.crypt), (1.2, 0.6, 1.6), "darkgreywood")

        self.line_cell()

    def line_cell(self):
        (west, east), (south, north) = self.cell_x, self.cell_y
        lining, height, thin = Masonry(self.part("Solid_LeadLining")), (self.crypt, -0.3), 0.06
        lining.wall_along_y((west, west + thin), self.cell_y, height, "lead", [(35.8, 36.9, self.crypt, -1.2)])
        lining.wall_along_y((east - thin, east), self.cell_y, height, "lead")
        for side in ((south, south + thin), (north - thin, north)):
            lining.wall_along_x((west + thin, east - thin), side, height, "lead")
        self.part("Decor_LeadCeiling").box(self.cell_x, self.cell_y, (-0.36, -0.3), "lead")

    def flames(self):
        return (43.0, 30.3), (44.2, 30.2), (45.2, 30.4), (46.6, 30.6), (46.7, 31.8), (36.2, 30.2), (37.3, 30.2), (54.2, 40.4), (54.3, 41.4), (54.1, 42.4)

    def build_pews(self):
        for number, middle in enumerate((34.1, 37.9), 1):
            pews = self.part(f"Solid_Pews_{number}")
            for x in (29.6, 31.6, 33.6, 37.6, 39.6, 41.6):
                pews.block((x, middle, 0.40), (0.45, 2.2, 0.08), "planks")
                pews.block((x - 0.2, middle, 0.48), (0.08, 2.2, 0.55), "planks")
                for end in (-1.05, 1.05):
                    pews.block((x, middle + end, 0), (0.45, 0.08, 0.40), "planks")

    def build_roof(self):
        self.part("Decor_ChurchRoof").gable_roof((20, 41), self.y, self.top, 15.0, "roof", "stone")
        burnt = self.part("Decor_BurntRoof")
        for x in (42.5, 45, 47.5, 50, 52.5):
            burnt.box((x - 0.14, x + 0.14), (28.6, 43.4), (8.7, 9.0), "greywood")
        for y in (31, 41):
            burnt.box((41, 55.4), (y - 0.12, y + 0.12), (9.0, 9.25), "greywood")
        for x, y in ((43.5, 31), (48.8, 41), (51.4, 31)):
            burnt.block((x, y, 9.25), (0.9, 0.3, 0.7), "flame")

    def build_windows(self):
        glass = self.part("Decor_ChurchWindows")
        for x in (24, 32, 36, 44, 48):
            glass.box((x - 0.5, x + 0.5), (27.94, 28), (5.0, 7.8), "stainedglass")
            if x > 30:
                glass.box((x - 0.5, x + 0.5), (44, 44.06), (5.0, 7.8), "stainedglass")
        for y in (33.5, 36, 38.5):
            glass.box((55.34, 55.4), (y - 0.6, y + 0.6), (3.2, 7.6), "stainedglass")
        glass.box((19.94, 20), (34.9, 37.1), (5.0, 7.4), "stainedglass")

    def build_fire(self):
        fallen = self.part("Solid_FallenBeams")
        for x, y, size in ((44.0, 30.3, (3.4, 0.35, 0.45)), (46.6, 31.0, (0.35, 2.6, 0.45)), (37.0, 30.2, (2.8, 0.35, 0.4)), (54.2, 41.3, (0.4, 3.2, 0.5))):
            fallen.block((x, y, 0), size, "greywood")

    def ways(self):
        loft, crypt = self.loft, self.crypt
        ground = (
            (18.8, 36), (22.0, 36), (26, 36), (35.6, 36), (43.4, 36), (47.6, 36), (27, 30.2), (27, 34.0), (34, 30.2), (41.4, 30.8), (48.6, 31.0), (52.8, 30.4),
            (22.6, 41.6), (30, 41.6), (38, 41.6), (40.9, 42.0), (45.0, 42.0), (45.0, 38.0), (52.4, 40.4), (35.6, 41.4), (19.0, 46.2), (21.1, 46.2), (21.1, 48.65),
        )
        above = (27.9, 48.65), (28.9, 45.5), (28.9, 42.1), (22.8, 42.0), (22.8, 36), (22.8, 30.2), (36, 42.1), (44, 42.1), (50.6, 42.1)
        below = (
            (51.7, 42.0), (51.7, 39.8), (48, 36.2), (40, 36.2), (35.6, 33.9), (35.6, 38.0), (44, 40.2), (51.6, 33.8), (54.2, 33.8), (54.2, 36.35), (56.2, 36.35), (57.4, 36.3),
            (26, 33.9), (14, 33.9), (3, 33.9), (-7.4, 33.9),
        )
        levels = (ground, 0), (above, loft), (below, crypt)
        return [(51.0, 36, 0.4), *((*place, height) for places, height in levels for place in places)]
