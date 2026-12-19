import sys
import traceback
from pathlib import Path

import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import HumanoidBuilder
from common.modelling.graftplay import smith_motions
from common.modelling.head import CHIN_HEIGHT, VariedHead
from common.modelling.outfit import Outfit
from common.modelling.sculpting import MaterialLibrary, bump, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton
from Fisherwoman.build_fisherwoman import FisherOutfit
from MasterOduvar.tool_arm import ToolArm

SHOULDER_SHIFT = 0.022
RUDDY_SKIN = np.array([0.745, 0.530, 0.430])
LENS_HINGE = np.array([-0.0345, -0.1200, CHIN_HEIGHT + 0.1640])
LENS_AXIS = np.array([1.0, 0.0, 0.0])
LENS_RAISED = -118.0


def unit(vector):
    return np.asarray(vector, float) / np.linalg.norm(vector)


class OduvarMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "shirt": self.make_cloth("SmithLinen", (0.520, 0.475, 0.400), 11),
            "apron": self.make("ApronLeather", (0.5, 0.35, 0.15), 0.66, normal=self.leather_normal, colour_map=self.make_apron()),
            "trousers": self.make_cloth("SootTrousers", (0.165, 0.152, 0.145), 23),
            "boots": self.make("SmithBoots", (0.038, 0.028, 0.022), 0.56, normal=self.leather_normal),
            "belt_leather": self.make("ToolBelt", (0.110, 0.058, 0.032), 0.52, normal=self.leather_normal),
            "brass": self.make("Brass", (0.540, 0.365, 0.140), 0.36, metallic=0.95),
            "brass_dark": self.make("TarnishedBrass", (0.190, 0.130, 0.060), 0.50, metallic=0.85),
            "copper": self.make("CopperTube", (0.480, 0.195, 0.095), 0.38, metallic=0.95),
            "iron": self.make("GraftIron", (0.110, 0.108, 0.112), 0.50, metallic=0.85),
            "rust": self.make_cloth("RustyPatch", (0.290, 0.140, 0.075), 47),
            "wood": self.make("ToolHandle", (0.210, 0.110, 0.050), 0.50),
            "rag": self.make_cloth("OilyRag", (0.420, 0.330, 0.270), 51),
            "body_skin": self.make("BodySkin", (0.5, 0.35, 0.28), 0.60, colour_map=self.make_body_skin("body_skin_colour", 0.16)),
            "scarred_skin": self.make("ScarredSkin", (0.5, 0.3, 0.25), 0.48, colour_map=self.make_scars()),
            "glass": self.make("LensGlass", (0.8, 0.9, 0.85), 0.05, colour_map=self.save_image("lens_glass", np.broadcast_to(np.array([0.700, 0.800, 0.720, 0.260]), (8, 8, 4))), alpha=True),
        }

    def make_body_skin(self, name, soot):
        ys, xs = np.mgrid[0:256, 0:256] / 256
        smear = smoothstep(-0.20, 0.40, fractal_noise(xs * 9, ys * 9, 4, 29))[..., None] * soot
        tone = RUDDY_SKIN * 0.94 * (1 + 0.12 * fractal_noise(xs * 40, ys * 40, 3, 5))[..., None]
        return self.save_image(name, tone * (1 - smear) + np.array([0.130, 0.105, 0.090]) * smear)

    def make_scars(self):
        ys, xs = np.mgrid[0:256, 0:256] / 256
        sore = smoothstep(-0.16, 0.26, fractal_noise(xs * 7, ys * 7, 4, 37))[..., None]
        pale = smoothstep(0.80, 0.97, 1 - np.abs(fractal_noise(xs * 10, ys * 10, 3, 43)))[..., None] * 0.45
        colour = RUDDY_SKIN * (1 - 0.62 * sore) + np.array([0.600, 0.270, 0.240]) * 0.62 * sore
        return self.save_image("scarred_skin_colour", colour * (1 - pale) + np.array([0.860, 0.660, 0.590]) * pale)

    def make_apron(self):
        size = 1024
        v, u = np.mgrid[0:size, 0:size] / size
        colour = np.array([0.560, 0.370, 0.130]) * (1 + 0.30 * fractal_noise(u * 9, v * 9, 5, 3) + 0.10 * fractal_noise(u * 70, v * 70, 2, 9))[..., None]

        def tint(mask, target):
            colour[:] += (np.array(target) - colour) * np.clip(mask, 0, 1)[..., None]

        blotches = fractal_noise(u * 6, v * 8, 5, 21)
        tint(0.74 * smoothstep(0.55, 0.02, v + 0.45 * blotches), (0.120, 0.092, 0.072))
        tint(0.55 * smoothstep(0.10, 0.40, fractal_noise(u * 5 + 4, v * 5, 4, 31)), (0.200, 0.140, 0.085))
        splash = smoothstep(0.30, 0.36, fractal_noise(u * 11 + 2, v * 11, 4, 41)) * bump(u - 0.55, v - 0.62, 0.22, 0.20)
        tint(0.80 * splash, (0.230, 0.060, 0.035))
        rng = np.random.default_rng(8)
        for _ in range(26):
            place, reach = rng.uniform(0.08, 0.92, 2), rng.uniform(0.004, 0.013)
            away = np.hypot(u - place[0], (v - place[1]) * 1.3)
            tint(smoothstep(reach * 1.9, reach, away) * 0.75, (0.095, 0.060, 0.040))
        edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
        tint(0.8 * np.exp(-(((edge - 0.018) / 0.0020) ** 2)) * (np.sin((u + v) * 900) > -0.2), (0.740, 0.600, 0.360))
        tint(0.45 * smoothstep(0.014, 0.0, edge), (0.160, 0.100, 0.055))
        return self.save_image("apron_colour", colour)


