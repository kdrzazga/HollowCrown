import math


class HayYard:
    def __init__(self, part, marker):
        self.part, self.marker = part, marker
        self.x, self.y = (73.4, 94.6), (24.0, 33.0)
        self.edge, self.wall_height = 0.6, 7.0
        self.stack = 90.1, 25.0
        self.sides = 18
        self.rings = (1.55, 0.0), (1.70, 0.45), (1.62, 1.00), (1.30, 1.60), (0.80, 2.15), (0.25, 2.50)

    def build(self):
        (west, east), (south, north) = self.x, self.y
        self.part("Solid_Ground_Yard").box((west, east), (south, north + self.edge), (-1.0, 0), "earth")
        walls = self.part("Solid_YardWalls")
        walls.box((west, west + self.edge), (south, north), (0, self.wall_height), "sandstone")
        walls.box((west, east), (north, north + self.edge), (0, self.wall_height), "sandstone")
        self.build_stack()
        self.build_clutter()

    def build_stack(self):
        points = []
        for ring, (radius, height) in enumerate(self.rings):
            for side in range(self.sides):
                angle = 2 * math.pi * side / self.sides
                shaggy = radius * (1 + 0.05 * math.sin(3 * angle + ring) + 0.04 * math.sin(7 * angle + 2 * ring))
                points.append((self.stack[0] + shaggy * math.cos(angle), self.stack[1] + shaggy * math.sin(angle), height))
        faces = [tuple(range((len(self.rings) - 1) * self.sides, len(points)))]
        for ring in range(len(self.rings) - 1):
            for side in range(self.sides):
                following = (side + 1) % self.sides
                low, high = ring * self.sides, (ring + 1) * self.sides
                faces.append((low + side, low + following, high + following, high + side))
        self.part("Solid_HayStack").solid(points, faces, "straw", smooth=True)
        loose = self.part("Decor_LooseHay")
        for dx, dy, size in ((-1.9, 0.7, (0.9, 0.6, 0.05)), (0.4, -2.0, (1.3, 0.7, 0.04)), (1.9, 1.2, (0.7, 0.9, 0.06)), (-0.9, 2.0, (0.8, 0.8, 0.05))):
            loose.block((self.stack[0] + dx, self.stack[1] + dy, 0), size, "straw")

    def build_clutter(self):
        clutter = self.part("Solid_YardClutter")
        for x, y, size in ((75.0, 31.8, (1.2, 1.2, 1.2)), (76.4, 32.2, (0.9, 0.9, 0.9)), (93.0, 32.0, (1.6, 1.2, 0.9))):
            clutter.block((x, y, 0), size, "crate")
        logs = self.part("Solid_YardLogs")
        for row, count in enumerate((5, 4, 3)):
            for log in range(count):
                logs.block((82.0 + 0.32 * (log + row / 2), 32.2, 0.28 * row), (0.28, 1.4, 0.27), "darkgreywood")
        post = self.part("Decor_YardLamp")
        post.block((79.0, 32.6, 0), (0.14, 0.14, 3.0), "iron")
        post.block((79.0, 32.6, 3.0), (0.3, 0.3, 0.35), "brass")

    def place_markers(self):
        x, y = self.stack
        self.marker("HayStack", (x, y, 0))
        self.marker("Light_Yard", (79.0, 32.4, 2.9))
        self.marker("HouseLight_Hay", (x, y - 0.6, 3.2))
        for number, (dx, dy, height) in enumerate(((0.0, -1.25, 0.5), (0.0, 0.0, 2.3), (-1.0, -0.4, 1.0), (1.0, -0.3, 1.0), (0.3, 0.9, 1.3), (-0.8, 0.9, 0.7), (0.9, 0.9, 0.6)), 1):
            self.marker(f"HayFlame_{number}", (x + dx, y + dy, height))
        for number, (refuge_x, refuge_y) in enumerate(((68.5, -1.2), (67.0, 0.9), (66.0, -2.6), (65.2, -0.6)), 1):
            self.marker(f"Refuge_{number}", (refuge_x, refuge_y, 0), -90)

    def ways(self):
        return [(x, y, 0) for x, y in ((75.8, 23.0), (80.0, 24.6), (86.6, 24.6), (86.6, 29.0), (79.0, 29.5), (91.0, 29.6))]
