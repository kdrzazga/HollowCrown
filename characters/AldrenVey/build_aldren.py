import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

OUTPUT_DIR = Path(__file__).resolve().parent
TEXTURE_DIR = OUTPUT_DIR / "textures"
CHIN_HEIGHT = 1.625
EYE_X, EYE_Z, EYE_RADIUS = 0.0320, 0.1175, 0.0122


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


class MaterialLibrary:
    def __init__(self):
        self.leather_normal = self.make_leather_normal()
        self.cloth_normal = self.make_cloth_normal()
        self.items = {
            "jacket": self.make("JacketLeather", (0.011, 0.017, 0.028), 0.42, normal=self.leather_normal),
            "cape": self.make("CapeWool", (0.010, 0.017, 0.032), 0.78, normal=self.cloth_normal),
            "lining": self.make("CapeLining", (0.035, 0.014, 0.018), 0.85, normal=self.cloth_normal),
            "cuirass": self.make("CuirassLeather", (0.026, 0.052, 0.086), 0.40, normal=self.leather_normal),
            "strap": self.make("StrapLeather", (0.026, 0.020, 0.017), 0.50, normal=self.leather_normal),
            "cloth": self.make("WoolCloth", (0.014, 0.015, 0.018), 0.92, normal=self.cloth_normal),
            "trousers": self.make("TrouserWool", (0.024, 0.026, 0.032), 0.88, normal=self.cloth_normal),
            "boots": self.make("BootLeather", (0.018, 0.016, 0.015), 0.42, normal=self.leather_normal),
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
        image.filepath_raw = str(TEXTURE_DIR / f"{name}.png")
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


class Skeleton:
    def __init__(self):
        self.bones = {
            "hips": ((0, 0, 0.98), (0, 0, 1.10), None),
            "spine": ((0, 0, 1.10), (0, 0, 1.28), "hips"),
            "chest": ((0, 0, 1.28), (0, 0.01, 1.52), "spine"),
            "neck": ((0, 0.01, 1.52), (0, 0, 1.64), "chest"),
            "head": ((0, 0, 1.64), (0, 0, 1.86), "neck"),
        }
        for side, sign in (("L", 1), ("R", -1)):
            self.bones |= {
                f"clavicle.{side}": ((sign * 0.03, 0.01, 1.50), (sign * 0.19, 0.01, 1.485), "chest"),
                f"upper_arm.{side}": ((sign * 0.19, 0.01, 1.485), (sign * 0.272, 0.022, 1.215), f"clavicle.{side}"),
                f"forearm.{side}": ((sign * 0.272, 0.022, 1.215), (sign * 0.335, -0.030, 0.965), f"upper_arm.{side}"),
                f"hand.{side}": ((sign * 0.335, -0.030, 0.965), (sign * 0.352, -0.055, 0.80), f"forearm.{side}"),
                f"thigh.{side}": ((sign * 0.095, 0, 0.94), (sign * 0.115, -0.005, 0.52), "hips"),
                f"shin.{side}": ((sign * 0.115, -0.005, 0.52), (sign * 0.130, 0.025, 0.09), f"thigh.{side}"),
                f"foot.{side}": ((sign * 0.130, 0.025, 0.09), (sign * 0.145, -0.15, 0.03), f"shin.{side}"),
            }
        self.armature = self.create()

    def create(self):
        data = bpy.data.armatures.new("AldrenRig")
        rig = bpy.data.objects.new("AldrenVey", data)
        bpy.context.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for name, (head, tail, parent) in self.bones.items():
            bone = data.edit_bones.new(name)
            bone.head, bone.tail = head, tail
            if parent:
                bone.parent = data.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        return rig

    def segment_distance(self, points, name):
        head, tail = (np.array(p, float) for p in self.bones[name][:2])
        axis = tail - head
        t = np.clip((points - head) @ axis / (axis @ axis), 0, 1)
        return np.linalg.norm(points - head - t[:, None] * axis, axis=1)

    def bind(self, obj, bone_names):
        points = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
        influence = np.stack([1 / (self.segment_distance(points, n) + 0.004) ** 5 for n in bone_names])
        influence /= influence.sum(0)
        influence[influence < 0.02] = 0
        influence /= influence.sum(0)
        for name, weights in zip(bone_names, influence):
            group = obj.vertex_groups.new(name=name)
            for index in np.nonzero(weights)[0]:
                group.add([int(index)], float(weights[index]), "REPLACE")
        obj.parent = self.armature
        obj.modifiers.new("Rig", "ARMATURE").object = self.armature


class CharacterBuilder:
    def __init__(self):
        TEXTURE_DIR.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.materials = MaterialLibrary()
        self.skeleton = Skeleton()
        self.parts = []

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


class HeadSculpt:
    def __init__(self, builder):
        self.builder = builder
        self.columns = 180
        raw = np.linspace(-1, 1, self.columns + 1)
        self.theta = np.pi * (0.42 * raw + 0.58 * raw**3)
        self.levels = self.make_levels()
        self.skull_param = np.linspace(0, 1, 13)
        self.skull_z = [0, 0.015, 0.030, 0.050, 0.080, 0.110, 0.140, 0.165, 0.190, 0.210, 0.2235, 0.2320, 0.235]
        self.skull_width = [0.0510, 0.0575, 0.0625, 0.0665, 0.0700, 0.0725, 0.0755, 0.0755, 0.0690, 0.0560, 0.0405, 0.0210, 0]
        self.skull_front = [0.083, 0.0895, 0.0865, 0.0875, 0.0880, 0.0860, 0.0915, 0.0910, 0.0800, 0.0630, 0.0440, 0.0220, 0]
        self.skull_back = [0.060, 0.066, 0.072, 0.0800, 0.0920, 0.1000, 0.1030, 0.1000, 0.0890, 0.0700, 0.0500, 0.0260, 0]
        self.eye_forward = None

    def make_levels(self):
        bands = [(-0.105, -0.012, 12), (-0.012, 0.030, 24), (0.030, 0.064, 34), (0.064, 0.104, 30), (0.104, 0.132, 40), (0.132, 0.190, 24)]
        lower = np.concatenate([np.linspace(a, b, n, endpoint=False) for a, b, n in bands])
        arc = np.linspace(0, np.pi / 2, 22)
        return np.r_[lower, 0.190 + 0.045 * np.sin(arc)]

    def skull_outline(self, z):
        clamped = np.clip(z, 0, 0.235)
        low = np.clip(clamped, 0, 0.190)
        width = monotone_curve(self.skull_z, self.skull_width, low)
        front = monotone_curve(self.skull_z, self.skull_front, low)
        back = monotone_curve(self.skull_z, self.skull_back, low)
        dome = np.sqrt(np.clip(1 - (np.clip(z - 0.190, 0, 0.045) / 0.045) ** 2, 0, 1))
        return width * dome, front * dome, back * dome

    def surface(self, theta, z):
        width, front, back = self.skull_outline(z)
        x, forward = superellipse(theta, width, front, back, 2.25)
        turn = np.abs(theta) / np.pi
        neck_x, neck_forward = superellipse(theta, 0.0545 + 0.10 * np.clip(-z - 0.05, 0, 1) ** 1.2, 0.045, 0.072, 2.0)
        neck_forward = neck_forward - 0.10 * np.clip(-z, 0, 1) + 0.004 * bump(x, z + 0.035, 0.009, 0.011) * (np.cos(theta) > 0)
        jaw_line = 0.050 * smoothstep(0.12, 0.55, turn) + 0.012 * smoothstep(0.55, 1.0, turn)
        blend = smoothstep(-0.013, 0.013, z - jaw_line)
        x = neck_x + (x - neck_x) * blend
        forward = neck_forward + (forward - neck_forward) * blend
        facing = smoothstep(0.05, 0.45, np.cos(theta)) * blend
        forward = forward + self.relief(x, z) * facing
        return x, forward

    def relief(self, x, z):
        ax = np.abs(x)
        nose_keys = [0.066, 0.0715, 0.0755, 0.082, 0.090, 0.104, 0.118, 0.130, 0.140]
        nose_height = monotone_curve(nose_keys, [0, 0.006, 0.0195, 0.0245, 0.0215, 0.0150, 0.0085, 0.003, 0], z)
        nose_height = np.where((z < 0.066) | (z > 0.140), 0, nose_height)
        nose_width = monotone_curve(nose_keys, [0.009, 0.0090, 0.0088, 0.0084, 0.0072, 0.0068, 0.0064, 0.0085, 0.012], z)
        out = nose_height * np.exp(-((ax / nose_width) ** 2.4) * 0.55)
        out += 0.0095 * bump(ax - 0.0135, z - 0.0775, 0.0042, 0.0048)
        out -= 0.0060 * bump(ax - 0.0068, z - 0.0712, 0.0030, 0.0020)
        out -= 0.0120 * bump(ax - 0.0310, z - 0.1185, 0.0150, 0.0095)
        out += 0.0055 * bump(ax - 0.0270, z - 0.1365, 0.0200, 0.0058) + 0.0015 * bump(ax, z - 0.138, 0.010, 0.006)
        out += 0.0068 * bump(ax - 0.0500, z - 0.0970, 0.0130, 0.0090)
        out -= 0.0070 * bump(ax - 0.0440, z - 0.0650, 0.0120, 0.0150)
        lip_span = np.clip(1 - (ax / 0.0250) ** 2, 0, 1)
        out += 0.0048 * lip_span * np.exp(-0.5 * ((z - 0.0530 + 0.0012 * np.exp(-((ax / 0.004) ** 2))) / 0.0032) ** 2)
        out += 0.0062 * np.clip(1 - (ax / 0.0215) ** 2, 0, 1) * np.exp(-0.5 * ((z - 0.0420) / 0.0040) ** 2)
        mouth_z = 0.0480 - 0.0012 * (ax / 0.026) ** 2
        out -= 0.0050 * smoothstep(0.0270, 0.0215, ax) * np.exp(-0.5 * ((z - mouth_z) / 0.0011) ** 2)
        out -= 0.0025 * bump(ax - 0.0265, z - 0.0465, 0.0040, 0.0045)
        out -= 0.0014 * bump(ax, z - 0.0620, 0.0028, 0.0050)
        out -= 0.0042 * bump(ax, z - 0.0310, 0.0150, 0.0042)
        out += 0.0040 * bump(ax, z - 0.0150, 0.0150, 0.0090) - 0.0012 * bump(ax, z - 0.013, 0.0022, 0.007)
        fold_x = 0.0175 + (0.078 - z) * 0.48
        out -= 0.0020 * np.exp(-0.5 * ((ax - fold_x) / 0.0030) ** 2) * smoothstep(0.044, 0.054, z) * smoothstep(0.082, 0.074, z)
        out -= 0.0008 * np.exp(-0.5 * ((ax - 0.005) / 0.0012) ** 2) * smoothstep(0.130, 0.135, z) * smoothstep(0.150, 0.144, z)
        return out

    def eyelid_edges(self, x):
        along = (np.abs(x) - EYE_X) / 0.0150
        arch = np.clip(1 - along**2, 0, 1)
        tilt = 0.0012 * along
        return tilt + 0.0041 * arch**0.75, tilt - 0.0040 * arch**0.85, np.abs(along) < 1

    def add_eyelids(self, x, forward, z, theta):
        dx, dz = np.abs(x) - EYE_X, z - EYE_Z
        shell = (EYE_RADIUS + 0.0014) ** 2 - dx**2 - dz**2
        in_front = np.cos(theta) > 0.3
        lid = self.eye_forward + np.sqrt(np.clip(shell, 0, None))
        sharp = 900.0
        bulge = np.logaddexp(forward * sharp, lid * sharp) / sharp
        forward = np.where(in_front & (shell > 0), bulge, forward)
        upper, lower, inside = self.eyelid_edges(x)
        depth = np.minimum(upper - dz, dz - lower)
        opening = smoothstep(-0.0001, 0.0009, depth) * inside * in_front
        crease = np.exp(-0.5 * ((dz - upper - 0.0036) / 0.0008) ** 2) * smoothstep(1.15, 0.8, np.abs(dx) / 0.015)
        return forward - 0.0065 * opening - 0.0012 * crease * in_front

    def locate_eye(self):
        theta = np.linspace(0, 1.2, 400)
        x, forward = self.surface(theta, np.full(400, EYE_Z))
        self.eye_forward = float(np.interp(EYE_X, x, forward)) - EYE_RADIUS + 0.0035

    def hairline(self, azimuth):
        angles = [0, 7, 16, 28, 40, 51, 60, 69, 77, 86, 93, 99, 112, 125, 150, 180]
        heights = [0.1760, 0.1790, 0.1860, 0.1900, 0.1830, 0.1640, 0.1430, 0.1180, 0.0960, 0.0930, 0.1080, 0.1230, 0.1130, 0.0780, 0.0420, 0.0360]
        return monotone_curve(angles, heights, np.degrees(np.abs(azimuth)))

    def to_world(self, x, forward, z):
        return np.stack([x, -forward, np.broadcast_to(z, x.shape) + CHIN_HEIGHT], -1)

    def build(self):
        self.locate_eye()
        theta, z = np.meshgrid(self.theta, self.levels)
        x, forward = self.surface(theta, z)
        skin_forward = self.add_eyelids(x, forward, z, theta)
        rows, columns = theta.shape
        uv = np.stack(np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows)), -1)
        self.paint_skin(x, skin_forward, z)
        self.builder.add_grid("Head", self.to_world(x, skin_forward, z), self.skin, ["head", "neck"], uv)
        self.build_hair(x, forward, z, uv)
        self.build_eyes()
        for side in (1, -1):
            self.build_ear(side)

    def build_hair(self, x, forward, z, uv):
        azimuth = np.arctan2(x, forward)
        inside = z - self.hairline(azimuth)
        top = smoothstep(0.13, 0.20, z)
        sweep = np.arctan2(x, np.maximum(z - 0.10, 0.004))
        strands = value_noise(sweep * 26, forward * 14, 3) + 0.6 * value_noise(sweep * 60, forward * 20, 9)
        cover = smoothstep(-0.004, 0.013, inside)
        thickness = 0.0035 + 0.0085 * top + 0.0012 * strands * (0.35 + top)
        offset = -0.004 + (thickness + 0.004) * cover
        radial = np.stack([x, forward, np.maximum(z - 0.11, 0) * 1.0], -1)
        radial /= np.linalg.norm(radial, axis=-1, keepdims=True) + 1e-9
        points = self.to_world(x + radial[..., 0] * offset, forward + radial[..., 1] * offset, z + radial[..., 2] * offset)
        first = int(np.searchsorted(self.levels, 0.025))
        size_x, size_y = 1024, 1024
        sample = self.sampler(size_y, size_x, x.shape)
        tx, tf, tz = sample(x), sample(forward), sample(np.broadcast_to(z, x.shape))
        tone_sweep = np.arctan2(tx, np.maximum(tz - 0.10, 0.004))
        tone = 0.5 + 0.35 * value_noise(tone_sweep * 130, tf * 22, 5) + 0.25 * value_noise(tone_sweep * 60, tf * 14, 2)
        colour = np.array([0.050, 0.045, 0.048]) + tone[..., None] * np.array([0.070, 0.066, 0.072])
        image = self.builder.materials.save_image("hair_colour", colour)
        material = self.builder.materials.make("Hair", (0.02, 0.02, 0.02), 0.56, colour_map=image)
        self.builder.add_grid("Hair", points[first:, ::2], material, ["head"], uv[first:, ::2])

    def sampler(self, height, width, shape):
        rows = np.linspace(0, shape[0] - 1, height)
        columns = np.linspace(0, shape[1] - 1, width)
        r0 = np.minimum(rows.astype(int), shape[0] - 2)
        c0 = np.minimum(columns.astype(int), shape[1] - 2)
        fr, fc = (rows - r0)[:, None], (columns - c0)[None, :]

        def sample(field):
            a, b = field[np.ix_(r0, c0)], field[np.ix_(r0, c0 + 1)]
            c, d = field[np.ix_(r0 + 1, c0)], field[np.ix_(r0 + 1, c0 + 1)]
            return (a * (1 - fc) + b * fc) * (1 - fr) + (c * (1 - fc) + d * fc) * fr

        return sample

    def paint_skin(self, vx, vf, vz):
        size = 2048
        sample = self.sampler(size, size, vx.shape)
        x, forward, z = sample(vx), sample(vf), sample(np.broadcast_to(vz, vx.shape))
        ax, front = np.abs(x), smoothstep(0.0, 0.03, forward)
        azimuth = np.arctan2(x, forward)
        rng = np.random.default_rng(3)
        grain = rng.random((size, size)) - 0.5
        colour = np.broadcast_to(np.array([0.735, 0.555, 0.455]), (size, size, 3)).copy()

        def tint(mask, target):
            colour[:] += (np.asarray(target) - colour) * np.clip(mask, 0, 1)[..., None]

        colour *= (1 + 0.07 * fractal_noise(azimuth * 25, z * 320, 4, 1) + 0.035 * grain)[..., None]
        tint(front * 0.32 * bump(ax - 0.044, z - 0.088, 0.016, 0.014), (0.70, 0.40, 0.33))
        tint(front * 0.35 * bump(ax, z - 0.081, 0.014, 0.009), (0.70, 0.41, 0.34))
        tint(front * 0.50 * bump(ax - 0.031, z - 0.1120, 0.015, 0.0060), (0.47, 0.31, 0.29))
        tint(front * 0.35 * bump(ax - 0.030, z - 0.1250, 0.014, 0.0050), (0.48, 0.31, 0.27))
        tint(front * 0.75 * bump(ax - 0.0068, z - 0.0712, 0.0032, 0.0018), (0.22, 0.11, 0.09))

        beard = smoothstep(0.066, 0.050, z - 0.36 * np.clip(ax - 0.030, 0, 1)) * smoothstep(-0.032, -0.008, z)
        moustache = bump(ax, z - 0.0620, 0.022, 0.0050)
        beard = np.maximum(beard, moustache) * smoothstep(94, 80, np.degrees(np.abs(azimuth)))
        follicles = smoothstep(0.10, 0.34, value_noise(azimuth * 250, z * 2600, 12))
        tint(beard * (0.26 + 0.34 * follicles), (0.17, 0.14, 0.14))

        lip_top = 0.0590 - 0.0070 * (ax / 0.0242) ** 1.6 - 0.0014 * np.exp(-((ax / 0.0035) ** 2))
        lip_low = 0.0362 + 0.0100 * (ax / 0.0242) ** 2.2
        lips = smoothstep(0, 0.0016, np.minimum(lip_top - z, z - lip_low)) * (ax < 0.0250) * front
        tint(lips * 0.62, (0.560, 0.365, 0.325))
        mouth_z = 0.0480 - 0.0012 * (ax / 0.026) ** 2
        tint(front * 0.85 * smoothstep(0.0265, 0.0220, ax) * np.exp(-0.5 * ((z - mouth_z) / 0.0008) ** 2), (0.20, 0.09, 0.085))

        dz = z - EYE_Z
        upper, lower, inside = self.eyelid_edges(x)
        edge = np.minimum(upper - dz, dz - lower)
        tint(front * inside * smoothstep(-0.0003, 0.0006, edge), (0.16, 0.07, 0.06))
        tint(front * inside * 0.85 * np.exp(-0.5 * ((dz - upper - 0.0002) / 0.0006) ** 2), (0.07, 0.05, 0.05))
        tint(front * inside * 0.40 * np.exp(-0.5 * ((dz - lower) / 0.0007) ** 2), (0.25, 0.14, 0.13))

        along = np.clip((ax - 0.0125) / 0.0410, 0, 1)
        brow_z = 0.1295 + 0.0078 * np.sin(along * 2.0) + 0.0010 * along
        brow_height = 0.0046 * (1 - 0.72 * along**1.6)
        hairs = 0.72 + 0.55 * value_noise((ax * 1.0 + z * 1.4) * 1500, (z - ax * 0.5) * 260, 21)
        brow = smoothstep(1.25, 0.55, np.abs(z - brow_z) / brow_height) * smoothstep(0.0105, 0.0150, ax) * smoothstep(0.0550, 0.0480, ax)
        tint(front * brow * np.clip(hairs, 0.25, 1), (0.075, 0.060, 0.058))

        scalp = smoothstep(-0.0050, 0.0060, z - self.hairline(azimuth) + 0.0022 * value_noise(azimuth * 160, z * 60, 33))
        tint(scalp * 0.92, (0.095, 0.085, 0.085))
        scar = np.exp(-0.5 * ((x + 0.047 + (z - 0.085) * 0.45) / 0.0007) ** 2) * smoothstep(0.070, 0.076, z) * smoothstep(0.104, 0.097, z)
        tint(front * scar * 0.65, (0.84, 0.66, 0.60))

        lines = self.rune_lines(azimuth, z)
        tint(lines[0] * 0.85, (0.10, 0.22, 0.42))
        glow = lines[1][..., None] * np.array([0.10, 0.48, 1.0]) * (1 - scalp)[..., None]
        library = self.builder.materials
        self.skin = library.make("Skin", (0.5, 0.3, 0.25), 0.52, colour_map=library.save_image("skin_colour", colour), emission_map=library.save_image("skin_glow", glow))

    def rune_lines(self, azimuth, z):
        wide, core = np.zeros(z.shape), np.zeros(z.shape)
        px, pz = np.degrees(azimuth) * 0.00125, z
        strokes = [
            [(56, 0.142), (62, 0.128), (62, 0.104), (70, 0.088), (70, 0.060), (78, 0.040), (78, -0.095)],
            [(62, 0.116), (70, 0.108)], [(70, 0.074), (60, 0.064)], [(78, 0.018), (94, 0.004), (94, -0.095)],
            [(78, -0.010), (62, -0.026), (62, -0.095)],
        ]
        for stroke in strokes:
            for (a0, z0), (a1, z1) in zip(stroke, stroke[1:]):
                ax, bx = a0 * 0.00125, a1 * 0.00125
                length = (bx - ax) ** 2 + (z1 - z0) ** 2
                t = np.clip(((px - ax) * (bx - ax) + (pz - z0) * (z1 - z0)) / length, 0, 1)
                distance = np.hypot(px - ax - t * (bx - ax), pz - z0 - t * (z1 - z0))
                wide = np.maximum(wide, smoothstep(0.0018, 0.0008, distance))
                core = np.maximum(core, smoothstep(0.0009, 0.0003, distance))
        return wide, core

    def build_eyes(self):
        size = 512
        ys, xs = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
        radius, angle = np.hypot(xs, ys), np.arctan2(ys, xs)
        fibres = 0.5 + 0.5 * value_noise(angle * 22, radius * 8, 4)
        white = np.array([0.74, 0.71, 0.68]) * (1 - 0.35 * smoothstep(0.55, 1.0, radius))[..., None]
        iris = np.array([0.07, 0.20, 0.42]) * (0.45 + 0.9 * fibres)[..., None]
        ring = smoothstep(0.470, 0.440, radius)[..., None]
        colour = white * (1 - ring) + iris * ring
        colour *= (1 - 0.75 * np.exp(-0.5 * ((radius - 0.450) / 0.028) ** 2))[..., None]
        pupil = smoothstep(0.175, 0.150, radius)[..., None]
        colour = colour * (1 - pupil) + 0.01 * pupil
        glow_mask = smoothstep(0.150, 0.200, radius) * smoothstep(0.460, 0.330, radius) * (0.35 + 0.65 * fibres)
        glow = glow_mask[..., None] * np.array([0.08, 0.36, 0.90]) * 0.60
        library = self.builder.materials
        material = library.make("Eyes", (1, 1, 1), 0.08, colour_map=library.save_image("eye_colour", colour), emission_map=library.save_image("eye_glow", glow))
        polar = np.linspace(0.001, np.pi / 2, 20)
        around = np.linspace(0, 2 * np.pi, 33)
        p, a = np.meshgrid(polar, around, indexing="ij")
        flat = p / (np.pi / 2)
        uv = np.stack([0.5 + 0.5 * flat * np.cos(a), 0.5 + 0.5 * flat * np.sin(a)], -1)
        for side, label in ((1, "L"), (-1, "R")):
            x = side * EYE_X + EYE_RADIUS * np.sin(p) * np.cos(a)
            z = EYE_Z + EYE_RADIUS * np.sin(p) * np.sin(a)
            obj = self.builder.add_grid(f"Eye.{label}", self.to_world(x, self.eye_forward + EYE_RADIUS * np.cos(p), z), material, ["head"], uv)
            self.orient(obj, (0, -1, 0))

    def orient(self, obj, direction):
        if sum((p.normal * p.area for p in obj.data.polygons), Vector()).dot(Vector(direction)) < 0:
            obj.data.flip_normals()

    def build_ear(self, side):
        radial = np.linspace(0, 1, 18)
        around = np.linspace(0, 2 * np.pi, 41)
        r, a = np.meshgrid(radial, around, indexing="ij")
        top_heavy = 1 + 0.20 * np.sin(a)
        along = r * np.cos(a) * 0.0160 * top_heavy
        up = r * np.sin(a) * 0.0295
        rim = np.exp(-0.5 * ((r - 0.86) / 0.085) ** 2) * smoothstep(-0.95, -0.35, np.sin(a) + 0.35 * np.cos(a))
        inner_fold = np.exp(-0.5 * ((r - 0.52) / 0.10) ** 2) * smoothstep(-0.3, 0.5, np.cos(a) + 0.3)
        bowl = np.exp(-0.5 * (np.hypot(along + 0.003, up + 0.002) / 0.0070) ** 2)
        lobe = bump(along, up + 0.026, 0.007, 0.006)
        lift = 0.0060 + 0.0045 * rim + 0.0028 * inner_fold - 0.0030 * bowl + 0.002 * lobe
        lift *= 1 - smoothstep(0.93, 1.0, r) * 1.3
        flare = 0.20 * (along + 0.0175)
        x = side * (0.0705 + lift + flare)
        forward = -0.010 - along - 0.16 * up
        z = 0.1060 + up
        colour = np.broadcast_to(np.array([0.66, 0.44, 0.36]), (32, 32, 3))
        if "EarSkin" not in bpy.data.materials:
            library = self.builder.materials
            library.make("EarSkin", (0.5, 0.3, 0.25), 0.55, colour_map=library.save_image("ear_colour", colour))
        uv = np.stack([0.5 + 0.4 * r * np.cos(a), 0.5 + 0.4 * r * np.sin(a)], -1)
        obj = self.builder.add_grid(f"Ear.{'L' if side > 0 else 'R'}", self.to_world(x, forward, z), bpy.data.materials["EarSkin"], ["head"], uv)
        self.orient(obj, (side, 0, 0))


