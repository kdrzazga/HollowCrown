import math

import bpy


class Lettering:
    def __init__(self, font):
        self.font = bpy.data.fonts.load(str(font))
        self.curve_steps = 3

    def shapes(self, text):
        curve = bpy.data.curves.new("Lettering", "FONT")
        curve.body, curve.font = text, self.font
        curve.extrude, curve.resolution_u = 0.5, self.curve_steps
        item = bpy.data.objects.new("Lettering", curve)
        bpy.context.scene.collection.objects.link(item)
        mesh = bpy.data.meshes.new_from_object(item.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        points = [tuple(vertex.co) for vertex in mesh.vertices]
        faces = [tuple(polygon.vertices) for polygon in mesh.polygons]
        bpy.data.objects.remove(item)
        bpy.data.meshes.remove(mesh)
        return points, faces

    def carve(self, part, text, x, z, front, relief, material):
        points, faces = self.shapes(text)
        (left, right), (low, high) = ((min(point[axis] for point in points), max(point[axis] for point in points)) for axis in (0, 1))
        scale = min((x[1] - x[0]) / (right - left), (z[1] - z[0]) / (high - low))
        across, up = (x[0] + x[1]) / 2 - (left + right) / 2 * scale, (z[0] + z[1]) / 2 - (low + high) / 2 * scale
        part.solid([(across + px * scale, front - (pz + 0.5) * relief, up + py * scale) for px, py, pz in points], faces, material)


class CoatOfArms:
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.rim = 0.86
        self.curve_steps = 6

    def outline(self, share):
        half, top, waist, tip = self.width / 2 * share, self.height / 2 * share, 0.0, -self.height / 2 * share
        angles = [math.pi / 2 * step / self.curve_steps for step in range(self.curve_steps + 1)]
        right = [(half * math.sin(angle), tip + (waist - tip) * (1 - math.cos(angle))) for angle in angles]
        left = [(-across, up) for across, up in reversed(right[1:])]
        return right + [(half, top), (-half, top)] + left

    def plate(self, part, centre, share, back, front, material):
        x, z = centre
        ring = self.outline(share)
        count = len(ring)
        corners = [(x + across, y, z + up) for y in (front, back) for across, up in ring]
        sides = [(index, index + count, (index + 1) % count + count, (index + 1) % count) for index in range(count)]
        part.solid(corners, [tuple(range(count)), tuple(reversed(range(count, 2 * count))), *sides], material)

    def build(self, part, centre, front):
        x, z = centre
        self.plate(part, centre, 1.0, front, front - 0.06, "brass")
        self.plate(part, centre, self.rim, front - 0.06, front - 0.08, "bookleather")
        charge = front - 0.08
        for side in (-1, 1):
            middle = x + side * self.width * 0.15
            part.box((middle - self.width * 0.13, middle + self.width * 0.13), (charge - 0.03, charge), (z - self.height * 0.06, z + self.height * 0.18), "paper")
        for step in (-1, 0, 1):
            part.box((x + step * self.width * 0.2 - 0.05, x + step * self.width * 0.2 + 0.05), (charge - 0.03, charge), (z + self.height * 0.24, z + self.height * 0.34), "brass")
        part.box((x - self.width * 0.22, x + self.width * 0.22), (charge - 0.03, charge), (z + self.height * 0.22, z + self.height * 0.25), "brass")


class Signboard:
    def __init__(self, lettering, lines):
        self.lettering, self.lines = lettering, lines
        self.border, self.relief = 0.14, 0.05
        self.arms_width, self.arms_height, self.margin = 1.5, 1.9, 0.3

    def build(self, part, x, y, z):
        front = y[0]
        part.box(x, y, z, "planks")
        self.build_border(part, x, front, z)
        edge = self.border + self.margin
        for middle in (x[0] + edge + self.arms_width / 2, x[1] - edge - self.arms_width / 2):
            CoatOfArms(self.arms_width, self.arms_height).build(part, (middle, (z[0] + z[1]) / 2), front)
        inset = edge + self.arms_width + self.margin
        room = z[1] - z[0] - 2 * self.border - self.margin * (len(self.lines) + 1) * 0.6
        height = room / len(self.lines)
        top = z[1] - self.border - self.margin * 0.6
        for line in self.lines:
            self.lettering.carve(part, line, (x[0] + inset, x[1] - inset), (top - height, top), front, self.relief, "brass")
            top -= height + self.margin * 0.6

    def build_border(self, part, x, front, z):
        depth = front - 0.06, front
        for low in (z[0], z[1] - self.border):
            part.box(x, depth, (low, low + self.border), "brass")
        for left in (x[0], x[1] - self.border):
            part.box((left, left + self.border), depth, (z[0] + self.border, z[1] - self.border), "brass")
