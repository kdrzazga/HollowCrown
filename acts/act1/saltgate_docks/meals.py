import math

from mathutils import Matrix, Vector


class Meal:
    def __init__(self, part, place):
        self.part = part
        self.place = Vector(place)
        self.servings = {"bread": self.bread, "chicken": self.chicken, "sausage": self.sausage}

    def serve(self, kind):
        self.plate()
        self.servings[kind]()

    def at(self, x, y, z):
        return self.place + Vector((x, y, z))

    def lump(self, center, radii, material, turn=0.0, tilt=0.0, rings=9, sides=16):
        spin = Matrix.Rotation(math.radians(turn), 3, "Z") @ Matrix.Rotation(math.radians(tilt), 3, "X")
        middle = self.at(*center)
        points = []
        for ring in range(rings + 1):
            angle = math.pi * ring / rings
            for side in range(sides):
                around = 2 * math.pi * side / sides
                points.append(middle + spin @ Vector((radii[0] * math.sin(angle) * math.cos(around), radii[1] * math.sin(angle) * math.sin(around), radii[2] * math.cos(angle))))
        faces = [(ring * sides + side, (ring + 1) * sides + side, (ring + 1) * sides + (side + 1) % sides, ring * sides + (side + 1) % sides) for ring in range(rings) for side in range(sides)]
        self.part.solid(points, faces, material, smooth=True)

    def tube(self, path, radius, material):
        self.part.tube([self.at(*point) for point in path], radius, 12, material, smooth=True)

    def plate(self):
        self.lump((0, 0, 0.010), (0.175, 0.175, 0.010), "planks", rings=4, sides=24)
        rim = [(0.165 * math.cos(angle), 0.165 * math.sin(angle), 0.018) for angle in (2 * math.pi * step / 24 for step in range(24))]
        self.part.tube([self.at(*point) for point in rim], 0.010, 8, "planks", closed=True, smooth=True)

    def bread(self):
        self.lump((0, 0, 0.062), (0.150, 0.085, 0.052), "crust", turn=25)
        for step in (-1, 0, 1):
            along = step * 0.062
            self.lump((along * 0.906, along * 0.423, 0.110 - abs(step) * 0.008), (0.013, 0.048, 0.009), "crumb", turn=50, rings=5, sides=10)

    def chicken(self):
        self.lump((0, 0, 0.080), (0.085, 0.120, 0.066), "roast")
        self.lump((0, -0.035, 0.105), (0.058, 0.080, 0.050), "roast")
        for side in (-1, 1):
            self.lump((side * 0.072, 0.060, 0.072), (0.034, 0.062, 0.036), "roast", turn=side * 18, tilt=14)
            self.tube(((side * 0.078, 0.105, 0.080), (side * 0.070, 0.150, 0.098)), 0.0075, "bone")
            self.lump((side * 0.069, 0.155, 0.100), (0.012, 0.010, 0.012), "bone", rings=5, sides=10)
            self.lump((side * 0.085, -0.045, 0.070), (0.020, 0.055, 0.022), "roast", turn=side * -22)

    def sausage(self):
        self.lump((0.01, 0.0, 0.019), (0.125, 0.105, 0.0035), "blood", rings=4, sides=20)
        arc = [(0.085 * math.cos(angle), 0.085 * math.sin(angle), 0.043) for angle in (math.radians(-40 + 250 * step / 16) for step in range(17))]
        self.tube(arc, 0.025, "blackpudding")
        for (x, y, z), (near_x, near_y, _) in ((arc[0], arc[1]), (arc[-1], arc[-2])):
            away = Vector((x - near_x, y - near_y, 0)).normalized()
            self.lump((x, y, z), (0.025, 0.025, 0.025), "blackpudding", rings=6, sides=12)
            self.tube(((x + away.x * 0.020, y + away.y * 0.020, z), (x + away.x * 0.045, y + away.y * 0.045, z + 0.006)), 0.005, "bone")
        for x, y, turn in ((-0.010, -0.020, 10), (0.022, 0.012, 60)):
            self.lump((x, y, 0.030), (0.026, 0.026, 0.009), "blackpudding", turn=turn, rings=5, sides=14)
            self.lump((x, y, 0.036), (0.020, 0.020, 0.005), "blood", turn=turn, rings=5, sides=14)
