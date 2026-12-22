import math

from mathutils import Vector

from game.modelling.ornaments import Ornaments


class RoyalBedroom:
    def __init__(self, builder):
        self.builder = builder
        self.x, self.y = builder.rooms["Bedroom"]
        self.height = 5.0
        self.bed_x, self.bed_width, self.bed_length = 5.0, 2.3, 2.5
        self.window_x = 9.0

    def decor(self, name):
        return Ornaments(self.builder.part(f"Decor_Bedroom_{name}"))

    def build(self):
        self.build_walls()
        self.build_bed()
        self.build_canopy()
        self.build_window()
        self.build_console()
        self.build_floor()
        for side in (-1, 1):
            self.build_nightstand(self.bed_x + side * (self.bed_width / 2 + 0.62))
        crown = self.decor("Chandelier")
        crown.chandelier((7.4, 19.6, 2.95), self.height, 0.78, 3, 12)
        chairs = self.decor("Chairs")
        for x, y, turn in ((3.0, 18.0, -0.5), (8.3, 17.7, 0.35), (10.6, 20.4, 1.45)):
            chairs.armchair(x, y, 0.0, turn)
            self.builder.part(f"Solid_Bedroom_Chair_{int(x)}").block((x, y, 0.05), (0.5, 0.5, 0.36), "redvelvet")

    def build_walls(self):
        self.decor("Cornice").cornice(self.x, self.y, self.height, 0.34)
        trim = self.decor("Panels")
        north, east, south = Vector((0, -1, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0))
        along_x, along_y = Vector((1, 0, 0)), Vector((0, 1, 0))
        for left, right in ((2.15, 3.25), (6.95, 7.75), (10.25, 11.75)):
            self.wall_panels(trim, (left, self.y[1], 0), along_x, north, right - left)
        for near, far in ((16.2, 17.2), (20.4, 21.9)):
            self.wall_panels(trim, (self.x[1], near, 0), along_y, east, far - near)
        for near, far in ((16.2, 18.0), (18.2, 20.4), (20.6, 23.7)):
            self.wall_panels(trim, (self.x[0], near, 0), along_y, Vector((1, 0, 0)), far - near)
        for left, right in ((2.2, 4.2), (4.4, 6.4), (6.6, 8.5)):
            self.wall_panels(trim, (left, self.y[0], 0), along_x, south, right - left)
        for y in (17.1, 22.2):
            trim.sconce((self.x[0], y, 2.3), (1, 0))
        trim.sconce((7.35, self.y[1], 2.35), (0, -1), 2)
        picture = self.decor("Portrait")
        picture.framed(Vector((self.x[0], 18.86, 1.55)), along_y, Vector((1, 0, 0)), 0.88, 1.304, "monalisa")
        picture.framed(Vector((3.76, self.y[0], 1.65)), -along_x, south, 1.12, 1.007, "pearlgirl")

    def wall_panels(self, trim, corner, along, out, width):
        corner = Vector(corner)
        trim.panel(corner + Vector((0, 0, 0.14)), along, out, width, 0.66)
        trim.panel(corner + Vector((0, 0, 0.98)), along, out, width, 3.0)
        trim.part.tube((corner + out * 0.03 + Vector((0, 0, 0.89)), corner + along * width + out * 0.03 + Vector((0, 0, 0.89))), 0.030, 6, "gilt")
        for low in (1.32, 3.62):
            middle = corner + along * width / 2 + out * 0.015 + Vector((0, 0, low))
            trim.leaf(middle, along, out, 0.11, 0.34)
            for sign in (-1, 1):
                trim.scroll(middle + along * sign * 0.16, along * sign, out, 0.10, 1 if low < 2 else -1, 0.013)

    def build_bed(self):
        x, half, north = self.bed_x, self.bed_width / 2, self.y[1]
        foot = north - self.bed_length - 0.12
        self.builder.part("Solid_Bedroom_Bed").box((x - half + 0.05, x + half - 0.05), (foot + 0.05, north - 0.05), (0.05, 0.62), "goldbrocade")
        bed = self.decor("Bedding")
        bed.cushion(Vector((x, (foot + north - 0.2) / 2, 0.44)), Vector((1, 0, 0)), Vector((0, 1, 0)), self.bed_width + 0.12, self.bed_length, 0.30, "goldbrocade")
        drop = 0.04
        bed.curtain((x - half - drop, north - 0.2), (x - half - drop, foot), (-1, 0), 0.62, 0.20, "goldbrocade", 5, depth=0.03)
        bed.curtain((x + half + drop, north - 0.2), (x + half + drop, foot), (1, 0), 0.62, 0.20, "goldbrocade", 5, depth=0.03)
        bed.curtain((x - half - drop, foot - drop), (x + half + drop, foot - drop), (0, -1), 0.62, 0.20, "goldbrocade", 5, depth=0.03)
        for start, end, out in (((x - half, north - 0.2), (x - half, foot), (-1, 0)), ((x + half, north - 0.2), (x + half, foot), (1, 0)), ((x - half, foot), (x + half, foot), (0, -1))):
            bed.curtain(start, end, out, 0.30, 0.02, "redbrocade", 22, depth=0.022)
        for aside in (-0.56, 0.56):
            bed.cushion(Vector((x + aside, north - 0.50, 0.70)), Vector((1, 0, 0)), Vector((0, 0.86, 0.50)), 0.92, 0.58, 0.20, "goldbrocade")
        bed.cushion(Vector((x, north - 0.82, 0.74)), Vector((1, 0, 0)), Vector((0, 0.8, 0.6)), 0.55, 0.32, 0.15, "redbrocade")
        head = self.decor("Headboard")
        curve = [(-1.18, 0.55), (-1.18, 1.30), (-0.95, 1.48), (-0.60, 1.55), (-0.30, 1.78), (0, 1.86), (0.30, 1.78), (0.60, 1.55), (0.95, 1.48), (1.18, 1.30), (1.18, 0.55)]
        board = [Vector((x + aside, north - 0.10, height)) for aside, height in curve]
        head.part.solid(board, [tuple(range(len(board)))], "goldbrocade")
        head.part.tube([point - Vector((0, 0.03, 0)) for point in board], 0.055, 8, "gilt", smooth=True)
        out, along = Vector((0, -1, 0)), Vector((1, 0, 0))
        head.leaf((x, north - 0.18, 1.98), along, out, 0.20, 0.36)
        for sign in (-1, 1):
            head.scroll(Vector((x + sign * 0.30, north - 0.16, 1.90)), along * sign, out, 0.15, 1, 0.026)
            head.scroll(Vector((x + sign * 1.05, north - 0.16, 1.48)), along * -sign, out, 0.13, 1, 0.024)

    def build_canopy(self):
        x, half, north = self.bed_x, self.bed_width / 2 + 0.28, self.y[1]
        foot, top = north - 1.55, 4.05
        frame = self.decor("Canopy")
        for low, high, grown, material in ((top, top + 0.10, 0.03, "gilt"), (top + 0.10, top + 0.26, 0.0, "creampaint"), (top + 0.26, top + 0.40, 0.08, "gilt"), (top + 0.40, top + 0.47, 0.14, "gilt")):
            frame.part.box((x - half - grown, x + half + grown), (foot - grown, north), (low, high), material)
        along, out = Vector((1, 0, 0)), Vector((0, -1, 0))
        for step in range(13):
            frame.leaf(Vector((x - half + 0.12 + step * (2 * half - 0.24) / 12, foot - 0.02, top + 0.18)), along, out, 0.075, 0.15)
        frame.leaf(Vector((x, foot - 0.10, top + 0.56)), along, out, 0.24, 0.44)
        for sign in (-1, 1):
            frame.scroll(Vector((x + sign * 0.36, foot - 0.10, top + 0.54)), along * sign, out, 0.17, 1, 0.030)
            frame.leaf(Vector((x + sign * half, foot - 0.10, top + 0.52)), along, out, 0.16, 0.36)
        drapes = self.decor("BedDrapes")
        drapes.valance((x - half, foot), (x + half, foot), (0, -1), top + 0.02, 0.62, 5, "redbrocade")
        drapes.valance((x - half, north), (x - half, foot), (-1, 0), top + 0.02, 0.62, 3, "redbrocade")
        drapes.valance((x + half, foot), (x + half, north), (1, 0), top + 0.02, 0.62, 3, "redbrocade")
        drapes.curtain((x - half + 0.02, north - 0.10), (x + half - 0.02, north - 0.10), (0, -1), top, 0.60, "olivesilk", 16, depth=0.035)
        for sign, pull in ((-1, 0), (1, 1)):
            edge = x + sign * half
            drapes.curtain((edge, foot + 0.05), (edge - sign * 0.02, foot + 0.95), (sign, 0), top, 0.05, "redvelvet", 6, (1, 1.25))
            drapes.curtain((edge - sign * 0.06, foot + 0.55), (edge - sign * 0.06, north - 0.1), (sign, 0), top, 0.05, "olivesilk", 6, (1, 1.35), 0.05)

    def build_window(self):
        x, north = self.window_x, self.y[1]
        window = self.decor("Window")
        window.part.box((x - 0.62, x + 0.62), (north - 0.03, north - 0.01), (0.10, 3.35), "moonglass")
        for aside in (-0.62, 0.0, 0.62):
            window.part.box((x + aside - 0.045, x + aside + 0.045), (north - 0.08, north - 0.02), (0.05, 3.40), "whitemarble")
        for height in (0.08, 0.72, 1.36, 2.00, 2.64, 3.36):
            window.part.box((x - 0.65, x + 0.65), (north - 0.07, north - 0.02), (height - 0.03, height + 0.03), "whitemarble")
        window.curtain((x - 1.12, north - 0.20), (x - 0.02, north - 0.20), (0, -1), 3.85, 0.03, "redvelvet", 7, (0, 1.25))
        window.curtain((x + 0.02, north - 0.20), (x + 1.12, north - 0.20), (0, -1), 3.85, 0.03, "redvelvet", 7, (1, 1.25))
        window.valance((x - 1.18, north - 0.32), (x + 1.18, north - 0.32), (0, -1), 3.98, 0.62, 3, "redvelvet")
        window.part.box((x - 1.22, x + 1.22), (north - 0.36, north), (3.96, 4.06), "gilt")

    def build_console(self):
        wall, middle = self.x[1], 18.8
        table = self.decor("Console")
        table.part.box((wall - 0.52, wall - 0.02), (middle - 0.85, middle + 0.85), (0.80, 0.85), "creammarble")
        table.part.box((wall - 0.48, wall - 0.03), (middle - 0.80, middle + 0.80), (0.62, 0.80), "mahogany")
        out, along = Vector((-1, 0, 0)), Vector((0, 1, 0))
        table.panel((wall - 0.48, middle - 0.72, 0.655), along, out, 0.66, 0.11, 0.008)
        table.panel((wall - 0.48, middle + 0.06, 0.655), along, out, 0.66, 0.11, 0.008)
        for side in (-1, 1):
            for x in (wall - 0.44, wall - 0.08):
                y = middle + side * 0.76
                table.part.tube(((x, y, 0.64), (x, y + side * 0.05, 0.42), (x, y, 0.16), (x, y + side * 0.05, 0.0)), 0.028, 8, "mahogany", smooth=True)
            table.turned((wall - 0.27, middle + side * 0.56, 0.85), [(0.06, 0), (0.02, 0.05), (0.03, 0.14), (0.018, 0.24)], "gilt", 10)
            table.candle((wall - 0.27, middle + side * 0.56, 1.08), 0.18)
        table.part.block((wall - 0.26, middle, 0.85), (0.14, 0.22, 0.24), "whitemarble")
        table.leaf((wall - 0.34, middle, 0.98), along, out, 0.07, 0.15)
        self.builder.part("Solid_Bedroom_ConsoleCore").box((wall - 0.46, wall - 0.04), (middle - 0.78, middle + 0.78), (0.64, 0.79), "mahogany")
        glass = self.decor("Mirror")
        corner = Vector((wall, middle - 0.55, 1.45))
        glass.framed(corner, along, out, 1.10, 1.75, "mirror")
        top = Vector((wall - 0.05, middle, 3.38))
        glass.leaf(top + Vector((0, 0, 0.08)), along, out, 0.26, 0.50)
        for sign in (-1, 1):
            glass.scroll(top + along * sign * 0.36, along * sign, out, 0.20, 1, 0.034)
            glass.scroll(top + along * sign * 0.62 + Vector((0, 0, -0.20)), along * -sign, out, 0.16, 1, 0.030)
            for height, size, turn in ((2.75, 0.14, 1), (2.25, 0.12, -1), (1.75, 0.15, -1)):
                glass.scroll(Vector((wall - 0.05, middle + sign * 0.72, height)), along * sign, out, size, turn, 0.026)
            glass.leaf(Vector((wall - 0.05, middle + sign * 0.62, 1.38)), along, out, 0.14, 0.26)
        glass.leaf(Vector((wall - 0.05, middle, 1.30)), along, out, 0.22, 0.26)

    def build_nightstand(self, x):
        north = self.y[1]
        self.builder.part(f"Solid_Bedroom_Nightstand_{int(x * 10)}").box((x - 0.33, x + 0.33), (north - 0.52, north - 0.05), (0.16, 0.70), "mahogany")
        stand = self.decor(f"Nightstand_{int(x * 10)}")
        stand.part.box((x - 0.36, x + 0.36), (north - 0.55, north - 0.03), (0.70, 0.74), "creammarble")
        out, along = Vector((0, -1, 0)), Vector((1, 0, 0))
        for low in (0.22, 0.46):
            stand.panel((x - 0.28, north - 0.52, low), along, out, 0.56, 0.19, 0.009)
            stand.ball((x, north - 0.55, low + 0.095), 0.022, "gilt", 8)
        for side in (-1, 1):
            stand.part.tube(((x + side * 0.30, north - 0.48, 0.20), (x + side * 0.34, north - 0.52, 0.08), (x + side * 0.31, north - 0.50, 0.0)), 0.022, 6, "gilt", smooth=True)
        stand.turned((x, north - 0.28, 0.74), [(0.09, 0), (0.09, 0.03), (0.04, 0.06), (0.085, 0.16), (0.095, 0.24), (0.05, 0.36), (0.02, 0.40), (0.02, 0.48)], "gilt")
        stand.turned((x, north - 0.28, 1.14), [(0.21, 0), (0.12, 0.26)], "lampshade", 20)

    def build_floor(self):
        rug = self.builder.part("Decor_Bedroom_Carpet")
        rug.tile = 4.4
        rug.box((4.4, 8.8), (17.6, 22.0), (0.0, 0.012), "carpet")
