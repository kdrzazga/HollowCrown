from pathlib import Path

from game.modelling.houses import House
from game.modelling.key_ring import KeyRing
from game.modelling.masonry import Masonry
from game.modelling.signboard import Lettering, Signboard


class Chancery:
    def __init__(self, part, marker):
        self.part, self.marker = part, marker
        self.x, self.y = (76.6, 92.0), (4.5, 22.0)
        self.wall, self.height = 0.3, 4.2
        self.partition = 13.2, 13.5
        self.counter_x, self.counter_y, self.counter_height = (76.9, 90.0), (10.0, 10.6), 0.9
        self.records_door = House(1, (83.0, self.partition[0]), 2, 2, 3, "north", 0, ())
        self.side_door = House(2, (self.x[0], 17.0), 2, 2, 3, "east", 0, ())
        self.keys = KeyRing(part, marker, (78.0, self.counter_y[1], 1.58))
        self.shelves = ((78.5, 85.4), (16.4, 16.9)), ((78.5, 85.4), (18.6, 19.1))
        self.desk = 86.8, 20.7
        self.archive_edge = 88.2, 88.5
        self.windows = (89.0, 89.9), (90.3, 91.2)
        self.sill, self.lintel = 1.1, 2.4
        self.sign_x, self.sign_y, self.sign_z = (78.25, 89.75), (3.85, 3.95), (2.6, 5.5)
        self.sign_lamps = 81.2, 86.8
        self.sign_font = Path(__file__).resolve().parents[3] / "menu_actions" / "MagicSchoolOne.ttf"

    def build(self):
        self.build_shell()
        self.build_windows()
        self.build_sign()
        self.build_doors()
        self.build_office()
        self.build_records()

    def build_shell(self):
        (west, east), (south, north) = self.x, self.y
        wall, full = self.wall, (0, self.height)
        shell = Masonry(self.part("Solid_ChanceryWalls"))
        shell.wall_along_x(self.x, (south, south + wall), full, "sandstone", [(83.4, 84.6, 0, 2.4)])
        shell.wall_along_x(self.x, (north - wall, north), full, "sandstone", [(*window, self.sill, self.lintel) for window in self.windows])
        shell.wall_along_y((west, west + wall), (south + wall, north - wall), full, "sandstone", [(17.4, 18.6, 0, 2.15)])
        shell.wall_along_y((east - wall, east), (south + wall, north - wall), full, "sandstone")
        inner = Masonry(self.part("Solid_ChanceryPartition"))
        inner.wall_along_x((west + wall, self.archive_edge[1]), self.partition, full, "ochreplaster", [(83.4, 84.6, 0, 2.15)])
        inner.wall_along_y(self.archive_edge, (self.partition[1], north - wall), full, "ochreplaster")
        self.part("Solid_ChanceryCeiling").box((west + wall, east - wall), (south + wall, north - wall), (self.height - 0.2, self.height), "planks")
        self.part("Decor_ChanceryRoof").gable_roof(self.x, self.y, self.height, self.height + 3.0, "roof", "sandstone")
        self.part("Decor_ChanceryFloor").box((west + wall, east - wall), (south + wall, north - wall), (0, 0.02), "planks")
        front = self.part("Decor_ChanceryFront")
        for x in (79.5, 88.5):
            front.box((x - 0.5, x + 0.5), (south - 0.06, south), (1.2, 2.4), "iron")

    def build_sign(self):
        sign = self.part("Decor_ChancerySign")
        Signboard(Lettering(self.sign_font), ("ROYAL ALCHEMY", "ARCHIVE")).build(sign, self.sign_x, self.sign_y, self.sign_z)
        irons, (low, high), back = self.part("Decor_ChancerySignIrons"), self.sign_z, self.sign_y[1]
        for x in (79.0, 82.4, 85.6, 89.0):
            irons.box((x - 0.04, x + 0.04), (back, self.y[0]), (low + 0.1, low + 0.18), "iron")
            irons.box((x - 0.04, x + 0.04), (back, self.y[0] + 2.0), (high - 0.5, high - 0.42), "iron")
        for x in self.sign_lamps:
            irons.box((x - 0.03, x + 0.03), (2.2, back), (low - 0.06, low), "iron")
            irons.block((x, 2.2, low - 0.3), (0.24, 0.24, 0.26), "brass")

    def build_windows(self):
        north = self.y[1]
        bars, frames = self.part("Solid_ChanceryBars"), self.part("Decor_ChanceryWindows")
        for west, east in self.windows:
            for share in (0.25, 0.5, 0.75):
                bars.block((west + (east - west) * share, north - 0.15, self.sill), (0.04, 0.04, self.lintel - self.sill), "iron")
            frames.box((west - 0.12, east + 0.12), (north, north + 0.06), (self.sill - 0.12, self.sill), "darkgreywood")
            frames.box((west - 0.12, east + 0.12), (north, north + 0.06), (self.lintel, self.lintel + 0.12), "darkgreywood")
            for x in (west - 0.12, east):
                frames.box((x, x + 0.12), (north, north + 0.06), (self.sill, self.lintel), "darkgreywood")

    def build_doors(self):
        for number, door in enumerate((self.records_door, self.side_door), 1):
            door.build_door(self.part(f"Solid_Exit_{number}"))
            self.marker(f"Exit_{number}", door.point(0, 0), door.facing)

    def build_office(self):
        counter = self.part("Solid_ChanceryCounter")
        counter.box(self.counter_x, self.counter_y, (0, self.counter_height), "darkgreywood")
        counter.box((77.6, 78.4), (self.counter_y[1] - 0.15, self.counter_y[1]), (self.counter_height, 1.9), "planks")
        self.keys.build()
        papers = self.part("Decor_CounterPapers")
        for x in (80.2, 81.0, 83.8, 87.2, 88.1):
            papers.block((x, 10.35, self.counter_height), (0.30, 0.22, 0.05), "paper")
        for x in (82.2, 86.4):
            papers.block((x, 10.3, self.counter_height), (0.34, 0.26, 0.10), "bookleather")

    def build_records(self):
        for number, (x, y) in enumerate(self.shelves, 1):
            shelf, files = self.part(f"Solid_RecordShelf_{number}"), self.part(f"Decor_RecordFiles_{number}")
            shelf.box(x, y, (0, 2.2), "darkgreywood")
            for step in range(int((x[1] - x[0]) / 0.7)):
                left = x[0] + 0.1 + step * 0.7
                for level in (0.3, 0.9, 1.5):
                    files.box((left, left + 0.5), (y[0] - 0.03, y[1] + 0.03), (level, level + 0.38), "paper" if (step + int(level * 10)) % 3 else "bookleather")
        x, y = self.desk
        self.part("Solid_RecordDesk").block((x, y, 0), (1.8, 0.8, 0.78), "planks")
        papers = self.part("Decor_ChanceryPapers")
        papers.block((x - 0.2, y, 0.78), (0.42, 0.32, 0.09), "bookleather")
        papers.block((x + 0.3, y, 0.78), (0.30, 0.24, 0.03), "paper")

    def place_markers(self):
        self.keys.place_markers()
        self.marker("ChanceryPapers", (*self.desk, 0.95))
        self.marker("Sentry_1", (86.5, 5.6, 0), 90)
        self.marker("Sentry_2", (78.6, 5.6, 0), -90)
        self.marker("Clerk_1", (80.5, 11.35, 0), 180)
        self.marker("Clerk_2", (87.5, 11.35, 0), 180)
        for number, x in enumerate(self.sign_lamps, 1):
            self.marker(f"Light_Sign_{number}", (x, 2.2, self.sign_z[0] + 0.1))
        for number, (x, y) in enumerate(((81.0, 7.5), (88.0, 8.5), (81.0, 15.2), (86.8, 19.0), (90.1, 18.0)), 1):
            self.marker(f"Light_Chancery_{number}", (x, y, 3.2))

    def ways(self):
        return [(x, y, 0) for x, y in (
            (84.0, 3.4), (84.0, 6.4), (88.0, 8.4), (90.9, 9.0), (90.9, 12.3), (87.0, 12.4), (84.0, 12.4), (80.0, 12.4), (84.0, 14.7), (80.0, 15.0), (77.6, 15.0),
            (86.8, 14.8), (86.8, 17.75), (84.0, 17.75), (77.7, 17.9), (77.7, 20.3), (83.0, 20.3), (86.8, 19.6), (90.1, 15.0), (90.1, 20.0), (75.8, 17.9), (75.8, 10.5), (75.8, 3.4),
        )]
