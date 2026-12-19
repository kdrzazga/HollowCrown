import bmesh
import bpy
import numpy as np

from common.modelling.sculpting import fractal_noise, smoothstep


def linear(tone):
    return np.clip(np.asarray(tone, float), 0.001, 1) ** 2.2


def solid_noise(points, fineness, seed):
    x, y, z = points.T * fineness
    return 0.6 * fractal_noise(x + z * 0.5, y - z * 0.8, 4, seed) + 0.6 * fractal_noise(x * 0.7 - z, y * 0.8 + x * 0.5 + z * 0.3, 4, seed + 7)


class AshPainter:
    def __init__(self):
        self.ash = np.array([0.565, 0.520, 0.490])

    def spread(self, points):
        x, _, z = points.T
        limbs = 0.22 * smoothstep(0.17, 0.34, np.abs(x)) + 0.30 * smoothstep(0.55, 0.05, z)
        return 0.18 * smoothstep(-0.05, 0.20, x) + limbs

    def paint(self, mesh, tones):
        points = np.array([vertex.co for vertex in mesh.data.vertices])
        factors = np.ones((len(points), 3))
        for polygon in mesh.data.polygons:
            name = mesh.data.materials[polygon.material_index].name
            tone = next((tone for start, tone in tones.items() if name.startswith(start)), None)
            if tone is not None:
                factors[list(polygon.vertices)] = np.minimum(1, linear(self.ash * min(1, 1.12 * np.min(np.array(tone) / self.ash))) / linear(tone))
        blotches = solid_noise(points, 13, 51)
        amount = smoothstep(0.10, 0.26, blotches + self.spread(points))[:, None]
        veins = np.exp(-0.5 * (solid_noise(points, 26, 71) / 0.018) ** 2)[:, None]
        data = mesh.data.color_attributes["Occlusion"].data
        values = np.empty(len(data) * 4, np.float32)
        data.foreach_get("color", values)
        values = values.reshape(-1, 4)
        values[:, :3] *= (1 - amount + amount * factors) * (1 - 0.55 * veins * smoothstep(0.1, 0.9, amount))
        data.foreach_set("color", values.ravel())


class CrustGrower:
    def __init__(self, builder):
        self.builder = builder
        self.cell = 0.026
        self.lift = 0.0085
        self.random = np.random.default_rng(17)

    def plates(self, points):
        low, high = points.min(0) - 0.02, points.max(0) + 0.02
        count = int(np.prod(high - low) / self.cell**3 * 1.2) + 4
        seeds = low + self.random.random((count, 3)) * (high - low)
        nearest, second, owner = (np.empty(len(points)) for _ in range(3))
        for start in range(0, len(points), 2000):
            part = points[start : start + 2000]
            distance = np.linalg.norm(part[:, None] - seeds[None], axis=2)
            order = np.argpartition(distance, 1, axis=1)[:, :2]
            first, other = np.take_along_axis(distance, order, 1).T
            nearest[start : start + 2000], second[start : start + 2000], owner[start : start + 2000] = first, other, order[:, 0]
        heights = self.random.random(count)[owner.astype(int)]
        return heights, smoothstep(0.0006, 0.0060, second - nearest)

    def grow(self, name, source, bones, region, refine=0):
        obj = source.copy()
        obj.data = source.data.copy()
        obj.name = name
        bpy.context.collection.objects.link(obj)
        if refine:
            self.builder.apply_modifier(obj, "SUBSURF", subdivision_type="SIMPLE", levels=refine)
        points = np.array([vertex.co for vertex in obj.data.vertices])
        normals = np.array([vertex.normal for vertex in obj.data.vertices])
        amount = region(points)
        heights, inside = self.plates(points)
        edge = smoothstep(0.0, 0.10, amount)
        lift = -0.0012 + edge * (0.0030 + self.lift * (0.25 + 0.75 * heights) * inside)
        for vertex, place in zip(obj.data.vertices, points + normals * lift[:, None]):
            vertex.co = place
        edit = bmesh.new()
        edit.from_mesh(obj.data)
        bmesh.ops.delete(edit, geom=[vertex for vertex, kept in zip(list(edit.verts), amount > 0) if not kept], context="VERTS")
        edit.to_mesh(obj.data)
        edit.free()
        obj.data.materials.clear()
        obj.data.materials.append(self.builder.materials["ash"])
        for polygon in obj.data.polygons:
            polygon.material_index = 0
        self.builder.parts.append((obj, bones))
        return obj
