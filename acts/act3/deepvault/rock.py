import math
import random


class RockLining:
    def __init__(self, builder, roughness=0.24, jitter=0.11, growth=0.22, cell=1.1):
        self.builder = builder
        self.roughness, self.jitter, self.growth, self.cell = roughness, jitter, growth, cell
        self.chunk = 12
        self.count = 0

    def shifted(self, point, floor):
        x, y, z = point
        chance = random.Random(f"{x:.2f} {y:.2f} {z:.2f}")
        waves = (
            math.sin(1.3 * x + 0.7 * y + 2.1 * z) + 0.6 * math.sin(2.9 * y - 1.7 * z + 1.1 * x),
            math.sin(1.5 * y + 0.8 * x - 1.9 * z) + 0.6 * math.sin(2.7 * x + 1.6 * z - 0.9 * y),
            math.sin(1.4 * x - 1.2 * y) + 0.6 * math.sin(2.6 * y + 2.3 * x),
        )
        shifts = [self.roughness * wave / 1.6 + chance.uniform(-self.jitter, self.jitter) for wave in waves]
        return x + shifts[0], y + shifts[1], z + shifts[2] * min(1.0, max(0.0, z - floor))

    def cuts(self, span, edges):
        fixed = sorted({*span, *(edge for edge in edges if span[0] < edge < span[1])})
        lines = [fixed[0]]
        for start, end in zip(fixed, fixed[1:]):
            steps = max(1, math.ceil((end - start) / self.cell))
            lines += [start + (end - start) * step / steps for step in range(1, steps + 1)]
        return lines

    def room(self, x, y, z, openings=None, skip=(), ground="earth", roof="rock", wall="rock"):
        openings = openings or {}
        floor = z[0]
        west, east = (x[0] - (0 if "west" in skip else self.growth), x[1] + (0 if "east" in skip else self.growth))
        south, north = (y[0] - (0 if "south" in skip else self.growth), y[1] + (0 if "north" in skip else self.growth))
        top = z[1] + self.growth
        doors = lambda *sides: [door for side in sides for door in openings.get(side, ())]
        columns = self.cuts((west, east), [edge for door in doors("south", "north") for edge in door[:2]])
        rows = self.cuts((south, north), [edge for door in doors("west", "east") for edge in door[:2]])
        levels = self.cuts((floor, top), [edge for door in doors("west", "east", "south", "north") for edge in door[2:]])
        faces = {
            "south": (columns, levels, lambda u, v: (u, south, v), False, wall),
            "north": (columns, levels, lambda u, v: (u, north, v), True, wall),
            "west": (rows, levels, lambda u, v: (west, u, v), True, wall),
            "east": (rows, levels, lambda u, v: (east, u, v), False, wall),
            "floor": (columns, rows, lambda u, v: (u, v, floor), True, ground),
            "roof": (columns, rows, lambda u, v: (u, v, top), False, roof),
        }
        for side, face in faces.items():
            if side not in skip:
                self.lay_face(*face, openings.get(side, ()), floor)

    def passage(self, name, span, half_width, height, ground_at, step=1.5):
        side, top = half_width + self.growth, height + self.growth
        ring = [(-side, 0), (-0.55, 0), (0.55, 0), (side, 0), (side, 1.1), (side, 2.2), (side, top), (0.6, top), (-0.6, top), (-side, top), (-side, 2.2), (-side, 1.1)]
        count, sides = round((span[1] - span[0]) / step), len(ring)
        points = []
        for number in range(count + 1):
            along = span[0] + (span[1] - span[0]) * number / count
            for y, z in ring:
                x, across, up = self.shifted((along, y, z), 0.0)
                points.append((x, across, up + ground_at(x)))
        faces = {"earth": [], "rock": []}
        for number in range(count):
            for corner in range(sides):
                first, second = number * sides + corner, number * sides + (corner + 1) % sides
                ahead, beyond = first + sides, second + sides
                faces["earth" if corner < 3 else "rock"] += [(first, ahead, beyond), (first, beyond, second)] if (number + corner) % 2 else [(first, ahead, second), (ahead, beyond, second)]
        part = self.builder.part(name)
        for material, triangles in faces.items():
            part.solid(points, triangles, material)

    def lay_face(self, across, along, place, ahead, material, openings, floor):
        for left in range(0, len(across) - 1, self.chunk):
            for low in range(0, len(along) - 1, self.chunk):
                self.lay_chunk(across[left:left + self.chunk + 1], along[low:low + self.chunk + 1], place, ahead, material, openings, floor)

    def lay_chunk(self, across, along, place, ahead, material, openings, floor):
        points = [self.shifted(place(u, v), floor) for v in along for u in across]
        width, triangles = len(across), []
        for row in range(len(along) - 1):
            for column in range(width - 1):
                middle = (across[column] + across[column + 1]) / 2, (along[row] + along[row + 1]) / 2
                if any(door[0] < middle[0] < door[1] and door[2] < middle[1] < door[3] for door in openings):
                    continue
                first = row * width + column
                near, right, far, left = first, first + 1, first + width + 1, first + width
                pair = [(near, right, far), (near, far, left)] if (row + column) % 2 else [(near, right, left), (right, far, left)]
                triangles += pair if ahead else [triangle[::-1] for triangle in pair]
        if triangles:
            self.count += 1
            self.builder.part(f"Decor_Rock_{self.count}").solid(points, triangles, material)
