import math

from mathutils import Vector

from game.modelling.ornaments import Ornaments


class Ballroom:
    def __init__(self, builder):
        self.builder = builder
        self.x, self.y = builder.rooms["Ballroom"]
        self.edges = [self.x[0] + 5.0 * step for step in range(9)] + [self.x[0] + 44.0, self.x[1]]
        self.bays = len(self.edges) - 1
        self.spring, self.apex = 6.2, 9.2
        self.ceiling_copies = 2
        self.doors = {"south": (3,), "north": (1, 6)}
        self.chandeliers = (5.0, 15.0, 25.0, 35.0, 44.0)

    def build(self):
        self.build_vault()
        self.build_ribs()
        for side in ("south", "north"):
            for bay in range(self.bays):
                self.build_bay(side, bay)
            self.build_pilasters(side)
        self.build_entablature()
        self.build_ends()
        self.build_dais()
        self.build_seats()
        for number, x in enumerate(self.chandeliers, 1):
            crown = Ornaments(self.builder.part(f"Decor_Ballroom_Chandelier_{number}"))
            crown.chandelier((x, 6.0, 4.7), self.apex, 1.15, 3, 14)

    def middle(self, bay):
        return (self.edges[bay] + self.edges[bay + 1]) / 2

    def vault_point(self, angle, inset=0.0):
        middle, half = (self.y[0] + self.y[1]) / 2, (self.y[1] - self.y[0]) / 2
        return middle - (half - inset) * math.cos(angle), self.spring + (self.apex - self.spring - inset) * math.sin(angle)

    def build_vault(self):
        steps, slices = 28, 4
        points = [self.vault_point(math.pi * step / steps) for step in range(steps + 1)]
        walked = [0.0]
        for before, after in zip(points, points[1:]):
            walked.append(walked[-1] + math.dist(before, after))
        length = (self.x[1] - self.x[0]) / self.ceiling_copies
        for copy in range(self.ceiling_copies):
            vault = self.builder.part(f"Decor_Ballroom_Vault_{copy + 1}")
            west, wide = self.x[0] + copy * length, slices + 1
            corners = [(west + length * piece / slices, *point) for point in points for piece in range(wide)]
            places = [(1 - piece / slices, far / walked[-1]) for far in walked for piece in range(wide)]
            faces = [(row * wide + piece, (row + 1) * wide + piece, (row + 1) * wide + piece + 1, row * wide + piece + 1) for row in range(steps) for piece in range(slices)]
            vault.solid(corners, faces, "ceilingpainting", smooth=True, picture_places=places)

    def build_ribs(self):
        ribs = self.builder.part("Decor_Ballroom_Ribs")
        for x in (self.x[0] + 0.30, *(self.x[0] + (self.x[1] - self.x[0]) * copy / self.ceiling_copies for copy in range(1, self.ceiling_copies)), self.x[1] - 0.30):
            for aside in (-0.22, 0.0, 0.22):
                inset = 0.10 if aside else 0.05
                ribs.tube([(x + aside, *self.vault_point(math.pi * step / 24, inset)) for step in range(25)], 0.05 if aside else 0.11, 6, "gilt", smooth=True)

    def side(self, side):
        return (self.y[0], Vector((0, 1, 0))) if side == "south" else (self.y[1], Vector((0, -1, 0)))

    def build_bay(self, side, bay):
        wall, out = self.side(side)
        middle = self.middle(bay)
        narrowed = (self.edges[bay + 1] - self.edges[bay]) / 5.0
        ornaments = Ornaments(self.builder.part(f"Decor_Ballroom_{side.title()}Bay_{bay + 1}"))
        along = Vector((1, 0, 0))
        center = Vector((middle, wall, 0))
        if bay in self.doors[side]:
            wide, high = (2.4, 3.4) if side == "south" else (1.6, 2.8)
            ornaments.panel((middle - wide / 2 - 0.10, wall, 0.02), along, out, wide + 0.20, high + 0.08, 0.05)
            ornaments.leaf(center + out * 0.05 + Vector((0, 0, high + 0.42)), along, out, 0.45, 0.60)
            for sign in (-1, 1):
                ornaments.scroll(center + along * sign * 0.62 + Vector((0, 0, high + 0.36)), along * sign, out, 0.26, 1, 0.035)
            arch = [point + out * 0.05 for point in ornaments.arch(center, along, out, 3.0, 4.2, high + 0.8)]
            ornaments.part.tube(arch, 0.05, 8, "gilt", smooth=True)
        else:
            ornaments.arched_window(center, along, out, 2.5, 3.9, 0.55, "moonglass" if side == "south" else "mirror", 4)
            ornaments.panel((middle - 1.2, wall, 0.10), along, out, 2.4, 0.36)
        for sign in (-1, 1):
            ornaments.scroll(center + along * sign * 1.55 * narrowed + out * 0.03 + Vector((0, 0, 5.15)), along * -sign, out, 0.30, 1, 0.030)

    def build_pilasters(self, side):
        wall, out = self.side(side)
        for number in range(self.bays + 1):
            x = self.edges[number]
            x = min(self.x[1] - 0.45, max(self.x[0] + 0.45, x))
            near, far = sorted((wall, wall + out.y * 0.28))
            deep = tuple(sorted((wall, wall + out.y * 0.34)))
            column = self.builder.part(f"Solid_Ballroom_{side.title()}Pilaster_{number + 1}")
            column.box((x - 0.45, x + 0.45), deep, (0, 0.95), "bluemarble")
            column.box((x - 0.36, x + 0.36), (near, far), (1.05, 4.85), "whitemarble")
            trim = self.builder.part(f"Decor_Ballroom_{side.title()}Capital_{number + 1}")
            ornaments = Ornaments(trim)
            for low, high, grown in ((0.0, 0.10, 0.05), (0.90, 1.05, 0.05), (4.80, 4.90, 0.02), (5.28, 5.40, 0.10)):
                trim.box((x - 0.45 - grown, x + 0.45 + grown), tuple(sorted((wall, wall + out.y * (0.34 + grown)))), (low, high), "gilt")
            trim.box((x - 0.38, x + 0.38), (near, far), (4.88, 5.30), "gilt")
            face = Vector((x, wall, 0)) + out * 0.28
            along = Vector((1, 0, 0))
            for sign in (-1, 1):
                ornaments.scroll(face + along * sign * 0.24 + Vector((0, 0, 5.16)), along * sign, out, 0.15, 1, 0.032)
                ornaments.leaf(face + along * sign * 0.18 + Vector((0, 0, 4.98)), along, out, 0.13, 0.26)
            ornaments.leaf(face + Vector((0, 0, 5.02)), along, out, 0.16, 0.36)
            ornaments.panel((x - 0.26, wall + out.y * 0.28, 1.25), along, out, 0.52, 3.35)
            ornaments.panel((x - 0.32, wall + out.y * 0.34, 0.22), along, out, 0.64, 0.58)
            if 0 < number < self.bays:
                ornaments.sconce(face + Vector((0, 0, 2.35)), (out.x, out.y))

    def build_entablature(self):
        trim = self.builder.part("Decor_Ballroom_Entablature")
        for side in ("south", "north"):
            wall, out = self.side(side)
            for low, high, deep, material in ((5.40, 5.52, 0.42, "gilt"), (5.52, 5.86, 0.34, "creammarble"), (5.86, 5.98, 0.46, "gilt"), (5.98, 6.12, 0.56, "whitemarble"), (6.12, 6.22, 0.62, "gilt")):
                trim.box(self.x, tuple(sorted((wall, wall + out.y * deep))), (low, high), material)
            ornaments = Ornaments(trim)
            for step in range(48):
                x = self.x[0] + 0.5 + step
                ornaments.leaf(Vector((x, wall, 5.69)) + out * 0.34, Vector((1, 0, 0)), out, 0.12, 0.24)

    def build_ends(self):
        for name, x, out in (("West", self.x[0], Vector((1, 0, 0))), ("East", self.x[1], Vector((-1, 0, 0)))):
            ornaments = Ornaments(self.builder.part(f"Decor_Ballroom_{name}End"))
            along = Vector((0, 1, 0))
            for y in (2.2, 9.8):
                ornaments.arched_window(Vector((x, y, 0)), along, out, 1.8, 3.6, 0.55, "mirror")
            center = Vector((x, 6.0, 0))
            arch = [point + out * 0.05 for point in ornaments.arch(center, along, out, 3.5, 3.4, 0.0)]
            ornaments.part.tube(arch, 0.10, 8, "gilt", smooth=True)
            ornaments.leaf(center + out * 0.10 + Vector((0, 0, 5.62)), along, out, 0.55, 0.80)
            for sign in (-1, 1):
                ornaments.scroll(center + along * sign * 0.95 + out * 0.05 + Vector((0, 0, 5.55)), along * sign, out, 0.40, 1, 0.05)
            ornaments.part.box(tuple(sorted((x, x + out.x * 0.45))), self.y, (5.98, 6.22), "gilt")
            for step in range(24):
                y = 0.5 + step * 11.0 / 23
                ornaments.turned((x + out.x * 0.30, y, 6.22), [(0.05, 0), (0.09, 0.22), (0.045, 0.42), (0.07, 0.62)], "whitemarble", 8)
            ornaments.part.box(tuple(sorted((x + out.x * 0.18, x + out.x * 0.42))), self.y, (6.84, 6.94), "gilt")

    def build_dais(self):
        west = self.x[1] - 3.2
        dais = self.builder.part("Solid_Ballroom_Dais")
        dais.box((west, self.x[1]), (3.4, 8.6), (0, 0.18), "bluemarble")
        dais.box((west + 0.5, self.x[1]), (3.8, 8.2), (0.18, 0.36), "whitemarble")
        drape = Ornaments(self.builder.part("Decor_Ballroom_Drape"))
        back = self.x[1] - 0.12
        drape.curtain((back, 4.45), (back, 5.95), (-1, 0), 4.6, 0.38, "redvelvet", 7)
        drape.curtain((back, 6.05), (back, 7.55), (-1, 0), 4.6, 0.38, "redvelvet", 7)
        drape.valance((back - 0.10, 4.35), (back - 0.10, 7.65), (-1, 0), 4.85, 0.80, 5, "redbrocade")
        drape.armchair(self.x[1] - 1.1, 6.0, 0.36, math.pi / 2)

    def build_seats(self):
        seats = Ornaments(self.builder.part("Decor_Ballroom_Seats"))
        cores = self.builder.part("Solid_Ballroom_SeatCores")
        for bay in range(self.bays):
            middle = self.middle(bay)
            for side, y, turn in (("south", 0.62, 0.0), ("north", self.y[1] - 0.62, math.pi)):
                if bay in self.doors[side]:
                    continue
                for aside in (-0.85, 0.85):
                    seats.armchair(middle + aside, y, 0.0, turn)
                    cores.block((middle + aside, y, 0.05), (0.5, 0.45, 0.36), "redvelvet")
