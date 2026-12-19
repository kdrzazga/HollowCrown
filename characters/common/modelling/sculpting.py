import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector


def smoothstep(low, high, value):
    t = np.clip((value - low) / (high - low), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def bump(dx, dz, width, height):
    return np.exp(-0.5 * ((dx / width) ** 2 + (dz / height) ** 2))


def monotone_curve(keys, values, at):
    keys, values = np.asarray(keys, float), np.asarray(values, float)
    steps = np.diff(keys)
    slopes = np.diff(values) / steps
    tangents = np.zeros_like(values)
    tangents[0], tangents[-1] = slopes[0], slopes[-1]
    same_sign = slopes[:-1] * slopes[1:] > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        harmonic = 2 * slopes[:-1] * slopes[1:] / (slopes[:-1] + slopes[1:])
    tangents[1:-1] = np.where(same_sign, harmonic, 0)
    at = np.clip(at, keys[0], keys[-1])
    i = np.clip(np.searchsorted(keys, at, side="right") - 1, 0, len(steps) - 1)
    t = (at - keys[i]) / steps[i]
    return (
        (2 * t**3 - 3 * t**2 + 1) * values[i]
        + (t**3 - 2 * t**2 + t) * steps[i] * tangents[i]
        + (-2 * t**3 + 3 * t**2) * values[i + 1]
        + (t**3 - t**2) * steps[i] * tangents[i + 1]
    )


def value_noise(x, y, seed=0):
    def lattice(ix, iy):
        h = np.sin(ix * 127.1 + iy * 311.7 + seed * 74.7) * 43758.5453
        return h - np.floor(h)

    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    bottom = lattice(ix, iy) * (1 - fx) + lattice(ix + 1, iy) * fx
    top = lattice(ix, iy + 1) * (1 - fx) + lattice(ix + 1, iy + 1) * fx
    return (bottom * (1 - fy) + top * fy) * 2 - 1


def fractal_noise(x, y, octaves=4, seed=0):
    total, amplitude = np.zeros(np.broadcast(x, y).shape), 0.5
    for octave in range(octaves):
        total += amplitude * value_noise(x * 2**octave, y * 2**octave, seed + octave)
        amplitude *= 0.5
    return total


def superellipse(theta, width, front, back, power):
    sine, cosine = np.sin(theta), np.cos(theta)
    x = width * np.sign(sine) * np.abs(sine) ** (2 / power)
    reach = np.where(cosine > 0, front, back)
    forward = reach * np.sign(cosine) * np.abs(cosine) ** (2 / power)
    return x, forward


def tear_depth(angle, seed):
    broad = 0.5 + 0.5 * value_noise(np.cos(angle) * 2.5 + 9, np.sin(angle) * 2.5 + 9, seed)
    sharp = np.clip(value_noise(np.cos(angle) * 8 + 20, np.sin(angle) * 8 + 20, seed + 5), 0, 1)
    return np.clip(0.55 * broad + 0.75 * sharp, 0, 1)


def polyline_distance(x, y, strokes):
    nearest = np.full(np.broadcast(x, y).shape, 9.0)
    for stroke in strokes:
        for (ax, ay), (bx, by) in zip(stroke, stroke[1:]):
            length = (bx - ax) ** 2 + (by - ay) ** 2
            t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / length, 0, 1)
            nearest = np.minimum(nearest, np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)))
    return nearest


