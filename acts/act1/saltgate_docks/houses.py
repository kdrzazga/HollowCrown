import math


class House:
    def __init__(self, number, corner, width, depth, height, side, rebels, meal):
        self.number = number
        self.width, self.depth, self.height = width, depth, height
        self.side = side
        self.rebels = rebels
        self.meal = meal
        self.mauled = False
        self.mirror = 1 if number % 2 else -1
        self.wall = 0.25
        self.lining = 0.06
        self.ceiling = 2.75
        self.door_half, self.door_height = 0.60, 2.15
        self.table_top = 0.78
        if side == "north":
            self.origin = corner[0] + width / 2, corner[1]
            self.right, self.inward = (1, 0), (0, 1)
            self.facing = 180
        else:
            self.origin = corner[0], corner[1] + width / 2
            self.right, self.inward = (0, 1), (-1, 0)
            self.facing = -90

    def point(self, aside, deep, height=0.0):
        return (
            self.origin[0] + self.right[0] * aside + self.inward[0] * deep,
            self.origin[1] + self.right[1] * aside + self.inward[1] * deep,
            height,
        )

    def box(self, part, aside, deep, heights, material):
        near, far = self.point(aside[0], deep[0]), self.point(aside[1], deep[1])
        part.box(tuple(sorted((near[0], far[0]))), tuple(sorted((near[1], far[1]))), heights, material)

    def block(self, part, aside, deep, floor, size, material):
        width, depth, height = size
        self.box(part, (aside - width / 2, aside + width / 2), (deep - depth / 2, deep + depth / 2), (floor, floor + height), material)

    def build_shell(self, part):
        half, door = self.width / 2, self.door_half
        top = self.ceiling + self.lining
        self.box(part, (-half, half), (0, self.depth), (top, self.height), "plaster")
        for aside in ((-half, -door), (door, half)):
            self.box(part, aside, (0, self.wall), (0, top), "plaster")
        self.box(part, (-door, door), (0, self.wall), (self.door_height, top), "plaster")
        self.box(part, (-half, half), (self.depth - self.wall, self.depth), (0, top), "plaster")
        for aside in ((-half, self.wall - half), (half - self.wall, half)):
            self.box(part, aside, (self.wall, self.depth - self.wall), (0, top), "plaster")

    def build_front(self, part):
        for offset in (-2.5, 2.5):
            self.box(part, (offset - 0.5, offset + 0.5), (-0.05, 0), (self.height - 2.4, self.height - 1.2), "iron")
        for aside in ((-0.72, -0.60), (0.60, 0.72)):
            self.box(part, aside, (-0.05, 0.02), (0, 2.27), "planks")
        self.box(part, (-0.72, 0.72), (-0.05, 0.02), (2.15, 2.27), "planks")

    def build_door(self, part):
        self.box(part, (-0.59, 0.59), (0.05, 0.12), (0.035, 2.14), "planks")
        for height in (0.35, 1.75):
            self.box(part, (-0.59, 0.35), (0.035, 0.135), (height, height + 0.08), "iron")
        self.box(part, (0.40, 0.52), (0.035, 0.135), (0.94, 1.14), "iron")

    def build_room(self, part):
        half, back = self.width / 2 - self.wall, self.depth - self.wall
        near, lining = self.wall, self.lining
        self.box(part, (-half, half), (0, back), (0, 0.03), "planks")
        self.box(part, (-half, half), (near, back), (self.ceiling, self.ceiling + lining), "planks")
        for aside in ((-half, lining - half), (half - lining, half)):
            self.box(part, aside, (near, back), (0.03, self.ceiling), "limewash")
        self.box(part, (-half, half), (back - lining, back), (0.03, self.ceiling), "limewash")
        for aside in ((-half, -self.door_half), (self.door_half, half)):
            self.box(part, aside, (near, near + lining), (0.03, self.ceiling), "limewash")
        self.box(part, (-self.door_half, self.door_half), (near, near + lining), (self.door_height, self.ceiling), "limewash")
        for deep in (self.depth * 0.36, self.depth * 0.68):
            self.box(part, (-half, half), (deep - 0.08, deep + 0.08), (self.ceiling - 0.16, self.ceiling), "planks")
        self.build_table(part)
        self.build_bed(part, half, back)
        self.build_hearth(part, back)
        self.build_stores(part, half)

    @property
    def table(self):
        return self.mirror * 2.05, self.depth * 0.52

    def build_table(self, part):
        aside, deep = self.table
        self.block(part, aside, deep, self.table_top - 0.07, (1.5, 0.8, 0.07), "planks")
        for end in (-0.62, 0.62):
            self.block(part, aside + end, deep, 0.03, (0.10, 0.66, self.table_top - 0.10), "planks")
        self.block(part, aside, deep + 0.75, 0.40, (1.4, 0.28, 0.06), "planks")
        for end in (-0.55, 0.55):
            self.block(part, aside + end, deep + 0.75, 0.03, (0.08, 0.24, 0.37), "planks")

    def build_bed(self, part, half, back):
        aside, deep = -self.mirror * (half - 0.70), back - 1.25
        self.block(part, aside, deep, 0.28, (1.0, 2.0, 0.14), "planks")
        self.block(part, aside, deep, 0.42, (0.92, 1.9, 0.13), "straw")
        self.block(part, aside, deep - 0.25, 0.53, (0.98, 1.3, 0.05), "blanket")
        for end in (-0.98, 0.98):
            self.block(part, aside, deep + end, 0.03, (1.0, 0.08, 0.80), "planks")

    def build_hearth(self, part, back):
        for aside in (-0.62, 0.62):
            self.block(part, aside, back - 0.36, 0.03, (0.26, 0.60, 1.10), "brick")
        self.block(part, 0, back - 0.36, 1.13, (1.50, 0.60, 0.20), "stone")
        self.block(part, 0, back - 0.26, 1.33, (1.10, 0.40, self.ceiling - 1.33), "brick")
        self.block(part, 0, back - 0.30, 0.03, (0.90, 0.40, 0.08), "stone")
        for aside, height in ((-0.14, 0.22), (0.02, 0.34), (0.16, 0.18)):
            self.block(part, aside, back - 0.30, 0.11, (0.11, 0.12, height), "flame")

    def build_stores(self, part, half):
        aside = self.mirror * (half - 0.55)
        self.block(part, aside, 0.95, 0.03, (0.8, 0.8, 0.8), "crate")
        self.block(part, aside, 0.90, 0.83, (0.5, 0.5, 0.5), "crate")
        shelf = -self.mirror * (half - 0.30)
        for height in (0.45, 0.95, 1.45):
            self.block(part, shelf, 1.60, height, (0.44, 1.4, 0.05), "planks")
        for end in (-0.68, 0.68):
            self.block(part, shelf, 1.60 + end, 0.03, (0.44, 0.06, 1.75), "planks")

    def guard_posts(self):
        posts = (0.2, self.depth * 0.50), (-self.mirror * 0.9, self.depth * 0.66), (-self.mirror * 1.3, self.depth * 0.36)
        return [self.point(aside, deep, 0.03) for aside, deep in posts[:self.rebels]]

    def fallen_posts(self):
        posts = (self.mirror * 0.35, self.depth * 0.48), (-self.mirror * 1.05, self.depth * 0.50)
        return [self.point(aside, deep, 0.03) for aside, deep in posts[:self.rebels]]

    def dog_post(self):
        return self.point(-self.mirror * 0.30, self.depth * 0.44, 0.03)

    def build_blood(self, part):
        for index, (x, y, floor) in enumerate(self.fallen_posts()):
            away = 1.25 if index % 2 == 0 else -1.25
            self.build_pool(part, x + self.inward[0] * away, y + self.inward[1] * away, floor)

    def build_pool(self, part, x, y, floor):
        corners = 22
        rim = []
        for corner in range(corners):
            angle = 2 * math.pi * corner / corners
            radius = 0.46 + 0.07 * math.sin(3 * angle + x) + 0.04 * math.sin(7 * angle + y)
            rim.append((x + radius * math.cos(angle), y + radius * math.sin(angle)))
        points = [(*place, height) for height in (floor, floor + 0.004) for place in rim]
        sides = [(corner, (corner + 1) % corners, corners + (corner + 1) % corners, corners + corner) for corner in range(corners)]
        part.solid(points, [tuple(range(corners, 2 * corners)), *sides], "blood")

    def ways(self):
        return [self.point(0, deep, height) for deep, height in ((-0.9, 0.0), (1.1, 0.03), (self.depth * 0.55, 0.03))]

    def lamp(self):
        return self.point(0, self.depth * 0.55, 1.9)

    def servings(self):
        aside, deep = self.table
        places = (aside - 0.45, deep - 0.05), (aside + 0.10, deep + 0.10), (aside + 0.52, deep - 0.12)
        return [(kind, self.point(*place, self.table_top)) for kind, place in zip(self.meal, places) if kind]


def street_houses():
    houses = [
        House(1, (-28, 0), 9, 6, 6.2, "west", 1, ("", "", "bread")),
        House(2, (-28, 9), 9, 6, 7.4, "west", 0, ("bread", "chicken")),
        House(3, (-28, 18), 8, 6, 5.8, "west", 2, ("sausage", "bread")),
        House(4, (-28, 26), 8, 6, 6.8, "west", 1, ("chicken",)),
        House(5, (-26, 34), 9, 8, 7.5, "north", 2, ("bread", "sausage")),
        House(6, (-17, 34), 8, 8, 5.5, "north", 0, ("sausage", "chicken")),
        House(7, (-9, 34), 10, 8, 8.0, "north", 3, ("chicken", "bread", "sausage")),
        House(8, (1, 34), 9, 8, 6.5, "north", 1, ("bread",)),
        House(9, (10, 34), 8, 8, 5.6, "north", 2, ("sausage", "bread")),
        House(10, (18, 34), 9, 8, 7.2, "north", 0, ("chicken", "sausage")),
        House(11, (27, 34), 7, 8, 6.0, "north", 1, ("bread", "sausage")),
    ]
    for house in houses:
        house.mauled = house.number in (3, 5, 9)
    return houses
