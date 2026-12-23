import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


class MaskBuilder:
    def __init__(self):
        self.folder = Path(__file__).resolve().parent
        self.eye_x, self.eye_height = 0.0320, 1.7425
        self.lift = 0.0045
        self.columns, self.rows, self.span = 144, 56, 78.0
        self.eye_size, self.rim_size = 1.0, 1.32
        self.low, self.high = -0.034, 0.040

    def face(self):
        points, polygons = [], []
        for name in ("Skin", "Eyes"):
            item = bpy.data.objects[f"AldrenVey_{name}"]
            first = len(points)
            points += [item.matrix_world @ vertex.co for vertex in item.data.vertices]
            polygons += [tuple(first + index for index in polygon.vertices) for polygon in item.data.polygons]
        return BVHTree.FromPolygons(points, polygons)

    def edges(self, turn):
        share = abs(turn) / self.span
        nose = math.exp(-((turn / 11.0) ** 2))
        low = self.low - 0.012 * nose + 0.020 * share ** 2
        high = self.high + 0.012 * math.sin(math.pi * min(1.0, share * 1.15)) - 0.012 * nose
        return self.eye_height + low, self.eye_height + high

    def points(self, face):
        for row in range(self.rows + 1):
            for column in range(self.columns + 1):
                turn = (2 * column / self.columns - 1) * self.span
                low, high = self.edges(turn)
                height = low + (high - low) * row / self.rows
                angle = math.radians(turn)
                way = Vector((math.sin(angle), -math.cos(angle), 0))
                hit, *_ = face.ray_cast(Vector((0, 0, height)) + way * 0.4, -way, 0.4)
                yield (hit or Vector((0, 0, height)) + way * 0.075) + way * self.lift

    def smoothed(self, points):
        wide = self.columns + 1
        for _ in range(10):
            points = [self.average(points, index, wide) for index in range(len(points))]
        return points

    def average(self, points, index, wide):
        row, column = divmod(index, wide)
        around = [points[r * wide + c] for r, c in ((row - 1, column), (row + 1, column), (row, column - 1), (row, column + 1)) if 0 <= r <= self.rows and 0 <= c < wide]
        middle = sum(around, Vector()) / len(around)
        return points[index].lerp(middle, 0.4)

    def eye_distance(self, point):
        return math.hypot((abs(point.x) - self.eye_x) / 0.0190, (point.z - self.eye_height) / 0.0105)

    def cells_within(self, cells, points, size):
        return {cell for cell in cells if self.eye_distance(sum((points[index] for index in cell), Vector()) / 4) < size}

    def round_edge(self, cells, points, size):
        inside = self.cells_within(cells, points, size)
        inner = {index for cell in inside for index in cell}
        outer = {index for cell in cells if cell not in inside for index in cell}
        for index in inner & outer:
            point = points[index]
            share = size / self.eye_distance(point)
            side = math.copysign(1, point.x)
            points[index] = Vector((side * (self.eye_x + (abs(point.x) - self.eye_x) * share), point.y, self.eye_height + (point.z - self.eye_height) * share))
        return inside

    def material(self, name, colour, metallic, roughness):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        shader = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value = (*colour, 1)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness
        return material

    def build(self):
        bpy.ops.wm.open_mainfile(filepath=str(self.folder / "AldrenVey.blend"))
        points = self.smoothed(list(self.points(self.face())))
        wide = self.columns + 1
        cells = [(row * wide + column, row * wide + column + 1, (row + 1) * wide + column + 1, (row + 1) * wide + column) for row in range(self.rows) for column in range(self.columns)]
        holes = self.round_edge(cells, points, self.eye_size)
        rims = self.round_edge(cells, points, self.rim_size)
        faces = [cell for cell in cells if cell not in holes]
        mesh = bpy.data.meshes.new("Mask")
        mesh.from_pydata(points, [], faces)
        mesh.materials.append(self.material("MaskNight", (0.045, 0.035, 0.060), 0.1, 0.35))
        mesh.materials.append(self.material("MaskGilt", (0.72, 0.48, 0.16), 0.8, 0.30))
        for polygon in mesh.polygons:
            polygon.use_smooth = True
            row = polygon.vertices[0] // wide
            polygon.material_index = 1 if faces[polygon.index] in rims or row in (0, 1, self.rows - 2, self.rows - 1) else 0
        mask = bpy.data.objects.new("Mask", mesh)
        bpy.context.scene.collection.objects.link(mask)
        bpy.context.view_layer.objects.active = mask
        thick = mask.modifiers.new("thick", "SOLIDIFY")
        thick.thickness, thick.offset = 0.0022, 1.0 if mesh.polygons[0].normal.y < 0 else -1.0
        for item in bpy.context.scene.objects:
            item.select_set(item == mask)
        bpy.ops.export_scene.gltf(filepath=str(self.folder / "Mask.glb"), export_format="GLB", use_selection=True, export_yup=True, export_apply=True, export_animations=False)
        print("MASK", len(faces), "faces")


if __name__ == "__main__":
    MaskBuilder().build()