class OduvarHead(VariedHead):
    def __init__(self, builder):
        super().__init__(builder, "")
        self.texture_size = 2048
        self.skin_tone = RUDDY_SKIN
        self.ear_tone = np.array([0.720, 0.440, 0.350])
        self.hair_dark, self.hair_range = np.array([0.330, 0.215, 0.140]), np.array([0.330, 0.270, 0.220])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.560, 0.390, 0.300), (0.420, 0.290, 0.200), (0.520, 0.360, 0.270)
        self.stubble = (0.16, 0.26)
        self.hair_volume, self.hair_shag, self.hair_floor = 1.70, 0.0150, 0.010
        self.iris_tone = np.array([0.190, 0.300, 0.330])
        self.neck_size = (0.0680, 0.056, 0.080)
        self.size = np.array([1.065, 1.030, 0.985])
        self.jowls, self.cheeks = 0.095, 0.0070
        self.double_chin, self.chin_spread = 0.016, 0.07
        self.eye_size, self.eye_gap = 1.02, 0.0012
        self.nose_width, self.nose_out, self.nose_drop = 0.52, 0.0055, 0.0030
        self.mouth_width, self.mouth_drop = 0.12, 0.0008
        self.brow_drop = -0.0018
        self.beard_length, self.moustache_length = 0.0240, 0.0150
        self.beard_edge = (97, 88)
        self.budgets |= {"Head": 11000, "Hair": 4200, "Beard": 4200, "Moustache": 1300, "Ear": 700, "Eye": 600}

    def hair_inside(self, azimuth, z):
        turn = np.degrees(np.abs(azimuth))
        crown = monotone_curve([0, 58, 72, 90, 120, 180], [0.0900, 0.1000, 0.1380, 0.1420, 0.1340, 0.1260], turn)
        return np.minimum(super().hair_inside(azimuth, z), crown + 0.006 * value_noise(azimuth * 11, azimuth * 0 + 5, 12) - z)

    def beard_cover(self, azimuth, ax, z):
        whiskers = super().beard_cover(azimuth, ax, z)
        turn = np.degrees(np.abs(azimuth))
        shaven = smoothstep(0.0200, 0.0330, ax + 0.10 * np.clip(z - 0.048, 0, 1))
        sideburns = smoothstep(64, 74, turn) * smoothstep(96, 90, turn) * smoothstep(0.040, 0.056, z) * smoothstep(0.128, 0.116, z)
        return np.maximum(whiskers * shaven, sideburns)

    def build_beard(self, x, forward, z, uv, length):
        azimuth, ax = np.arctan2(x, forward), np.abs(x)
        cover = self.beard_cover(azimuth, ax, z)
        strands = value_noise(azimuth * 34, z * 60, 8) + 0.6 * value_noise(azimuth * 80, z * 110, 17)
        tufts = np.clip(value_noise(azimuth * 13, z * 60 + ax * 90, 23), 0, 1)
        bush = bump(np.degrees(np.abs(azimuth)) - 58, z - 0.044, 25, 0.024)
        depth = length * (0.26 + 0.74 * bush) + 0.0060 * tufts * bush + 0.0015 * strands
        return self.add_facial_hair("Beard", x, forward, z, uv, cover, depth, 0.35 * bush)

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        out += self.cheeks * bump(ax - 0.0430, z - 0.0850, 0.0160, 0.0130)
        out += 0.0060 * bump(ax, z - 0.0800, 0.0120, 0.0090)
        out += 0.0024 * bump(ax - 0.0300, z - 0.1030, 0.0120, 0.0040)
        out -= 0.0022 * bump(ax - 0.0290, z - 0.0520, 0.0035, 0.0050)
        return out - 0.0011 * self.laughter_lines(x, ax, z)

    def laughter_lines(self, x, ax, z):
        forehead = sum(np.exp(-0.5 * ((z - height - 0.0030 * np.cos(x * 60) - 0.0008 * np.sin(x * 130 + shift)) / 0.0010) ** 2) for height, shift in ((0.1480, 0.4), (0.1560, 1.9), (0.1645, 2.6))) * smoothstep(0.052, 0.034, ax)
        away = ax - 0.0480
        crow = sum(np.exp(-0.5 * ((z - 0.1175 - start - slope * away) / 0.0008) ** 2) for slope, start in ((0.50, 0.0020), (0.12, 0.0), (-0.30, -0.0020))) * smoothstep(0.0, 0.0035, away) * smoothstep(0.0180, 0.0090, away)
        fold = np.exp(-0.5 * ((ax - 0.0200 - (0.078 - z) * 0.60) / 0.0024) ** 2) * smoothstep(0.048, 0.058, z) * smoothstep(0.088, 0.076, z)
        return forehead + crow + 2.4 * fold

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        ax = np.abs(x)
        red = (0.790, 0.350, 0.280)
        tint(front * 0.24 * bump(ax - 0.045, z - 0.084, 0.016, 0.014), red)
        tint(front * 0.32 * bump(ax, z - 0.079, 0.014, 0.010), red)
        tint(front * 0.45 * np.clip(self.laughter_lines(x, ax, z), 0, 1), (0.500, 0.290, 0.215))
        soot = smoothstep(-0.15, 0.40, fractal_noise(azimuth * 5 + 3, z * 42, 4, 77))
        tint(0.15 * soot, (0.200, 0.150, 0.125))
        smear = np.exp(-0.5 * (((z - 0.150 - (x - 0.010) * 0.30) / 0.0065) ** 2)) * smoothstep(-0.012, 0.004, x) * smoothstep(0.056, 0.040, x)
        tint(front * 0.62 * smear * (0.6 + 0.6 * fractal_noise(x * 190, z * 60, 3, 5)), (0.120, 0.095, 0.085))
        spots = smoothstep(0.26, 0.38, fractal_noise(azimuth * 12, z * 100, 3, 57)) * smoothstep(0.170, 0.190, z)
        tint(0.20 * spots, (0.560, 0.350, 0.240))
        burn = smoothstep(1.1, 0.7, np.hypot((x + 0.050) / 0.0130, (z - 0.1420) / 0.0110) + 0.30 * fractal_noise(x * 160, z * 160, 3, 63))
        tint(0.60 * burn, (0.800, 0.460, 0.400))

    def build(self):
        first = len(self.builder.parts)
        super().build()
        for obj, _ in self.builder.parts[first:]:
            if obj.name.endswith(".Head"):
                self.close_crown(obj)
        self.build_headband()
        self.build_fixed_lenses()
        self.build_lens_arm()

    def close_crown(self, obj):
        edit = bmesh.new()
        edit.from_mesh(obj.data)
        top = max(vertex.co.z for vertex in edit.verts)
        bmesh.ops.remove_doubles(edit, verts=[vertex for vertex in edit.verts if vertex.co.z > top - 0.003], dist=0.0060)
        rim = [edge for edge in edit.edges if edge.is_boundary and min(vertex.co.z for vertex in edge.verts) > top - 0.010]
        if rim:
            bmesh.ops.holes_fill(edit, edges=rim, sides=0)
        for face in edit.faces:
            face.smooth = True
        edit.to_mesh(obj.data)
        edit.free()

    def build_headband(self):
        materials = self.builder.materials
        theta, rise = np.meshgrid(self.theta, np.linspace(0, 1, 10))
        tilt = 0.012 * np.cos(theta)
        z = 0.1440 + 0.0240 * rise + tilt
        x, forward = self.surface(theta, z)
        reach = np.maximum(np.hypot(x, forward), 0.02)
        hair = 0.0030 * smoothstep(62, 95, np.degrees(np.abs(theta)))
        scale = 1 + (0.0048 + hair + 0.0010 * np.sin(np.pi * rise)) / reach
        band = self.builder.add_grid("LensBand", self.to_world(x * scale, forward * scale, z), materials["belt_leather"], ["head"], np.stack([theta * 1.6, z * 13], -1))
        self.builder.recalculate(band)
        self.builder.apply_modifier(band, "SOLIDIFY", thickness=0.0050, offset=-1)
        for index, turn in enumerate((-58, -42, 24, 42, 60)):
            point = scale_point(self, np.radians(turn), 0.1560 + 0.012 * np.cos(np.radians(turn)), 0.0062)
            self.builder.add_stud(f"LensBandStud.{index}", point, (point[0], point[1], 0), 0.0042, materials["brass"], ["head"])
        plate = scale_point(self, np.radians(-21), 0.1670, 0.0080)
        outline = [(-0.020, -0.014), (0.016, -0.014), (0.021, 0.0), (0.016, 0.014), (-0.020, 0.014)]
        self.builder.add_plate("LensHingePlate", outline, 0.0060, plate, (-0.34, -1, 0.10), (0, 0, 1), materials["brass_dark"], ["head"])
        bracket = [plate + (0, -0.002, 0), (plate + LENS_HINGE) / 2 + (0, -0.002, 0.002), LENS_HINGE]
        self.builder.add_tube("LensBracket", bracket, [0.0052, 0.0046, 0.0046], materials["brass_dark"], ["head"], 12, rows=12, reference=(1, 0, 0))
        self.builder.add_tube("LensPin", [LENS_HINGE - LENS_AXIS * 0.0130, LENS_HINGE + LENS_AXIS * 0.0130], [0.0050] * 2, materials["steel"], ["head"], 14, rows=4)

    def add_lens(self, name, centre, normal, radius, bones, depth=0.0090):
        materials = self.builder.materials
        normal = unit(normal)
        reference = unit(np.cross(normal, (0.21, 0.35, 0.91)))
        side = np.cross(normal, reference)
        turn = np.linspace(0, 2 * np.pi, 33)
        ring = centre + radius * (np.cos(turn)[:, None] * reference + np.sin(turn)[:, None] * side)
        self.builder.add_tube(f"{name}.Rim", ring, [(0.0026, depth / 2)] * 33, materials["brass"], bones, 12, rows=66, reference=tuple(normal))
        away, around = np.meshgrid(np.linspace(0.01, 1, 7), turn, indexing="ij")
        dome = centre + radius * away[..., None] * (np.cos(around)[..., None] * reference + np.sin(around)[..., None] * side) + normal * (0.16 * radius * (1 - away**2))[..., None]
        glass = self.builder.add_grid(f"{name}.Glass", dome, materials["glass"], bones)
        if sum((p.normal * p.area for p in glass.data.polygons), Vector()).dot(Vector(normal)) < 0:
            glass.data.flip_normals()
        for index, angle in enumerate((0.5, 2.6, 4.7)):
            away = np.cos(angle) * reference + np.sin(angle) * side
            self.builder.add_stud(f"{name}.Screw.{index}", centre + away * (radius + 0.0020), away, 0.0026, materials["steel"], bones)

    def build_fixed_lenses(self):
        materials = self.builder.materials
        pivot = scale_point(self, np.radians(56), 0.1600, 0.0110)
        self.builder.add_stud("LensFanPivot", pivot, (pivot[0], pivot[1], 0), 0.0095, materials["brass_dark"], ["head"])
        for index, (aim, length, radius) in enumerate((((0.50, -0.30, 1.00), 0.056, 0.0190), ((0.95, -0.12, 0.62), 0.052, 0.0150), ((0.10, -0.42, 1.00), 0.088, 0.0120))):
            aim = unit(aim)
            centre = pivot + aim * (length + radius) + unit((pivot[0], pivot[1], 0)) * (0.004 + 0.004 * index)
            self.builder.add_tube(f"LensFanArm.{index}", [pivot, pivot + (centre - pivot) * 0.4 + (0.004, -0.002, 0), centre - aim * radius], [0.0032, 0.0026, 0.0026], materials["brass_dark"], ["head"], 10, rows=14, reference=(0.4, 1, 0.1))
            self.add_lens(f"LensFan.{index}", centre, np.cross(aim, (0.86, 0.50, 0.0)) * (1 if np.cross(aim, (0.86, 0.50, 0.0))[1] < 0 else -1), radius, ["head"], 0.0070)

    def build_lens_arm(self):
        turn = np.array(Matrix.Rotation(np.radians(LENS_RAISED), 3, Vector(LENS_AXIS)))

        def raised(point):
            return LENS_HINGE + turn @ (np.asarray(point, float) - LENS_HINGE)

        materials, bones = self.builder.materials, ["lens"]
        eye = np.array([-0.0345, -0.1270, CHIN_HEIGHT + 0.1150])
        arm = [raised(LENS_HINGE), raised(LENS_HINGE + (0.0, -0.0130, -0.010)), raised(eye + (0.0, -0.0040, 0.0250))]
        self.builder.add_tube("LensArm", arm, [0.0036, 0.0034, 0.0030], materials["brass"], bones, 12, rows=16, reference=(1, 0, 0))
        facing = turn @ np.array([0.0, -1.0, 0.0])
        self.add_lens("LensMain", raised(eye), facing, 0.0230, bones, 0.0120)
        self.add_lens("LensSecond", raised(eye + (0, -0.0150, 0)), facing, 0.0165, bones, 0.0100)
        for index, angle in enumerate((0.4, 2.5, 4.6)):
            aside = np.array([np.cos(angle), 0, np.sin(angle)])
            self.builder.add_tube(f"LensPost.{index}", [raised(eye + aside * 0.0215), raised(eye + aside * 0.0180 + (0, -0.0150, 0))], [0.0018] * 2, materials["steel"], bones, 8, rows=4, reference=(0.3, 0.5, 0.8))