class OutfitBuilder:
    def __init__(self, builder):
        self.builder = builder
        self.m = builder.materials
        self.torso_bones = ["hips", "spine", "chest"]
        self.sheath_mouth = np.array([0.228, -0.100, 1.050])
        self.sheath_tip = self.sheath_mouth + 0.90 * np.array([0.080, 0.600, -0.796])
        self.sheath_clearance = 0.034
        self.drape_width = 0.46
        self.arm_sets = {s: [f"clavicle.{s}", f"upper_arm.{s}", f"forearm.{s}"] for s in "LR"}

    def torso_shape(self, theta, z, inflate=0.0):
        keys = [0.90, 0.98, 1.06, 1.14, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.560]
        width = monotone_curve(keys, [0.160, 0.168, 0.156, 0.147, 0.155, 0.176, 0.186, 0.182, 0.150, 0.095, 0.066], z) + inflate
        front = monotone_curve(keys, [0.100, 0.106, 0.102, 0.100, 0.108, 0.124, 0.130, 0.118, 0.090, 0.062, 0.050], z) + inflate
        back = monotone_curve(keys, [0.112, 0.118, 0.102, 0.094, 0.100, 0.116, 0.122, 0.118, 0.104, 0.088, 0.074], z) + inflate
        x, forward = superellipse(theta, width, front, back, 2.5)
        return x, forward

    def cuirass_point(self, theta, z, lift=0.0):
        x, forward = self.torso_shape(theta, z, 0.004 + lift)
        ax, facing = np.abs(x), smoothstep(0.1, 0.5, np.cos(theta))
        relief = 0.013 * bump(ax - 0.068, z - 1.385, 0.042, 0.036)
        relief -= 0.006 * np.exp(-0.5 * ((z - 1.335 + 0.10 * ax) / 0.008) ** 2) * smoothstep(0.15, 0.10, ax)
        relief -= 0.005 * np.exp(-0.5 * (ax / 0.010) ** 2) * smoothstep(1.10, 1.16, z) * smoothstep(1.45, 1.41, z)
        for row in (1.295, 1.245, 1.195):
            relief += 0.006 * bump(ax - 0.034, z - row, 0.020, 0.017)
        relief -= 0.004 * np.exp(-0.5 * ((ax - 0.072 - (z - 1.2) * 0.12) / 0.007) ** 2) * smoothstep(1.10, 1.15, z) * smoothstep(1.34, 1.30, z)
        return np.stack([x, -(forward + relief * facing), np.broadcast_to(z, x.shape)], -1)

    def normal_at(self, function, theta, z):
        step = 0.004
        around = function(theta + step, z) - function(theta - step, z)
        upward = function(theta, z + step) - function(theta, z - step)
        normal = np.cross(around, upward)
        normal /= np.linalg.norm(normal)
        outward = np.array([math.sin(theta), -math.cos(theta), 0])
        return normal if normal @ outward > 0 else -normal

    def build(self):
        self.build_torso()
        self.build_belts()
        self.build_skirt()
        self.build_cape()
        self.build_collar()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            self.build_hand(side, label)
            self.build_leg(side, label)
        self.build_sword()

    def build_torso(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 112, endpoint=False), np.linspace(0.985, 1.56, 80))
        obj = self.builder.add_grid("Cuirass", self.cuirass_point(theta, z), self.m["cuirass"], self.torso_bones, wrap=True)
        self.builder.recalculate(obj)
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 64, endpoint=False), np.linspace(0, 1, 26))
        fold = 0.0022 * np.sin(rise * np.pi * 7 + 0.7 * np.sin(theta * 2))
        x, forward = superellipse(theta, 0.0685 + fold - 0.002 * rise, 0.0600 + fold, 0.0860 + fold, 2.0)
        points = np.stack([x, -(forward - 0.012 * (1 - rise)), 1.525 + rise * (0.066 + 0.012 * (1 - np.cos(theta)) / 2)], -1)
        obj = self.builder.add_grid("NeckCloth", points, self.m["cloth"], ["chest", "neck"], wrap=True)
        self.builder.recalculate(obj)
        for index, height in enumerate(np.linspace(1.215, 1.425, 8)):
            self.add_clasp(index, float(height))

    def add_clasp(self, index, height):
        point = self.cuirass_point(np.array(0.0), np.array(height), 0.006)
        normal = self.normal_at(self.cuirass_point, 0.0, height)
        outline = [(-0.019, -0.003), (-0.015, -0.006), (0.015, -0.006), (0.019, -0.003), (0.019, 0.003), (0.015, 0.006), (-0.015, 0.006), (-0.019, 0.003)]
        self.builder.add_plate(f"Clasp.{index}", outline, 0.006, point, normal, (0, 0, 1), self.m["steel"], self.torso_bones)
        for side in (-1, 1):
            self.builder.add_stud(f"ClaspStud.{index}.{side}", point + np.array([side * 0.0125, 0, 0]) + normal * 0.003, normal, 0.0035, self.m["steel"], self.torso_bones)

    def build_belts(self):
        for index, (height, half, lift) in enumerate(((1.165, 0.019, 0.005), (1.095, 0.019, 0.005), (1.010, 0.025, 0.010))):
            profile = [(-half, -0.010), (-half, 0.0), (-half + 0.003, 0.003), (half - 0.003, 0.003), (half, 0.0), (half, -0.010)]
            theta = np.linspace(-np.pi, np.pi, 96, endpoint=False)
            points = np.stack([self.cuirass_point(theta, np.full(96, height) + dz, lift + out) for dz, out in profile])
            base = self.cuirass_point(theta, np.full(96, height), lift)
            points[:, :, 1] += base[None, :, 1] - points[:, :, 1].mean(0)[None]
            obj = self.builder.add_grid(f"Belt.{index}", points, self.m["strap"], self.torso_bones, wrap=True)
            self.builder.recalculate(obj)
            for offset in ((-0.034, 0.034) if index < 2 else (0.0,)):
                self.add_buckle(f"{index}.{offset:+.3f}", offset, height, lift, 0.026 if index < 2 else 0.034)
            for offset in (-0.085, -0.072, 0.072, 0.085):
                angle = offset / 0.115
                point = self.cuirass_point(np.array(angle), np.array(height), lift + 0.003)
                self.builder.add_stud(f"BeltStud.{index}.{offset}", point, self.normal_at(self.cuirass_point, angle, height), 0.004, self.m["steel"], self.torso_bones)

    def add_buckle(self, label, offset, height, lift, size):
        angle = offset / 0.115
        point = self.cuirass_point(np.array(angle), np.array(height), lift + 0.007)
        normal = self.normal_at(self.cuirass_point, angle, height)
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1)
        self.builder.add_plate(f"Buckle.{label}", octagon * size, 0.007, point, normal, (0, 0, 1), self.m["steel"], self.torso_bones, hole=octagon * size * 0.58)
        bar = [(-size * 0.9, -0.003), (size * 0.9, -0.003), (size * 0.9, 0.003), (-size * 0.9, 0.003)]
        self.builder.add_plate(f"BuckleBar.{label}", bar, 0.006, point + normal * 0.002, normal, (0, 0, 1), self.m["steel"], self.torso_bones, bevel=0.001)

    def cape_point(self, along, around):
        heights = [1.545, 1.532, 1.508, 1.478, 1.430, 1.370, 1.250, 1.100, 0.900, 0.600, 0.240]
        keys = np.array([0, 0.04, 0.09, 0.13, 0.17, 0.22, 0.31, 0.43, 0.57, 0.77, 1.0])
        z = monotone_curve(keys, heights, along)
        width = monotone_curve(keys, [0.078, 0.118, 0.172, 0.200, 0.226, 0.240, 0.250, 0.262, 0.285, 0.325, 0.375], along)
        front = monotone_curve(keys, [0.066, 0.092, 0.118, 0.130, 0.130, 0.130, 0.130, 0.130, 0.130, 0.130, 0.130], along)
        back = monotone_curve(keys, [0.096, 0.112, 0.130, 0.142, 0.152, 0.156, 0.158, 0.164, 0.182, 0.222, 0.275], along)
        reach = monotone_curve(keys, [2.64, 2.62, 2.50, 1.75, 1.12, 1.02, 1.00, 1.00, 1.02, 1.06, 1.10], along)
        power = monotone_curve(keys, [2.2, 2.3, 2.4, 2.7, 3.0, 3.0, 3.0, 2.9, 2.7, 2.5, 2.3], along)
        theta = np.pi + reach * around
        x, forward = superellipse(theta, width, front, back, power)
        drape = smoothstep(0.16, 1.0, along)
        wave = np.sin(around * 15 + 0.9 * np.sin(around * 4 + along * 1.5))
        folds = (0.026 * np.sign(wave) * np.abs(wave) ** 0.8 + 0.008 * np.sin(around * 33 + 1.1 + along * 2)) * drape
        gathers = 0.0035 * np.sin(around * 24 + 0.6) * smoothstep(0.07, 0.16, along) * (1 - drape)
        scale = 1 + (folds + gathers) / 0.24
        hem = 0.010 * np.sin(around * 15 + 0.4) * smoothstep(0.85, 1.0, along)
        return self.rest_on_sheath(x * scale, -forward * scale, z + hem)

    def rest_on_sheath(self, x, y, z):
        mouth, tip = self.sheath_mouth, self.sheath_tip
        t = np.clip((mouth[2] - z) / (mouth[2] - tip[2]), 0, 1)
        sheath_x = mouth[0] + t * (tip[0] - mouth[0])
        sheath_y = mouth[1] + t * (tip[1] - mouth[1])
        ridge = np.hypot(sheath_x, sheath_y) + self.sheath_clearance - 0.20 * np.clip(tip[2] - z, 0, None)
        radius = np.hypot(x, y)
        offset = np.arctan2(y, x) - np.arctan2(sheath_y, sheath_x)
        tension = 0.017 * (1 + np.sin(offset * 21 + z * 7 + 0.8 * np.sin(z * 11))) * smoothstep(0.05, 0.25, np.abs(offset))
        tent = (ridge + tension) * np.exp(-np.abs(offset / self.drape_width) ** 2.2)
        sharpness = 70.0
        draped = np.logaddexp(radius * sharpness, tent * sharpness) / sharpness
        push = (draped - radius) * smoothstep(0.95, 0.78, z)
        stretch = 1 + push / radius
        return np.stack([x * stretch, y * stretch, z + 0.20 * push], -1)

    def build_cape(self):
        bones = ["chest", "spine", "hips"]
        along = np.r_[np.linspace(0, 0.22, 24, endpoint=False), np.linspace(0.22, 1, 46)]
        grid_around, grid_along = np.meshgrid(np.linspace(-1, 1, 121), along)
        points = self.cape_point(grid_along, grid_around)
        obj = self.builder.add_grid("Cape", points, self.m["cape"], bones)
        self.face_outward(obj)
        obj.data.materials.append(self.m["lining"])
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=-1, material_offset=1)
        for column, label in ((0, "R"), (-1, "L")):
            edge = points[::2, column]
            self.builder.add_tube(f"CapeEdge.{label}", edge, [0.0042] * len(edge), self.m["strap"], bones, segments=8, rows=110)
        hem = points[-1, ::2]
        self.builder.add_tube("CapeHem", hem, [0.0042] * len(hem), self.m["strap"], bones, segments=8, rows=180, reference=(0, 0, 1))
        self.build_cape_fastening()

    def build_cape_fastening(self):
        angles = np.linspace(-0.62, 0.62, 13)
        for strand, (drop, sag) in enumerate(((1.496, 0.020), (1.484, 0.036))):
            heights = drop - sag * (1 - (angles / 0.62) ** 2)
            path = np.array([self.cuirass_point(np.array(a), np.array(h), 0.010) for a, h in zip(angles, heights)])

            def links(t, angle):
                return 0.0011 * np.sin(t * 2 * np.pi * 26 + 2 * angle)

            self.builder.add_tube(f"CapeChain.{strand}", path, [0.0030] * len(path), self.m["steel"], ["chest"], segments=8, displace=links, rows=160, reference=(0, 0, 1))
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1) * 0.021
        for sign in (1, -1):
            angle = sign * 0.64
            point = self.cuirass_point(np.array(angle), np.array(1.490), 0.016)
            normal = self.normal_at(self.cuirass_point, angle, 1.470)
            self.builder.add_plate(f"CapeBrooch.{sign}", octagon, 0.008, point, normal, (0, 0, 1), self.m["steel"], ["chest"], bevel=0.003)
            self.builder.add_stud(f"CapeBroochGem.{sign}", point + normal * 0.003, normal, 0.0095, self.m["leyiron"], ["chest"])

    def build_skirt(self):
        bones = ["hips", "thigh.L", "thigh.R"]
        theta, drop = np.meshgrid(np.linspace(-np.pi, np.pi, 128, endpoint=False), np.linspace(0, 1, 22))
        width = 0.170 + 0.056 * drop**0.8
        front = 0.112 + 0.052 * drop**0.8
        back = 0.122 + 0.044 * drop**0.8
        x, forward = superellipse(theta, width, front, back, 2.4)
        pleats = 1 + 0.030 * drop * np.sin(theta * 14 + 0.5 * np.sin(theta * 3))
        points = np.stack([x * pleats, -forward * pleats, 1.015 - 0.245 * drop], -1)
        obj = self.builder.add_grid("Skirt", points, self.m["cuirass"], bones, wrap=True)
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=-1)
        hem = np.concatenate([points[-1, ::2], points[-1, :1]])
        self.builder.add_tube("SkirtHem", hem, [0.0042] * len(hem), self.m["strap"], bones, segments=8, rows=190, reference=(0, 0, 1))

    def face_outward(self, obj):
        score = 0.0
        for polygon in obj.data.polygons:
            outward = Vector((polygon.center.x, polygon.center.y, max(polygon.center.z - 1.48, 0) * 4))
            score += polygon.normal.dot(outward) * polygon.area
        if score < 0:
            obj.data.flip_normals()

    def build_collar(self):
        rise, around = np.meshgrid(np.linspace(0, 1, 22), np.linspace(-1, 1, 91), indexing="ij")
        theta = around * (np.pi - 0.50) + np.pi
        turn = np.abs(around)
        height = 0.088 - 0.012 * turn**2 + 0.022 * smoothstep(0.80, 1.0, turn)
        flare = 0.004 + 0.026 * rise**1.5 + 0.020 * smoothstep(0.75, 1.0, turn) * rise
        x, forward = superellipse(theta, 0.088 + flare, 0.078 + flare, 0.104 + flare, 2.1)
        points = np.stack([x, -forward, 1.522 + rise * height + 0.008 * np.cos(theta + np.pi)], -1)
        obj = self.builder.add_grid("CapeCollar", points, self.m["jacket"], ["chest"])
        score = sum(p.normal.dot(Vector((p.center.x, p.center.y, 0))) * p.area for p in obj.data.polygons)
        if score < 0:
            obj.data.flip_normals()
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.007, offset=-1)
        rim = points[-1][::5]
        self.builder.add_tube("CollarRim", rim, [0.0046] * len(rim), self.m["strap"], ["chest"], segments=8, rows=90, reference=(0, 0, 1))
        for side in (1, -1):
            for index, level in enumerate((4, 11, 18)):
                point = points[level, 86 if side > 0 else 4]
                self.builder.add_stud(f"CollarStud.{side}.{index}", point, (point[0], point[1], 0), 0.0055, self.m["steel"], ["chest"])

    def arm_path(self, side):
        return np.array([(side * 0.165, 0.008, 1.478), (side * 0.205, 0.012, 1.440), (side * 0.243, 0.020, 1.330), (side * 0.274, 0.024, 1.215), (side * 0.306, 0.000, 1.090), (side * 0.330, -0.024, 0.985)])

    def build_arm(self, side, label):
        bones = self.arm_sets[label]
        radii = [(0.055, 0.062), (0.061, 0.068), (0.061, 0.066), (0.052, 0.056), (0.050, 0.053), (0.044, 0.046)]

        def creases(t, angle):
            elbow = np.exp(-0.5 * ((t - 0.56) / 0.11) ** 2)
            inner = 0.35 + 0.65 * smoothstep(-0.6, 0.8, np.sin(angle) * -1)
            rings = np.sin(t * 62 + 2.6 * np.sin(angle + 0.6) + 1.5 * np.sin(t * 23)) * 0.0026 * elbow * inner
            return (rings + 0.0085 * fractal_noise(np.cos(angle) * 1.6 + t * 4 + 5, t * 9 + np.sin(angle) * 2.2, 3, 4 + side)) * smoothstep(0.69, 0.61, t) * smoothstep(0.24, 0.36, t)

        self.builder.add_tube(f"Sleeve.{label}", self.arm_path(side), radii, self.m["jacket"], bones, 40, creases, rows=96)
        cuff = np.array([(side * 0.293, 0.011, 1.145), (side * 0.311, -0.005, 1.065), (side * 0.332, -0.026, 0.975)])
        self.builder.add_tube(f"Bracer.{label}", cuff, [(0.0545, 0.0575), (0.0525, 0.0550), (0.0490, 0.0510)], self.m["cuirass"], bones, 40, rows=12)
        for index, t in enumerate((0.10, 0.50, 0.90)):
            centre = cuff[0] + (cuff[2] - cuff[0]) * t
            self.builder.add_tube(f"BracerStrap.{label}.{index}", [centre - (cuff[2] - cuff[0]) * 0.05, centre + (cuff[2] - cuff[0]) * 0.05], [(0.0575 - 0.0055 * t, 0.0605 - 0.0065 * t)] * 2, self.m["strap"], bones, 40, rows=4)
        self.build_pauldron(side, label)
        if side > 0:
            self.build_emblem()

    def build_pauldron(self, side, label):
        bones = [f"clavicle.{label}", f"upper_arm.{label}"]
        for layer in range(3):
            spread, tilt = np.meshgrid(np.linspace(-1, 1, 30), np.linspace(0, 1, 12))
            centre = np.array([side * (0.180 + layer * 0.016), 0.012, 1.444 - layer * 0.034])
            radius = 0.084 - layer * 0.001
            start, end = 1.95 - layer * 0.50, 0.55 - layer * 0.28
            lift = start + (end - start) * tilt
            phi = spread * (1.25 + 0.10 * layer)
            x = centre[0] + side * radius * np.cos(lift) * np.cos(phi)
            y = centre[1] + radius * 1.12 * np.sin(phi) * (0.75 + 0.25 * np.cos(lift))
            z = centre[2] + radius * np.sin(lift) * (0.72 + 0.28 * np.cos(phi)) - 0.006 * np.abs(spread) ** 3
            points = np.stack([x, y, z], -1)
            obj = self.builder.add_grid(f"Pauldron.{label}.{layer}", points, self.m["cuirass"], bones)
            score = sum(p.normal.dot(p.center - Vector(centre)) * p.area for p in obj.data.polygons)
            if score < 0:
                obj.data.flip_normals()
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=1)
            edge = points[-1][::3]
            self.builder.add_tube(f"PauldronEdge.{label}.{layer}", edge, [0.0042] * len(edge), self.m["steel"], bones, 8, rows=40, reference=(0, 0, 1))
            for index in (3, 10, 19, 26):
                point = points[8, index]
                self.builder.add_stud(f"PauldronStud.{label}.{layer}.{index}", point + (point - centre) / np.linalg.norm(point - centre) * 0.005, point - centre, 0.0042, self.m["steel"], bones)

    def build_emblem(self):
        size = 512
        ys, xs = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
        radius = np.hypot(xs, ys)
        mask = (np.abs(radius - 0.88) < 0.055).astype(float)
        body = (np.abs(xs) < 0.30 - 0.06 * ys) & (np.abs(ys + 0.08) < 0.36)
        pane = (np.abs(xs) < 0.22 - 0.06 * ys) & (np.abs(ys + 0.08) < 0.28)
        mask = np.maximum(mask, body & ~pane)
        mask = np.maximum(mask, (np.abs(ys - 0.36) < 0.05) & (np.abs(xs) < 0.36))
        mask = np.maximum(mask, (np.abs(ys + 0.52) < 0.06) & (np.abs(xs) < 0.38))
        mask = np.maximum(mask, (np.abs(np.hypot(xs, ys - 0.52) - 0.14) < 0.035) & (ys > 0.40))
        flame = (np.abs(xs) < 0.11 * np.sqrt(np.clip(1 - ((ys + 0.10) / 0.22) ** 2, 0, 1))) & (np.abs(ys + 0.10) < 0.22)
        mask = np.maximum(mask, flame)
        pixels = np.concatenate([np.broadcast_to(np.array([0.60, 0.72, 0.86]), (size, size, 3)), mask[..., None]], -1)
        material = self.m.make("LanternEmblem", (1, 1, 1), 0.6, colour_map=self.m.save_image("lantern_emblem", pixels), alpha=True)
        sleeve = self.builder.tube_points(self.arm_path(1), [(0.0715, 0.0755), (0.0715, 0.0790), (0.0655, 0.0705), (0.0565, 0.0605), (0.054, 0.057), (0.048, 0.050)], 160, rows=200)
        outermost = int(np.argmax(sleeve[75, :, 0]))
        strip = np.take(sleeve[62:93:2], np.arange(outermost - 16, outermost + 17, 2) % 160, axis=1)
        if strip[0, 0, 1] > strip[0, -1, 1]:
            strip = strip[:, ::-1]
        u, v = np.meshgrid(np.linspace(0, 1, strip.shape[1]), np.linspace(1, 0, strip.shape[0]))
        obj = self.builder.add_grid("LanternEmblem", strip, material, self.arm_sets["L"], np.stack([u, v], -1))
        if sum((p.normal * p.area for p in obj.data.polygons), Vector()).x < 0:
            obj.data.flip_normals()

    def fuse(self, name, objects, material, bones, voxel, smooth_steps):
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        merged = objects[0]
        bpy.context.view_layer.objects.active = merged
        self.builder.parts = [part for part in self.builder.parts if part[0] not in objects]
        bpy.ops.object.join()
        self.builder.apply_modifier(merged, "REMESH", mode="VOXEL", voxel_size=voxel)
        self.builder.apply_modifier(merged, "SMOOTH", factor=0.5, iterations=smooth_steps)
        self.builder.apply_modifier(merged, "DECIMATE", ratio=0.22)
        vertices = [tuple(v.co) for v in merged.data.vertices]
        faces = [tuple(p.vertices) for p in merged.data.polygons]
        bpy.data.objects.remove(merged)
        return self.builder.add_mesh(name, vertices, faces, material, bones)

    def build_hand(self, side, label):
        def place(points):
            return [(side * x, y, z) for x, y, z in points]

        bones = [f"hand.{label}"]
        pieces = [
            self.builder.add_tube("palm", place([(0.326, -0.020, 1.010), (0.334, -0.030, 0.965), (0.340, -0.038, 0.925), (0.344, -0.043, 0.880), (0.345, -0.045, 0.862)]), [(0.029, 0.034), (0.024, 0.031), (0.019, 0.042), (0.017, 0.044), (0.012, 0.038)], self.m["strap"], bones, 24)
        ]
        fingers = [(-0.078, 0.0100, 0.076), (-0.055, 0.0105, 0.084), (-0.032, 0.0100, 0.078), (-0.011, 0.0088, 0.062)]
        for y, radius, length in fingers:
            path = [(0.344, y, 0.885), (0.346, y - 0.002, 0.865), (0.345, y - 0.005, 0.865 - length * 0.45), (0.336, y - 0.007, 0.865 - length * 0.80), (0.326, y - 0.008, 0.865 - length)]
            pieces.append(self.builder.add_tube("finger", place(path), [radius, radius * 1.06, radius * 0.96, radius * 0.88, radius * 0.60], self.m["strap"], bones, 14))
        thumb = [(0.336, -0.050, 0.935), (0.330, -0.078, 0.912), (0.324, -0.095, 0.882), (0.319, -0.101, 0.855)]
        pieces.append(self.builder.add_tube("thumb", place(thumb), [0.0150, 0.0135, 0.0115, 0.0070], self.m["strap"], bones, 14))
        self.fuse(f"Glove.{label}", pieces, self.m["strap"], bones, 0.0028, 4)
        for index, (y, *_rest) in enumerate(fingers):
            self.builder.add_stud(f"Knuckle.{label}.{index}", (side * 0.3555, y, 0.876), (side, 0, 0.2), 0.0065, self.m["steel"], bones)
        self.builder.add_stud(f"GraftNode.{label}", (side * 0.3590, -0.040, 0.912), (side, 0, 0.1), 0.0095, self.m["leyiron"], bones)

    def build_leg(self, side, label):
        bones = ["hips", f"thigh.{label}", f"shin.{label}"]

        def wrinkles(t, angle):
            knee = np.exp(-0.5 * ((t - 0.80) / 0.10) ** 2)
            return np.sin(t * 48 + 2.4 * np.sin(angle)) * 0.0024 * knee + 0.009 * fractal_noise(np.cos(angle) * 2 + 3, t * 10 + np.sin(angle) * 2, 3, 30 + side)

        thigh = [(side * 0.078, 0.004, 0.965), (side * 0.092, 0.000, 0.880), (side * 0.103, -0.004, 0.720), (side * 0.115, -0.006, 0.530), (side * 0.120, 0.006, 0.420)]
        self.builder.add_tube(f"Trousers.{label}", thigh, [(0.088, 0.104), (0.092, 0.104), (0.079, 0.087), (0.060, 0.064), (0.056, 0.062)], self.m["trousers"], bones, 36, wrinkles, rows=70)
        shin = self.builder.add_tube("shaft", [(side * 0.116, -0.004, 0.500), (side * 0.120, 0.008, 0.400), (side * 0.125, 0.018, 0.260), (side * 0.130, 0.024, 0.130), (side * 0.131, 0.020, 0.050)], [(0.069, 0.074), (0.067, 0.073), (0.057, 0.061), (0.047, 0.053), (0.044, 0.058)], self.m["boots"], bones, 36)
        foot = self.builder.add_tube("foot", [(side * 0.129, 0.078, 0.046), (side * 0.130, 0.060, 0.048), (side * 0.131, 0.010, 0.056), (side * 0.136, -0.060, 0.050), (side * 0.143, -0.125, 0.040), (side * 0.148, -0.175, 0.032), (side * 0.150, -0.198, 0.026)], [(0.020, 0.030), (0.036, 0.044), (0.042, 0.052), (0.046, 0.044), (0.051, 0.034), (0.042, 0.026), (0.018, 0.014)], self.m["boots"], bones, 28, reference=(0, 0, 1))
        boot_bones = [f"shin.{label}", f"foot.{label}"]
        self.fuse(f"Boot.{label}", [shin, foot], self.m["boots"], boot_bones, 0.006, 5)
        angle = np.linspace(0, 2 * np.pi, 36, endpoint=False)
        contour = [(0.129, 0.085, 0.040), (0.130, 0.020, 0.046), (0.136, -0.060, 0.050), (0.143, -0.130, 0.053), (0.150, -0.205, 0.022)]
        ys = [p[1] for p in contour][::-1]
        wave = -0.060 + 0.148 * np.cos(angle)
        mid = np.interp(wave, ys, [p[0] for p in contour][::-1])
        half = 0.053 * np.abs(np.sin(angle)) ** 0.75 * np.where(wave > 0.0, 0.84, 1.0)
        outline = np.stack([side * mid + np.sign(np.sin(angle)) * half, wave], -1)
        sole = np.stack([np.concatenate([outline, np.full((36, 1), height)], 1) for height in (0.0, 0.016, 0.020)])
        obj = self.builder.add_grid(f"Sole.{label}", sole, self.m["strap"], boot_bones, wrap=True, cap_start=True, cap_end=True)
        self.builder.recalculate(obj)
        for index, (height, wide, deep, y) in enumerate(((0.455, 0.0715, 0.0775, 0.002), (0.300, 0.0635, 0.0690, 0.015), (0.150, 0.0520, 0.0580, 0.023))):
            x = side * float(np.interp(height, [0.13, 0.26, 0.40, 0.50], [0.130, 0.125, 0.120, 0.116]))
            self.builder.add_tube(f"BootStrap.{label}.{index}", [(x, y, height - 0.013), (x, y, height + 0.013)], [(wide, deep)] * 2, self.m["strap"], boot_bones, 36, rows=4)
            self.builder.add_plate(f"BootBuckle.{label}.{index}", [(-0.014, -0.016), (0.014, -0.016), (0.014, 0.016), (-0.014, 0.016)], 0.006, (x, y - deep - 0.002, height), (0, -1, 0), (0, 0, 1), self.m["steel"], boot_bones, hole=[(-0.008, -0.010), (0.008, -0.010), (0.008, 0.010), (-0.008, 0.010)])

    def build_sword(self):
        bones = ["hips"]
        hilt, tip = self.sheath_mouth, self.sheath_tip
        axis = (hilt - tip) / np.linalg.norm(hilt - tip)
        back = np.array([1.0, 0.0, 0.0])
        back = back - axis * (back @ axis)
        back /= np.linalg.norm(back)
        flat = tuple(back)
        self.builder.add_tube("Scabbard", [tip, tip + axis * 0.05, tip + axis * 0.5, hilt], [(0.010, 0.006), (0.022, 0.010), (0.026, 0.012), (0.028, 0.013)], self.m["strap"], bones, 20, rows=40, reference=flat)
        self.builder.add_tube("ScabbardChape", [tip - axis * 0.006, tip + axis * 0.03, tip + axis * 0.10], [(0.010, 0.008), (0.022, 0.012), (0.026, 0.0135)], self.m["steel"], bones, 20, reference=flat)
        for index, reach in enumerate((0.03, 0.22)):
            self.builder.add_tube(f"ScabbardBand.{index}", [hilt - axis * reach, hilt - axis * (reach + 0.035)], [(0.031, 0.016)] * 2, self.m["steel"], bones, 20, rows=4, reference=flat)
            self.build_hanger(index, hilt - axis * (reach + 0.0175), back)
        across = np.cross(axis, back)
        across /= np.linalg.norm(across)
        guard = [hilt + across * s * 0.092 + axis * (0.012 + 0.018 * abs(s) ** 2) for s in np.linspace(-1, 1, 7)]
        self.builder.add_tube("SwordGuard", guard, [0.0095, 0.0080, 0.0085, 0.0120, 0.0085, 0.0080, 0.0095], self.m["steel"], bones, 12, reference=flat)

        def wrap(t, angle):
            return 0.0011 * np.sin(t * 2 * np.pi * 15 + angle)

        self.builder.add_tube("SwordGrip", [hilt + axis * 0.015, hilt + axis * 0.11, hilt + axis * 0.205], [(0.0135, 0.0115), (0.0150, 0.0125), (0.0120, 0.0105)], self.m["strap"], bones, 18, wrap, rows=90, reference=flat)
        pommel = hilt + axis * 0.222
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1) * 0.025
        self.builder.add_plate("SwordPommel", octagon, 0.020, pommel, back, axis, self.m["steel"], bones, bevel=0.004)
        for sign in (1, -1):
            self.builder.add_stud(f"PommelGem.{sign}", pommel + back * sign * 0.010, back * sign, 0.011, self.m["leyiron"], bones)


    def build_hanger(self, index, band, outward):
        angle = (1.25, 1.95)[index]
        belt = self.cuirass_point(np.array(angle), np.array(1.010), 0.014)
        normal = self.normal_at(self.cuirass_point, angle, 1.010)
        anchor = band - outward * 0.014
        middle = (belt + anchor) / 2 + normal * 0.012 - np.array([0, 0, 0.008])
        path = [belt + np.array([0, 0, 0.020]), belt + normal * 0.004, middle, anchor]
        self.builder.add_tube(f"Hanger.{index}", path, [(0.0110, 0.0030)] * 4, self.m["strap"], ["hips"], 12, rows=24, reference=tuple(normal))
        self.builder.add_stud(f"HangerStud.{index}", belt + normal * 0.006, normal, 0.0065, self.m["steel"], ["hips"])