class MaterialLibrary:
    def __init__(self, texture_dir):
        self.texture_dir = Path(texture_dir)
        self.texture_dir.mkdir(parents=True, exist_ok=True)
        self.leather_normal = self.make_leather_normal()
        self.cloth_normal = self.make_cloth_normal()
        self.items = self.define()

    def define(self):
        return {
            "strap": self.make("StrapLeather", (0.026, 0.020, 0.017), 0.50, normal=self.leather_normal),
            "cloth": self.make("WoolCloth", (0.014, 0.015, 0.018), 0.92, normal=self.cloth_normal),
            "steel": self.make("WornSteel", (0.46, 0.47, 0.49), 0.34, metallic=1.0),
            "leyiron": self.make("LeyIron", (0.06, 0.22, 0.60), 0.25, metallic=0.6, emission=(0.04, 0.25, 1.0)),
        }

    def __getitem__(self, key):
        return self.items[key]

    def save_image(self, name, pixels, colour=True):
        height, width = pixels.shape[:2]
        rgba = np.ones((height, width, 4), np.float32)
        rgba[..., : pixels.shape[2]] = pixels
        image = bpy.data.images.new(name, width, height, alpha=pixels.shape[2] == 4)
        image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        image.pixels.foreach_set(np.clip(rgba, 0, 1).ravel())
        image.filepath_raw = str(self.texture_dir / f"{name}.png")
        image.file_format = "PNG"
        image.save()
        return image

    def normal_from_height(self, name, height, strength):
        dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
        dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
        length = np.sqrt(dx**2 + dy**2 + 1)
        normal = np.stack([-dx / length, -dy / length, 1 / length], -1) * 0.5 + 0.5
        return self.save_image(name, normal, colour=False)

    def make_leather_normal(self):
        size, cells = 512, 26
        rng = np.random.default_rng(7)
        points = rng.random((cells, cells, 2))
        ys, xs = np.mgrid[0:size, 0:size] / size * cells
        nearest = np.full((size, size), 9.0)
        second = np.full((size, size), 9.0)
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                cx, cy = np.floor(xs).astype(int) + ox, np.floor(ys).astype(int) + oy
                point = points[cy % cells, cx % cells]
                distance = np.hypot(cx + point[..., 0] - xs, cy + point[..., 1] - ys)
                second = np.where(distance < nearest, nearest, np.minimum(second, distance))
                nearest = np.minimum(nearest, distance)
        return self.normal_from_height("leather_normal", smoothstep(0.0, 0.28, second - nearest), 0.30)

    def make_cloth_normal(self):
        ys, xs = np.mgrid[0:256, 0:256] / 256 * 2 * np.pi * 32
        weave = np.sin(xs) * np.sin(ys) + 0.4 * np.sin(xs + ys)
        return self.normal_from_height("cloth_normal", weave, 0.35)

    def make_cloth(self, name, tone, seed):
        return self.make(name, (0.3, 0.3, 0.3), 0.95, normal=self.cloth_normal, colour_map=self.make_cloth_colour(f"{name.lower()}_colour", np.array(tone), 0.11, seed))

    def make_cloth_colour(self, name, tone, contrast, seed):
        size = 256
        ys, xs = np.mgrid[0:size, 0:size] / size

        def stain(x, y):
            return fractal_noise(x * 14, y * 14, 4, seed)

        blended = (stain(xs, ys) * (1 - xs) + stain(xs - 1, ys) * xs) * (1 - ys) + (stain(xs, ys - 1) * (1 - xs) + stain(xs - 1, ys - 1) * xs) * ys
        threads = np.random.default_rng(seed).random((2, size)) - 0.5
        weave = threads[0][:, None] + threads[1][None, :]
        return self.save_image(name, tone * (1 + contrast * (2.2 * blended + 0.5 * weave))[..., None])

    def make(self, name, colour, roughness, metallic=0.0, emission=None, normal=None, colour_map=None, emission_map=None, alpha=False):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        nodes, links = material.node_tree.nodes, material.node_tree.links
        shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value = (*colour, 1)
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Metallic"].default_value = metallic
        if emission:
            shader.inputs["Emission Color"].default_value = (*emission, 1)
            shader.inputs["Emission Strength"].default_value = 1.0
        if colour_map:
            node = nodes.new("ShaderNodeTexImage")
            node.image = colour_map
            links.new(node.outputs["Color"], shader.inputs["Base Color"])
            if alpha:
                links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
        if emission_map:
            node = nodes.new("ShaderNodeTexImage")
            node.image = emission_map
            links.new(node.outputs["Color"], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.0
        if normal:
            node = nodes.new("ShaderNodeTexImage")
            node.image = normal
            bend = nodes.new("ShaderNodeNormalMap")
            links.new(node.outputs["Color"], bend.inputs["Color"])
            links.new(bend.outputs["Normal"], shader.inputs["Normal"])
        return material


class MeshBuilder:
    def __init__(self, materials):
        self.materials = materials
        self.parts = []
        self.detail = 1.0

    def add_mesh(self, name, vertices, faces, material, bones, uvs=None, smooth=True):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(map(float, v)) for v in vertices], [], faces)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(material)
        layer = mesh.uv_layers.new(name="UVMap")
        for polygon in mesh.polygons:
            polygon.use_smooth = smooth
            for loop_index in polygon.loop_indices:
                vertex = mesh.loops[loop_index].vertex_index
                if uvs is not None:
                    layer.data[loop_index].uv = uvs[vertex]
                else:
                    co, normal = mesh.vertices[vertex].co, polygon.normal
                    axis = max(range(3), key=lambda i: abs(normal[i]))
                    layer.data[loop_index].uv = [co[i] * 6 for i in range(3) if i != axis]
        self.parts.append((obj, bones))
        return obj

    def add_grid(self, name, points, material, bones, uv=None, wrap=False, cap_start=False, cap_end=False, flip=False):
        rows, columns = points.shape[:2]
        vertices = points.reshape(-1, 3)
        faces = []
        for r in range(rows - 1):
            for c in range(columns if wrap else columns - 1):
                d = (c + 1) % columns
                quad = (r * columns + c, r * columns + d, (r + 1) * columns + d, (r + 1) * columns + c)
                faces.append(quad[::-1] if flip else quad)
        if cap_start:
            faces.append(tuple(range(columns)) if flip else tuple(range(columns))[::-1])
        if cap_end:
            ring = tuple((rows - 1) * columns + c for c in range(columns))
            faces.append(ring[::-1] if flip else ring)
        if uv is None:
            along = np.cumsum(np.r_[0, np.linalg.norm(np.diff(points, axis=0), axis=2).mean(1)])
            closed = np.concatenate([points, points[:, :1]], 1) if wrap else points
            around = np.cumsum(np.r_[0, np.linalg.norm(np.diff(closed, axis=1), axis=2).mean(0)])[:columns]
            uv = np.stack(np.meshgrid(around * 13, along * 13), -1)
        return self.add_mesh(name, vertices, faces, material, bones, uv.reshape(-1, 2))

    def recalculate(self, obj):
        edit = bmesh.new()
        edit.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(edit, faces=edit.faces)
        edit.to_mesh(obj.data)
        edit.free()

    def apply_modifier(self, obj, kind, **settings):
        modifier = obj.modifiers.new(kind, kind)
        for key, value in settings.items():
            setattr(modifier, key, value)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)

    def simplify(self, obj, triangles):
        present = sum(len(polygon.vertices) - 2 for polygon in obj.data.polygons)
        if present > triangles:
            self.apply_modifier(obj, "DECIMATE", ratio=triangles / present)

    def weld(self, obj):
        edit = bmesh.new()
        edit.from_mesh(obj.data)
        bmesh.ops.remove_doubles(edit, verts=edit.verts, dist=0.00005)
        edit.to_mesh(obj.data)
        edit.free()

    def keep_vertices(self, obj, keep):
        edit = bmesh.new()
        edit.from_mesh(obj.data)
        bmesh.ops.delete(edit, geom=[vertex for vertex, kept in zip(list(edit.verts), keep) if not kept], context="VERTS")
        edit.to_mesh(obj.data)
        edit.free()

    def tube_points(self, path, radii, segments, displace=None, rows=None, reference=(0, 1, 0)):
        path, radii = np.asarray(path, float), np.asarray(radii, float)
        if radii.ndim == 1:
            radii = np.stack([radii, radii], 1)
        keys = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        at = np.linspace(0, keys[-1], rows or len(path) * 6)
        centre = np.stack([monotone_curve(keys, path[:, i], at) for i in range(3)], 1)
        size = np.stack([monotone_curve(keys, radii[:, i], at) for i in range(2)], 1)
        tangent = np.gradient(centre, at, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1)[:, None]
        side = np.cross(np.broadcast_to(reference, tangent.shape), tangent)
        side /= np.linalg.norm(side, axis=1)[:, None]
        front = np.cross(tangent, side)
        angle = np.linspace(0, 2 * np.pi, segments, endpoint=False)
        grow = np.zeros((len(at), segments))
        if displace:
            grow = displace(at[:, None] / keys[-1], angle[None, :])
        wide, deep = size[:, :1] + grow, size[:, 1:] + grow
        return centre[:, None] + side[:, None] * (np.cos(angle) * wide)[..., None] + front[:, None] * (np.sin(angle) * deep)[..., None]

    def add_tube(self, name, path, radii, material, bones, segments=24, displace=None, rows=None, caps=True, reference=(0, 1, 0)):
        segments = max(6, round(segments * self.detail))
        rows = max(2, round((rows or len(path) * 6) * self.detail))
        points = self.tube_points(path, radii, segments, displace, rows, reference)
        obj = self.add_grid(name, points, material, bones, wrap=True, cap_start=caps, cap_end=caps)
        self.recalculate(obj)
        return obj

    def add_plate(self, name, outline, depth, position, normal, up, material, bones, hole=None, bevel=0.0015):
        normal, up = Vector(normal).normalized(), Vector(up)
        right = up.cross(normal).normalized()
        up = normal.cross(right)
        frame = Matrix((right, up, normal)).transposed()
        outline = np.asarray(outline, float)
        loops = [(outline, -depth / 2), (outline, depth / 2 - bevel), (outline * (1 - bevel / np.abs(outline).max()), depth / 2)]
        if hole is not None:
            hole = np.asarray(hole, float)
            loops += [(hole * (1 + bevel / np.abs(hole).max()), depth / 2), (hole, depth / 2 - bevel), (hole, -depth / 2)]
        count = len(outline)
        vertices = [Vector(position) + frame @ Vector((x, y, z)) for loop, z in loops for x, y in loop]
        faces = []
        for r in range(len(loops) - 1):
            for c in range(count):
                d = (c + 1) % count
                faces.append((r * count + c, r * count + d, (r + 1) * count + d, (r + 1) * count + c))
        if hole is None:
            faces += [tuple(range(count))[::-1], tuple((len(loops) - 1) * count + c for c in range(count))]
        else:
            last = (len(loops) - 1) * count
            faces += [(c, last + c, last + (c + 1) % count, (c + 1) % count) for c in range(count)]
        obj = self.add_mesh(name, vertices, faces, material, bones, smooth=False)
        self.recalculate(obj)
        return obj

    def add_stud(self, name, position, normal, radius, material, bones):
        normal = Vector(normal).normalized()
        turn = normal.to_track_quat("Z", "Y").to_matrix()
        angles = np.linspace(0, 2 * np.pi, 8, endpoint=False)
        rings = [(1.0, -0.2), (0.95, 0.2), (0.5, 0.62)]
        points = np.array([[Vector(position) + turn @ Vector((math.cos(a) * r * radius, math.sin(a) * r * radius, h * radius)) for a in angles] for r, h in rings])
        obj = self.add_grid(name, points, material, bones, wrap=True, cap_end=True)
        self.recalculate(obj)
