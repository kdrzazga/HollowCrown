import math

import bpy
from mathutils import Vector


class Part:
    def __init__(self, name, materials):
        self.name = name
        self.materials = materials
        self.slots = []
        self.vertices = []
        self.faces = []
        self.face_slots = []
        self.smooth_faces = []
        self.tile = 2.0
        self.picture_places = {}

    def solid(self, vertices, faces, material, smooth=False, picture_places=None):
        if material not in self.slots:
            self.slots.append(material)
        first = len(self.vertices)
        self.picture_places |= {first + index: place for index, place in enumerate(picture_places or ())}
        self.vertices += [Vector(vertex) for vertex in vertices]
        self.faces += [tuple(first + index for index in face) for face in faces]
        self.face_slots += [self.slots.index(material)] * len(faces)
        self.smooth_faces += [smooth] * len(faces)

    def box(self, x, y, z, material):
        corners = [(x[i], y[j], z[k]) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
        self.solid(corners, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], material)

    def block(self, center, size, material):
        x, y, floor = center
        width, depth, height = size
        self.box((x - width / 2, x + width / 2), (y - depth / 2, y + depth / 2), (floor, floor + height), material)

    def tube(self, path, radius, sides, material, closed=False, smooth=False):
        points = [Vector(point) for point in path]
        count = len(points)
        corners = []
        for index, point in enumerate(points):
            before = points[index - 1] if index or closed else point
            after = points[(index + 1) % count] if index < count - 1 or closed else point
            along = (after - before).normalized()
            first = along.cross(Vector((0.13, 0.97, 0.21))).normalized()
            second = along.cross(first)
            corners += [point + (first * math.cos(angle) + second * math.sin(angle)) * radius for angle in (2 * math.pi * side / sides for side in range(sides))]
        links = range(count if closed else count - 1)
        faces = [(link * sides + side, link * sides + (side + 1) % sides, (link + 1) % count * sides + (side + 1) % sides, (link + 1) % count * sides + side) for link in links for side in range(sides)]
        if not closed:
            faces += [tuple(reversed(range(sides))), tuple((count - 1) * sides + side for side in range(sides))]
        self.solid(corners, faces, material, smooth)

    def stairs(self, start, direction, side, count, run, rise, bottom, material):
        for step in range(count):
            near, far = start[0] + direction * step * run, start[0] + direction * (step + 1) * run
            top = start[1] + (step + 1) * rise
            self.box(tuple(sorted((near, far))), side, (bottom, top), material)

    def gable_roof(self, x, y, eaves, ridge, material, end_material):
        middle, thick, over = (y[0] + y[1]) / 2, 0.25, 0.45
        slope = (ridge - eaves) / (middle - y[0])
        for edge, sign in ((y[0] - over, 1), (y[1] + over, -1)):
            low = eaves - over * slope
            profile = [(edge, low), (middle, ridge), (middle, ridge + thick), (edge, low + thick)]
            corners = [(along, *point) for along in (x[0] - over, x[1] + over) for point in profile]
            faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            self.solid(corners, faces if sign > 0 else [face[::-1] for face in faces], material)
        for start, end in ((x[0], x[0] + 0.4), (x[1] - 0.4, x[1])):
            corners = [(along, *point) for along in (start, end) for point in ((y[0], eaves), (y[1], eaves), (middle, ridge))]
            self.solid(corners, [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], end_material)

    def create(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.vertices, [], self.faces)
        for slot in self.slots:
            mesh.materials.append(self.materials[slot])
        layer = mesh.uv_layers.new(name="UVMap")
        for polygon, slot, smooth in zip(mesh.polygons, self.face_slots, self.smooth_faces):
            polygon.material_index = slot
            polygon.use_smooth = smooth
            facing = max(range(3), key=lambda axis: abs(polygon.normal[axis]))
            axes = [axis for axis in range(3) if axis != facing]
            for loop in polygon.loop_indices:
                index = mesh.loops[loop].vertex_index
                place = mesh.vertices[index].co
                layer.data[loop].uv = self.picture_places.get(index) or (place[axes[0]] / self.tile, place[axes[1]] / self.tile)
        item = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(item)