def scale_point(head, theta, height, lift):
    x, forward = head.surface(np.array(theta), np.array(height))
    scale = 1 + lift / np.hypot(x, forward)
    return head.to_world(np.array(x * scale), np.array(forward * scale), np.array(height))


class OduvarOutfit(FisherOutfit):
    def __init__(self, builder, tool_arm):
        super().__init__(builder, None)
        self.tool_arm = tool_arm
        self.arm_shift = SHOULDER_SHIFT
        self.leg_bulk = 1.10
        self.coat_keys = [0.36, 0.55, 0.80, 0.92, 1.03, 1.12, 1.22, 1.33, 1.42, 1.48, 1.53, 1.56]
        self.coat_width = [0.242, 0.236, 0.224, 0.218, 0.210, 0.211, 0.212, 0.212, 0.205, 0.187, 0.126, 0.080]
        self.coat_front = [0.196, 0.190, 0.186, 0.190, 0.196, 0.201, 0.190, 0.169, 0.143, 0.116, 0.082, 0.066]
        self.coat_back = [0.180, 0.172, 0.160, 0.156, 0.146, 0.141, 0.143, 0.149, 0.149, 0.137, 0.112, 0.088]

    def build(self):
        self.build_shirt()
        self.build_apron()
        self.build_apron_straps()
        first = len(self.builder.parts)
        self.add_belt("ToolBelt", 1.030, 0.023, 0.016)
        self.add_buckle("Front", 0.0, 1.030, 0.016, 0.034)
        self.builder.parts[first:] = [(obj, self.coat_weights) for obj, _ in self.builder.parts[first:]]
        self.build_right_arm()
        self.build_left_sleeve()
        self.build_hand(-1, "R")
        for side, label in ((1, "L"), (-1, "R")):
            Outfit.build_leg(self, side, label)
        self.build_tools()
        self.tool_arm.build()

    def build_shirt(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 101), np.linspace(0, 1, 46))
        z = 0.850 + (1.552 - 0.850) * rise
        folds = 0.0045 * np.sin(theta * 8 + z * 14 + 1.5 * np.sin(z * 9)) * smoothstep(1.46, 1.30, z) + 0.0100 * np.sin(theta * 11 + 1.2 * np.sin(theta * 2)) * smoothstep(1.02, 0.88, z)
        self.finish_cloth(self.builder.add_grid("Shirt", self.torso_point(theta, z, folds), self.m["shirt"], self.coat_weights, np.stack([theta / np.pi * 8, z * 13], -1)), 0.0040)
        around = np.linspace(0.30, 2 * np.pi - 0.30, 49)
        x, forward = superellipse(around, 0.082, 0.068, 0.092, 2.1)

        def creases(t, angle):
            return 0.0030 * np.sin(angle * 3 + t * 40) + 0.0018 * np.sin(t * 90)

        self.builder.add_tube("ShirtCollar", np.stack([x, 0.006 - forward, 1.560 - 0.020 * np.cos(around)], -1), [(0.0200, 0.0110)] * 49, self.m["shirt"], ["chest", "neck"], 20, creases, rows=110, reference=(0, 0, 1))

    def apron_edge(self, z):
        return monotone_curve([0.36, 0.60, 0.90, 1.05, 1.16, 1.28, 1.42, 1.46], [1.22, 1.26, 1.36, 1.38, 1.14, 0.80, 0.62, 0.60], z)

    def apron_point(self, across, z, lift=0.0):
        theta = across * self.apron_edge(z)
        loose = smoothstep(1.00, 0.55, z)
        folds = 0.0130 * np.sin(across * 9 + 1.2 * np.sin(across * 3)) * loose + 0.0020 * np.sin(across * 14 + z * 20) * (1 - loose)
        return self.torso_point(theta, z, 0.0120 + lift + folds)

    def build_apron(self):
        across, rise = np.meshgrid(np.linspace(-1, 1, 81), np.linspace(0, 1, 70))
        hem = 0.395 + 0.030 * np.abs(across) ** 4 + 0.008 * value_noise(across * 7, across * 0, 5)
        z = hem + (1.440 - hem) * rise
        points = self.apron_point(across, z)
        obj = self.builder.add_grid("Apron", points, self.m["apron"], self.coat_weights, np.stack([across * 0.5 + 0.5, rise], -1))
        self.finish_cloth(obj, 0.0055)
        edge = np.concatenate([points[:, 0], points[-1, 1:-1], points[::-1, -1], points[0, -2:0:-1]])
        self.builder.add_tube("ApronBinding", edge, [0.0046] * len(edge), self.m["belt_leather"], self.coat_weights, 8, rows=330, reference=(0.03, 0.02, 1))

    def strap_weights(self, points):
        return {"chest": smoothstep(1.16, 1.34, points[:, 2]), "spine": smoothstep(1.34, 1.16, points[:, 2])}

    def build_apron_straps(self):
        for side in (1, -1):
            front = [self.apron_point(np.array(side * 0.93), np.array(1.425), 0.004), self.torso_point(np.array(side * 0.66), np.array(1.485), 0.014)]
            over = [(side * 0.104, -0.020, 1.556), (side * 0.102, 0.050, 1.556)]
            back = [self.torso_point(np.array(np.pi - side * turn), np.array(height), 0.013) for turn, height in ((0.56, 1.470), (0.30, 1.380), (0.0, 1.290), (-0.36, 1.190), (-0.80, 1.100), (-1.30, 1.045))]
            path = np.array([*front, *over, *back])
            self.builder.add_tube(f"ApronStrap.{side}", path, [(0.0038, 0.0160)] * len(path), self.m["belt_leather"], self.strap_weights, 14, rows=90, reference=(1, 0, 0))
            spot = self.apron_point(np.array(side * 0.90), np.array(1.412), 0.008)
            self.builder.add_stud(f"ApronStrapStud.{side}", spot, self.normal_at(self.torso_point, side * 0.55, 1.405), 0.0090, self.m["brass"], ["chest"])

    def build_right_arm(self):
        bones = ["upper_arm.R", "forearm.R"]
        path = self.arm_path(-1)
        joint = np.array([-(0.19 + self.arm_shift), 0.010, 1.485])
        dome = [joint + np.array([-lean, 0, rise]) for lean, rise in ((-0.008, 0.018), (-0.006, 0.015), (-0.003, 0.008), (0.0, -0.004))]
        sleeve = np.array([*dome, path[1], path[2], path[2] * 0.25 + path[3] * 0.75])

        def creases(t, angle):
            return 0.0045 * np.sin(t * 30 + 2.4 * np.sin(angle)) * smoothstep(0.3, 0.7, t) + 0.0030 * np.sin(angle * 4 + t * 8)

        radii = [(0.0008, 0.0008), (0.022, 0.026), (0.040, 0.045), (0.050, 0.056), (0.063, 0.068), (0.064, 0.068), (0.062, 0.066)]
        self.builder.add_tube("Sleeve.R", sleeve, radii, self.m["shirt"], bones, 36, creases, rows=54)
        self.build_roll("R", sleeve[-1], unit(path[3] - path[2]), 0.0600)
        self.builder.add_tube("BareForearm", [sleeve[-1] - unit(path[3] - path[2]) * 0.02, path[3], path[3] * 0.5 + path[4] * 0.5, path[4], path[5], path[5] + (path[5] - path[4]) * 0.30], [(0.0490, 0.0520), (0.0500, 0.0540), (0.0505, 0.0550), (0.0440, 0.0480), (0.0325, 0.0370), (0.0290, 0.0345)], self.m["body_skin"], ["upper_arm.R", "forearm.R", "hand.R"], 32, lambda t, a: 0.0020 * np.sin(a * 2 + t * 6), rows=44)
        band = path[5] - unit(path[5] - path[4]) * 0.028
        self.builder.add_tube("WristStrap", [band - unit(path[5] - path[4]) * 0.014, band + unit(path[5] - path[4]) * 0.014], [(0.0395, 0.0440), (0.0375, 0.0425)], self.m["belt_leather"], ["forearm.R"], 28, rows=5)

    def build_roll(self, label, centre, along, size):
        def creases(t, angle):
            return 0.0022 * np.sin(t * 2 * np.pi * 7 + angle * 2) + 0.0014 * np.sin(angle * 4)

        side = unit(np.cross(along, (0, 1, 0)))
        front = np.cross(along, side)
        turn = np.linspace(0, 2 * np.pi, 25)
        for index, (shift, thick) in enumerate(((-0.014, 0.0105), (0.004, 0.0115))):
            ring = centre + along * shift + size * (np.cos(turn)[:, None] * side + np.sin(turn)[:, None] * front * 1.06)
            self.builder.add_tube(f"SleeveRoll.{label}.{index}", ring, [(thick, thick * 1.2)] * 25, self.m["shirt"], [f"upper_arm.{label}"], 14, creases, rows=72, reference=tuple(along))

    def build_left_sleeve(self):
        path = self.arm_path(1)
        joint = np.array([0.19 + self.arm_shift, 0.010, 1.485])
        dome = [joint + np.array([lean, 0, rise]) for lean, rise in ((-0.008, 0.018), (-0.006, 0.015), (-0.003, 0.008), (0.0, -0.004))]
        along = unit(path[2] - path[1])
        end = path[1] + along * 0.062
        self.builder.add_tube("Sleeve.L", [*dome, path[1], end], [(0.0008, 0.0008), (0.022, 0.026), (0.040, 0.045), (0.050, 0.056), (0.063, 0.068), (0.064, 0.068)], self.m["shirt"], ["upper_arm.L"], 36, lambda t, a: 0.0030 * np.sin(a * 4 + t * 8) + 0.0025 * np.sin(t * 28), rows=34)
        self.build_roll("L", end, along, 0.0605)

    def build_tools(self):
        for index, (middle, height, wide, tall) in enumerate(((0.36, 0.800, 0.15, 0.130), (-0.40, 0.790, 0.17, 0.145))):
            across, rise = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(-0.5, 0.5, 9))
            gape = 0.016 * (1 - across**2) ** 0.5 * (0.4 + 0.6 * (rise + 0.5))
            points = self.apron_point(middle + across * wide, height + rise * tall, 0.005 + gape)
            obj = self.builder.add_grid(f"ApronPocket.{index}", points, self.m["belt_leather"], self.coat_weights)
            self.finish_cloth(obj, 0.0040)
            rim = points[-1]
            self.builder.add_tube(f"ApronPocketRim.{index}", rim, [0.0036] * len(rim), self.m["strap"], self.coat_weights, 8, rows=30, reference=(0, 0, 1))
        self.add_handled_tool("Pliers", 0.28, 0.865, 0.100, "steel", pair=True)
        self.add_handled_tool("Hammer", 0.42, 0.865, 0.085, "wood", head=True)
        self.add_handled_tool("Chisel", -0.30, 0.865, 0.080, "wood")
        self.add_handled_tool("Forceps", -0.40, 0.865, 0.105, "steel", pair=True)
        self.add_handled_tool("Driver", -0.50, 0.865, 0.070, "wood")
        for index, across in enumerate((-0.30, -0.15, 0.0, 0.15)):
            base = self.apron_point(np.array(across), np.array(1.315), 0.0080)
            tip = self.apron_point(np.array(across), np.array(1.395 + 0.008 * (index % 2)), 0.0080)
            self.builder.add_tube(f"BibTool.{index}", [base, (base + tip) / 2, tip], [(0.0042, 0.0030), (0.0046, 0.0034), (0.0018, 0.0014)], self.m["steel" if index % 2 else "brass"], ["chest"], 10, rows=10, reference=(1, 0, 0))
        loop = np.array([self.apron_point(np.array(across), np.array(1.348), 0.0125) for across in np.linspace(-0.42, 0.27, 12)])
        self.builder.add_tube("BibLoop", loop, [(0.0095, 0.0022)] * 12, self.m["belt_leather"], ["chest"], 10, rows=48, reference=(0, -1, 0.001))
        spot = self.torso_point(np.array(-1.50), np.array(1.030), 0.030)
        rag = [spot + (0, 0, 0.026), spot + (-0.010, 0, 0), spot + (-0.008, 0.004, -0.110), spot + (0.002, 0.008, -0.235)]
        self.builder.add_tube("OilyRag", rag, [(0.018, 0.008), (0.028, 0.013), (0.046, 0.015), (0.058, 0.010)], self.m["rag"], self.hip_weights, 28, lambda t, a: 0.0075 * np.sin(a * 5 + t * 4) * t, rows=34, reference=(1, 0, 0))

    def add_handled_tool(self, name, across, height, rise, material, pair=False, head=False):
        base = self.apron_point(np.array(across), np.array(height - 0.030), 0.0130)
        top = self.apron_point(np.array(across), np.array(height + 0.010), 0.0150) + np.array([0.0, -0.002, rise - 0.010])
        if pair:
            for side in (1, -1):
                path = [base, base * 0.5 + top * 0.5 + (side * 0.010, 0, 0), top + (side * 0.013, 0, 0)]
                self.builder.add_tube(f"{name}.{side}", path, [0.0036, 0.0048, 0.0042], self.m[material], self.coat_weights, 10, rows=14, reference=(1, 0, 0.2))
        else:
            self.builder.add_tube(f"{name}.Handle", [base, base * 0.5 + top * 0.5, top], [0.0060, 0.0095, 0.0080], self.m[material], self.coat_weights, 14, rows=14, reference=(1, 0, 0.2))
            self.builder.add_tube(f"{name}.Ferrule", [top, top + (0, 0, 0.006)], [0.0090, 0.0080], self.m["brass"], self.coat_weights, 14, rows=3, reference=(1, 0, 0.2))
        if head:
            self.builder.add_tube(f"{name}.Head", [top + (-0.030, 0, 0.010), top + (-0.022, 0, 0.010), top + (0.012, 0, 0.010), top + (0.032, 0, 0.014)], [0.0125, 0.0115, 0.0100, 0.0050], self.m["iron"], self.coat_weights, 14, rows=14, reference=(0, 0, 1))

    def hip_weights(self, points):
        legs = 0.60 * smoothstep(1.00, 0.84, points[:, 2])
        return {"hips": 1 - legs, "thigh.R": legs}


class MasterOduvarBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("MasterOduvar", Path(__file__).resolve().parent)
        self.tool_arm = ToolArm(self.mesh, self.skeleton, SHOULDER_SHIFT, (LENS_HINGE, LENS_AXIS))
        self.followers = self.tool_arm.followers

    def create_materials(self):
        return OduvarMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=SHOULDER_SHIFT)
        skeleton.forearm_twist = 0.5
        return skeleton

    def sculpt(self):
        OduvarHead(self.mesh).build()
        OduvarOutfit(self.mesh, self.tool_arm).build()

    def create_motions(self):
        return smith_motions()


if __name__ == "__main__":
    try:
        MasterOduvarBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