class Exporter:
    def __init__(self, builder):
        self.builder = builder
        self.rig = builder.skeleton.armature
        self.idle_frames = 120

    def join_by_material(self):
        groups = {}
        for obj, bones in self.builder.parts:
            self.builder.skeleton.bind(obj, bones)
            key = "Sword" if obj.name.startswith(("Sword", "Scabbard", "Pommel")) else obj.data.materials[0].name
            groups.setdefault(key, []).append(obj)
        self.meshes = []
        for name, objects in groups.items():
            bpy.ops.object.select_all(action="DESELECT")
            for obj in objects:
                obj.select_set(True)
            bpy.context.view_layer.objects.active = objects[0]
            if len(objects) > 1:
                bpy.ops.object.join()
            objects[0].name = objects[0].data.name = f"Aldren_{name}"
            self.meshes.append(objects[0])

    def triangulate_caps(self):
        for mesh in self.meshes:
            edit = bmesh.new()
            edit.from_mesh(mesh.data)
            bmesh.ops.triangulate(edit, faces=[f for f in edit.faces if len(f.verts) > 4])
            edit.to_mesh(mesh.data)
            edit.free()

    def bake_occlusion(self):
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 48
        scene.world = scene.world or bpy.data.worlds.new("World")
        scene.world.light_settings.distance = 0.12
        scene.render.bake.target = "VERTEX_COLORS"
        for mesh in self.meshes:
            attribute = mesh.data.color_attributes.new("Occlusion", "FLOAT_COLOR", "POINT")
            mesh.data.color_attributes.active_color = attribute
            mesh.data.color_attributes.render_color_index = 0
        bpy.ops.object.select_all(action="DESELECT")
        for mesh in self.meshes:
            mesh.select_set(True)
        bpy.context.view_layer.objects.active = self.meshes[0]
        bpy.ops.object.bake(type="AO")
        for mesh in self.meshes:
            data = mesh.data.color_attributes["Occlusion"].data
            values = np.empty(len(data) * 4, np.float32)
            data.foreach_get("color", values)
            values = values.reshape(-1, 4)
            floor = 0.55 if "Skin" in mesh.name else 0.22
            values[:, :3] = floor + (1 - floor) * np.clip(values[:, :1] * 1.15, 0, 1)
            values[:, 3] = 1
            if "Eyes" in mesh.name or "Emblem" in mesh.name:
                values[:, :3] = 1
            data.foreach_set("color", values.ravel())

    def animate_idle(self):
        scene = bpy.context.scene
        scene.render.fps = 30
        scene.frame_start, scene.frame_end = 1, self.idle_frames + 1
        poses = {
            "spine": ((1.0, 0, 0), 0.0), "chest": ((-1.4, 0, 0), 0.6), "neck": ((0.7, 0, 0), 0.9), "head": ((0.6, 1.8, 0), 1.4),
            "upper_arm.L": ((0.5, 0, 0.9), 0.5), "upper_arm.R": ((0.5, 0, -0.9), 0.5),
            "forearm.L": ((1.0, 0, 0), 0.9), "forearm.R": ((1.0, 0, 0), 1.2),
        }
        for frame in range(1, self.idle_frames + 2, 10):
            phase = (frame - 1) / self.idle_frames * 2 * math.pi
            for name, (angles, delay) in poses.items():
                bone = self.rig.pose.bones[name]
                bone.rotation_mode = "XYZ"
                bone.rotation_euler = [math.radians(a) * math.sin(phase - delay) for a in angles]
                bone.keyframe_insert("rotation_euler", frame=frame)
        self.rig.animation_data.action.name = "idle"
        scene.frame_set(1)

    def export(self):
        self.join_by_material()
        self.triangulate_caps()
        self.bake_occlusion()
        self.animate_idle()
        triangles = sum(len(p.vertices) - 2 for mesh in self.meshes for p in mesh.data.polygons)
        for mesh in self.meshes:
            print("ALDREN", mesh.name, sum(len(p.vertices) - 2 for p in mesh.data.polygons))
        print(f"ALDREN meshes={len(self.meshes)} triangles={triangles} bones={len(self.rig.data.bones)}")
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_DIR / "AldrenVey.blend"))
        bpy.ops.export_scene.gltf(filepath=str(OUTPUT_DIR / "AldrenVey.glb"), export_format="GLB", export_tangents=True, export_vertex_color="ACTIVE", export_animations=True, export_yup=True)


def main():
    builder = CharacterBuilder()
    HeadSculpt(builder).build()
    OutfitBuilder(builder).build()
    Exporter(builder).export()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
