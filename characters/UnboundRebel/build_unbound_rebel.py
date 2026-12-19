import sys
import traceback
from pathlib import Path

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import ClubmanBuilder
from common.modelling.head import VariedHead
from common.modelling.outfit import Outfit
from common.modelling.sculpting import MaterialLibrary, bump, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton

PALE_SKIN = np.array([0.690, 0.545, 0.450])


def tear_depth(angle, seed):
    broad = 0.5 + 0.5 * value_noise(np.cos(angle) * 2.5 + 9, np.sin(angle) * 2.5 + 9, seed)
    sharp = np.clip(value_noise(np.cos(angle) * 8 + 20, np.sin(angle) * 8 + 20, seed + 5), 0, 1)
    return np.clip(0.55 * broad + 0.75 * sharp, 0, 1)


class RebelMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "body_skin": self.make("BodySkin", (0.4, 0.25, 0.18), 0.60, colour_map=self.make_cloth_colour("body_skin_colour", PALE_SKIN, 0.07, 3)),
            "tunic": self.make_cloth("TunicLinen", (0.600, 0.545, 0.450), 5),
            "trousers": self.make_cloth("RagTrousers", (0.335, 0.295, 0.245), 11),
            "patch": self.make_cloth("PatchCloth", (0.400, 0.370, 0.350), 17),
            "wraps": self.make_cloth("FootWraps", (0.500, 0.440, 0.355), 23),
            "scarf": self.make_cloth("RustScarf", (0.405, 0.205, 0.135), 29),
            "hood": self.make_cloth("HoodWool", (0.330, 0.290, 0.235), 31),
            "rope": self.make_cloth("HempRope", (0.520, 0.430, 0.295), 37),
            "wood": self.make_wood(),
            "iron": self.make("DarkIron", (0.095, 0.090, 0.085), 0.62, metallic=0.8),
        }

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

    def make_wood(self):
        size = 256
        ys, xs = np.mgrid[0:size, 0:size] / size
        warp = 0.10 * np.sin(2 * np.pi * ys) + 0.05 * np.sin(4 * np.pi * ys + 1)
        grain = np.sin(2 * np.pi * (xs * 9 + warp)) * 0.5 + np.sin(2 * np.pi * (xs * 23 + 2 * warp)) * 0.3
        colour = np.array([0.330, 0.235, 0.155]) * (1 + 0.15 * grain)[..., None]
        normal = self.normal_from_height("wood_normal", grain, 1.6)
        return self.make("ClubWood", (0.1, 0.06, 0.03), 0.80, normal=normal, colour_map=self.save_image("wood_colour", colour))


class GrimePainter:
    def __init__(self):
        self.dirt = np.array([0.23, 0.165, 0.110])

    def paint(self, mesh, fineness, least):
        points = np.array([mesh.matrix_world @ vertex.co for vertex in mesh.data.vertices])
        x, y, z = points.T
        height = z
        x, y, z = points.T * fineness
        blotches = 0.6 * fractal_noise(x * 13 + z * 6, y * 13 - z * 10, 4, 51) + 0.6 * fractal_noise(x * 9 - z * 12 + 5, y * 10 + x * 7 + z * 4, 4, 57)
        amount = (least + (0.95 - least) * smoothstep(-0.06, 0.24, blotches)) * (0.82 + 0.18 * smoothstep(0.95, 0.10, height))
        amount = np.maximum(amount, 0.75 * smoothstep(0.30, 0.02, height))
        amount = np.maximum(amount, 0.60 * bump(height - 0.86, 0 * height, 0.06, 1) * smoothstep(-0.3, 0.3, blotches))
        data = mesh.data.color_attributes["Occlusion"].data
        values = np.empty(len(data) * 4, np.float32)
        data.foreach_get("color", values)
        values = values.reshape(-1, 4)
        values[:, :3] *= 1 - amount[:, None] * (1 - self.dirt)
        data.foreach_set("color", values.ravel())


class RebelHead(VariedHead):
    def __init__(self, builder, variant):
        super().__init__(builder, variant)
        self.neck_size = (0.0500, 0.042, 0.066)
        self.size = np.array([0.955, 0.985, 1.045])
        self.jowls = -0.085
        self.hollow = 0.0060
        self.cheekbone = 0.0030
        self.grime = 0.50
        self.coif_opening, self.coif_lift, self.coif_inset = (66, 0.084, 0.092), 0.0340, 0.016

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z) - self.hollow * bump(ax - 0.0430, z - 0.0600, 0.0130, 0.0170)
        out += self.cheekbone * bump(ax - 0.0510, z - 0.0960, 0.0120, 0.0070)
        out -= 0.0030 * bump(ax - 0.0640, z - 0.1450, 0.0120, 0.0180)
        return out - 0.0022 * bump(ax - 0.0270, z - 0.1020, 0.0110, 0.0040)

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        seed = int(self.variant) * 13
        tint(front * 0.42 * bump(np.abs(x) - 0.028, z - 0.103, 0.014, 0.0065), (0.42, 0.27, 0.25))
        blotches = fractal_noise(azimuth * 2.4 + seed, z * 24, 5, seed)
        streaks = fractal_noise(azimuth * 14, z * 9 + seed, 4, seed + 3)
        tint(self.grime * smoothstep(0.02, 0.34, blotches), (0.235, 0.175, 0.130))
        tint(self.grime * 0.25 * smoothstep(0.05, 0.45, streaks), (0.260, 0.200, 0.150))


class StarvedHead(RebelHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.skin_tone = PALE_SKIN
        self.ear_tone = np.array([0.60, 0.42, 0.34])
        self.hair_dark, self.hair_range = np.array([0.150, 0.110, 0.080]), np.array([0.150, 0.115, 0.080])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.200, 0.145, 0.105), (0.170, 0.120, 0.085), (0.25, 0.18, 0.13)
        self.stubble = (0.45, 0.35)
        self.iris_tone = np.array([0.25, 0.28, 0.24])
        self.hair_volume, self.hair_shag, self.hair_floor = 1.1, 0.0130, -0.060
        self.eye_size, self.eye_gap = 0.97, -0.0010
        self.nose_width, self.nose_out, self.nose_drop = 0.05, 0.0050, 0.0055
        self.brow_drop = 0.0020
        self.beard_length = 0.0130
        self.beard_edge = (84, 66)

    def hairline(self, azimuth):
        angles = [0, 20, 40, 52, 62, 72, 84, 96, 110, 130, 180]
        heights = [0.1860, 0.1840, 0.1760, 0.1500, 0.1150, 0.0760, 0.0350, 0.0050, -0.0250, -0.0450, -0.0500]
        return monotone_curve(angles, heights, np.degrees(np.abs(azimuth))) + 0.010 * value_noise(azimuth * 9, azimuth * 0 + 2, 5) * smoothstep(180, 158, np.degrees(np.abs(azimuth)))

    def relief(self, x, z):
        return super().relief(x, z) + 0.0042 * bump(x, z - 0.1030, 0.0055, 0.0080)


class RunawayHead(RebelHead):
    def __init__(self, builder):
        super().__init__(builder, "2")
        self.skin_tone = np.array([0.755, 0.575, 0.480])
        self.ear_tone = np.array([0.68, 0.46, 0.38])
        self.hair_dark, self.hair_range = np.array([0.330, 0.170, 0.075]), np.array([0.230, 0.135, 0.065])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.390, 0.230, 0.135), (0.380, 0.215, 0.125), (0.42, 0.28, 0.20)
        self.stubble = (0.05, 0.08)
        self.iris_tone = np.array([0.13, 0.24, 0.16])
        self.hair_volume, self.hair_shag = 1.20, 0.0150
        self.size = np.array([0.935, 0.960, 0.985])
        self.jowls = -0.130
        self.eye_size, self.eye_gap = 1.07, 0.0016
        self.nose_width, self.nose_out, self.nose_drop = 0.16, -0.0035, -0.0035
        self.mouth_width, self.mouth_drop = 0.10, -0.0010
        self.brow_drop = -0.0025

    def hairline(self, azimuth):
        angles = [0, 25, 45, 58, 70, 80, 88, 96, 110, 125, 150, 180]
        heights = [0.1600, 0.1620, 0.1560, 0.1320, 0.1020, 0.0880, 0.0980, 0.1220, 0.1080, 0.0680, 0.0300, 0.0200]
        return monotone_curve(angles, heights, np.degrees(np.abs(azimuth))) + 0.009 * value_noise(azimuth * 11, azimuth * 0 + 7, 8) * smoothstep(180, 158, np.degrees(np.abs(azimuth)))

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        freckles = smoothstep(0.48, 0.72, value_noise(x * 420, z * 420, 61)) * bump(np.abs(x) - 0.024, z - 0.090, 0.028, 0.014)
        tint(front * freckles * 0.75, (0.48, 0.27, 0.17))
        super().paint_marks(tint, x, azimuth, z, front, scalp)


class OldHandHead(RebelHead):
    def __init__(self, builder):
        super().__init__(builder, "3")
        self.skin_tone = np.array([0.385, 0.262, 0.195])
        self.ear_tone = np.array([0.34, 0.215, 0.16])
        self.hair_dark, self.hair_range = np.array([0.190, 0.180, 0.170]), np.array([0.160, 0.155, 0.150])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.190, 0.160, 0.145), (0.230, 0.210, 0.195), (0.36, 0.34, 0.32)
        self.stubble = (0.30, 0.55)
        self.iris_tone = np.array([0.12, 0.070, 0.035])
        self.hair_volume = 0.30
        self.size = np.array([0.985, 1.000, 1.020])
        self.jowls, self.hollow = -0.050, 0.0080
        self.eye_size = 0.90
        self.nose_width, self.nose_out, self.nose_drop = 0.42, 0.0015, 0.0010
        self.mouth_width = 0.08
        self.brow_drop = 0.0035
        self.grime = 0.38

    def hairline(self, azimuth):
        return super().hairline(azimuth) + 0.030 * smoothstep(60, 20, np.degrees(np.abs(azimuth)))

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        for crease in (0.150, 0.159, 0.168):
            out -= 0.0013 * np.exp(-0.5 * ((z - crease - 0.002 * np.sin(x * 110)) / 0.0011) ** 2) * smoothstep(0.046, 0.030, ax)
        fold = 0.0185 + (0.078 - z) * 0.50
        return out - 0.0024 * np.exp(-0.5 * ((ax - fold) / 0.0026) ** 2) * smoothstep(0.036, 0.050, z) * smoothstep(0.084, 0.074, z)

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        super().paint_marks(tint, x, azimuth, z, front, scalp)
        scar = np.exp(-0.5 * ((x + 0.036 + (z - 0.11) * 0.35) / 0.0013) ** 2) * smoothstep(0.062, 0.070, z) * smoothstep(0.158, 0.150, z)
        tint(front * scar * 0.85, (0.95, 0.72, 0.64))


class HoodShape(RebelHead):
    def __init__(self, builder):
        super().__init__(builder, "0")
        self.jowls = -0.075

    def drape_coif(self, points):
        x, y, z = np.moveaxis(points, -1, 0)
        peak = smoothstep(1.760, 1.880, z) * smoothstep(-0.02, 0.12, y)
        folds = 0.0040 * np.sin(z * 95 + 2.2 * np.sin(x * 40)) * smoothstep(1.72, 1.60, z)
        loose = 1 + 0.16 * smoothstep(1.64, 1.53, z)
        return np.stack([x * (loose - 0.25 * peak) + np.sign(x) * folds, y * loose + 0.034 * peak, z - 0.012 * peak], -1)


class BandanaShape(RebelHead):
    def __init__(self, builder):
        super().__init__(builder, "0")
        self.jowls = 0.0

    def build(self):
        theta, z = np.meshgrid(self.theta, self.levels)
        x, forward = self.surface(theta, z)
        azimuth = np.arctan2(x, forward)
        edge = monotone_curve([0, 60, 100, 180], [0.1560, 0.1500, 0.1280, 0.1020], np.degrees(np.abs(azimuth)))
        radial = np.stack([x, forward, np.maximum(z - 0.11, 0)], -1)
        radial /= np.linalg.norm(radial, axis=-1, keepdims=True) + 1e-9
        offset = 0.0300 + 0.0022 * np.sin(z * 260 + 2.5 * np.sin(azimuth * 3)) * smoothstep(0.21, 0.16, z) - 0.018 * smoothstep(0.006, 0.0, z - edge)
        points = self.to_world(x + radial[..., 0] * offset, forward + radial[..., 1] * offset, z + radial[..., 2] * offset)
        uv = np.stack([theta * 1.15, z * 13], -1)
        material = self.builder.materials["wraps"]
        obj = self.add_shell("Bandana", points, z > edge - 0.004, material, ["head"], uv)
        self.builder.simplify(obj, 2000)
        knot = np.array([0.0, 0.137, 1.745])
        self.builder.add_tube("Bandana.Knot", [knot + (-0.020, -0.004, 0), knot, knot + (0.020, -0.004, 0)], [0.010, 0.016, 0.010], material, ["head"], 18, rows=14)
        for side, drop in ((1, 0.115), (-1, 0.085)):
            along = np.linspace(0, 1, 9)
            middle = np.stack([side * (0.008 + 0.028 * along), 0.137 + 0.016 * np.sin(along * 2.4), 1.742 - drop * along], -1)
            half = 0.006 + 0.016 * along
            cloth = np.stack([middle + np.stack([half * across, 0.004 * np.sin(across * 3 + along * 5), 0.010 * across * along], -1) for across in (-1, -0.33, 0.33, 1)], 1)
            tail = self.builder.add_grid(f"Bandana.Tail.{side}", cloth, material, ["head"])
            self.builder.apply_modifier(tail, "SOLIDIFY", thickness=0.0025, offset=0)


class RebelOutfit(Outfit):
    def __init__(self, builder):
        super().__init__(builder, None)
        self.arm_shift = -0.016
        self.leg_bulk = 0.84
        self.hand_material = "body_skin"

    def torso_shape(self, theta, z, inflate=0.0):
        keys = [0.80, 0.90, 0.98, 1.06, 1.14, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.560, 1.590]
        width = monotone_curve(keys, [0.143, 0.150, 0.145, 0.128, 0.119, 0.124, 0.142, 0.155, 0.153, 0.132, 0.086, 0.048, 0.038], z) + inflate
        front = monotone_curve(keys, [0.088, 0.093, 0.089, 0.080, 0.075, 0.078, 0.088, 0.094, 0.088, 0.073, 0.054, 0.036, 0.028], z) + inflate
        back = monotone_curve(keys, [0.100, 0.107, 0.100, 0.085, 0.080, 0.086, 0.101, 0.110, 0.109, 0.098, 0.084, 0.066, 0.056], z) + inflate
        return superellipse(theta, width, front, back, 2.4)

    def torso_point(self, theta, z, lift=0.0):
        x, forward = self.torso_shape(theta, z, lift)
        return np.stack([x, -forward, np.broadcast_to(z, x.shape)], -1)

    def build(self):
        self.build_chest()
        self.build_tunic()
        self.build_skirt()
        self.build_seat()
        self.build_rope_belt()
        self.build_scarf()
        self.build_patch("chest", 0.62, 1.185, 0.042, 0.048)
        self.build_patch("back", 2.75, 1.290, 0.055, 0.042)
        for side, label, sleeve_end in ((1, "L", 0.82), (-1, "R", 0.60)):
            self.build_arm(side, label, sleeve_end)
            self.build_hand(side, label)
            self.build_leg(side, label)
        self.build_shackle()
        self.build_wrist_rag()

    def build_knuckles(self, side, bone, places):
        return

    def build_chest(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 41), np.linspace(1.06, 1.588, 26))
        points = self.torso_point(theta, z, -0.004)
        ax, front = np.abs(points[..., 0]), smoothstep(0.2, 0.7, np.cos(theta))
        collar = 0.0065 * np.exp(-0.5 * ((z - 1.492 - 0.10 * ax) / 0.0070) ** 2) * smoothstep(0.012, 0.035, ax)
        ribs = 0.0030 * np.sin((z + 0.35 * ax) * 2 * np.pi / 0.034) * smoothstep(1.41, 1.36, z) * smoothstep(0.02, 0.05, ax)
        sternum = -0.0050 * np.exp(-0.5 * (ax / 0.012) ** 2) * smoothstep(1.49, 1.45, z)
        points[..., 1] -= front * (collar + ribs + sternum)
        obj = self.builder.add_grid("Chest", points, self.m["body_skin"], ["spine", "chest", "neck"])
        self.builder.recalculate(obj)
        self.face_outward(obj)

    def finish_cloth(self, obj, thickness=0.0030):
        self.builder.weld(obj)
        self.builder.recalculate(obj)
        self.face_outward(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=thickness, offset=-1)

    def cut_holes(self, obj, theta, z, holes):
        points = np.array([vertex.co for vertex in obj.data.vertices])
        keep, rims = np.ones(theta.size, bool), []
        for angle, height, radius in holes:
            around = np.arctan2(z - height, (theta - angle) * 0.14)
            ragged = radius * (1 + 0.35 * value_noise(np.cos(around) * 2 + 3, np.sin(around) * 2 + 3, int(height * 100)))
            inside = (np.hypot((theta - angle) * 0.14, (z - height) * 0.75) < ragged).ravel()
            keep &= ~inside
            rims.append((points[inside].mean(0), radius * 2.6))
        self.builder.keep_vertices(obj, keep)
        edit = bmesh.new()
        edit.from_mesh(obj.data)
        edges = [edge for edge in edit.edges if edge.is_boundary and any(np.linalg.norm(np.array(edge.verts[0].co) - centre) < reach for centre, reach in rims)]
        rim = {vertex for edge in edges for vertex in edge.verts}
        for _ in range(3):
            moved = {}
            for vertex in rim:
                around = [edge.other_vert(vertex).co for edge in vertex.link_edges if edge.is_boundary]
                moved[vertex] = vertex.co * 0.4 + sum(around, Vector()) * (0.6 / len(around))
            for vertex, place in moved.items():
                vertex.co = place
        edit.to_mesh(obj.data)
        edit.free()

    def build_tunic(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 65), np.linspace(0, 1, 27))
        notch = 0.150 * np.exp(-((theta / 0.24) ** 2)) + 0.016 * tear_depth(theta, 3)
        z = 1.002 + (1.542 - notch - 1.002) * rise
        folds = np.sin(theta * 7 + 1.8 * np.sin(z * 17) + 0.8) * smoothstep(1.46, 1.10, z) + 0.6 * np.sin(z * 52 + 3 * np.sin(theta * 2)) * smoothstep(1.24, 1.08, z)
        billow = 0.0120 * bump(z - 1.085, 0 * z, 0.045, 1)
        points = self.torso_point(theta, z, 0.0100 + billow + 0.0036 * folds)
        uv = np.stack([theta / np.pi * 6, z * 13], -1)
        obj = self.builder.add_grid("Tunic", points, self.m["tunic"], self.torso_bones, uv)
        self.cut_holes(obj, theta, z, ((-0.50, 1.150, 0.024), (0.50, 1.345, 0.015), (2.25, 1.210, 0.024), (-2.70, 1.400, 0.018)))
        self.finish_cloth(obj)

    def skirt_ring(self, theta, fall, lift):
        spread = np.clip(fall / 0.24, 0, None) ** 0.8
        x, forward = superellipse(theta, 0.157 + lift + 0.040 * spread, 0.100 + lift + 0.054 * spread, 0.110 + lift + 0.046 * spread, 2.3)
        pleats = 1 + 0.045 * spread * np.sin(theta * 9 + 0.9 * np.sin(theta * 2))
        return x * pleats, -forward * pleats

    def build_skirt(self):
        theta, part = np.meshgrid(np.linspace(-np.pi, np.pi, 89), np.linspace(0, 1, 11))
        fall = part * (0.262 - 0.105 * tear_depth(theta, 14) - 0.020 * np.abs(((theta / np.pi * 11) % 2) - 1))
        x, y = self.skirt_ring(theta, fall, 0.006)
        z = 1.018 - fall
        obj = self.builder.add_grid("TunicSkirt", np.stack([x, y, z], -1), self.m["tunic"], self.skirt_weights, np.stack([theta / np.pi * 6, z * 13], -1))
        self.cut_holes(obj, theta, z, ((1.10, 0.895, 0.016), (-2.20, 0.915, 0.019)))
        self.finish_cloth(obj)

    def build_seat(self):
        theta = np.linspace(-np.pi, np.pi, 32, endpoint=False)
        rings = []
        for z, shrink in ((1.015, 1.0), (0.960, 1.0), (0.900, 0.97), (0.868, 0.84), (0.850, 0.50)):
            x, forward = self.torso_shape(theta, np.full(32, z), -0.001)
            rings.append(np.stack([x * shrink, -forward * shrink, np.full(32, z)], -1))
        self.builder.recalculate(self.builder.add_grid("TrousersSeat", np.stack(rings), self.m["trousers"], self.skirt_weights, wrap=True, cap_end=True))

    def build_rope_belt(self):
        def twist(t, angle):
            return 0.0020 * np.cos(2 * angle - t * 2 * np.pi * 24)

        for index, (height, lift) in enumerate(((1.022, 0.0165), (1.003, 0.0190))):
            theta = np.linspace(-np.pi, np.pi, 41)
            path = self.torso_point(theta, np.full(41, height) + 0.004 * np.sin(theta * 2 + index), lift)
            self.builder.add_tube(f"RopeBelt.{index}", path, [0.0092] * 41, self.m["rope"], ["hips"], 14, twist, rows=150, reference=(0, 0, 1))
        knot = self.torso_point(np.array(0.42), np.array(1.012), 0.030)
        self.builder.add_tube("RopeKnot", [knot + (-0.020, 0.002, 0.008), knot, knot + (0.020, 0.004, -0.008)], [0.012, 0.0185, 0.012], self.m["rope"], ["hips"], 18, rows=14, reference=(0, 0, 1))
        for index, (aside, length) in enumerate(((-0.10, 0.195), (0.12, 0.140))):
            fall = np.linspace(0, length, 7)
            x, y = self.skirt_ring(0.42 + aside * fall / length, fall, 0.022)
            path = np.stack([x, y, 1.005 - fall], -1)
            path[0] = knot
            self.builder.add_tube(f"RopeEnd.{index}", path, [0.0085] * 5 + [0.0100, 0.0140], self.m["rope"], self.skirt_weights, 14, lambda t, angle: 0.0016 * np.cos(2 * angle - t * 2 * np.pi * 5), rows=44)

    def build_scarf(self):
        theta = np.linspace(-np.pi, np.pi, 37)
        x, forward = superellipse(theta, 0.068, 0.062, 0.082, 2.0)
        path = np.stack([x, 0.012 - forward, 1.556 - 0.018 * np.cos(theta) + 0.006 * np.sin(theta * 2)], -1)

        def folds(t, angle):
            return 0.0042 * np.sin(angle * 3 + 2.5 * np.sin(t * 2 * np.pi * 3)) + 0.0030 * np.sin(t * 2 * np.pi * 9 + angle)

        self.builder.add_tube("Scarf", path, [(0.0290, 0.0200)] * 37, self.m["scarf"], ["chest", "neck"], 32, folds, rows=110, reference=(0, 0, 1))
        across, fall = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(0, 1, 17))
        length = 0.150 * (1 - 0.55 * np.abs(across) ** 1.3) - 0.022 * np.clip(value_noise(across * 6 + 4, across * 0, 9), 0, 1)
        z = 1.530 - fall * length
        angle = -0.30 + across * (0.46 - 0.22 * fall)
        points = self.torso_point(angle, z, 0.027 + 0.0045 * np.sin(across * 7 + fall * 2) - 0.004 * fall)
        self.finish_cloth(self.builder.add_grid("ScarfDrape", points, self.m["scarf"], ["chest"]), 0.0025)

    def build_patch(self, label, angle, height, half_wide, half_high):
        u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 9))
        turn = half_wide / 0.14

        def place(across, up, lift):
            z = height + up * half_high + across * 0.006
            theta = angle + across * turn
            folds = np.sin(theta * 7 + 1.8 * np.sin(z * 17) + 0.8) * smoothstep(1.46, 1.10, z) + 0.6 * np.sin(z * 52 + 3 * np.sin(theta * 2)) * smoothstep(1.24, 1.08, z)
            return self.torso_point(theta, z, 0.0100 + 0.0120 * bump(z - 1.085, 0 * z, 0.045, 1) + 0.0036 * folds + lift)

        self.finish_cloth(self.builder.add_grid(f"Patch.{label}", place(u, v, 0.0035), self.m["patch"], self.torso_bones), 0.0030)
        for index in range(14):
            along, edge = -0.8 + 1.6 * (index % 4) / 3, (1 if index % 8 < 4 else -1)
            start, end = ((along, edge * 0.84), (along + 0.06, edge * 1.16)) if index < 8 else ((edge * 0.84, along), (edge * 1.16, along + 0.06))
            path = [place(np.array(a), np.array(b), 0.0055) for a, b in (start, end)]
            self.builder.add_tube(f"Stitch.{label}.{index}", path, [0.0016] * 2, self.m["rope"], self.torso_bones, 10, rows=4, reference=(0.3, 0.2, 1))

    def add_ragged_tube(self, name, path, radii, material, bones, tatter, seed, segments=26, rows=16, displace=None):
        points = self.builder.tube_points(path, radii, segments, displace, rows)
        ends = (1 - tatter * tear_depth(np.linspace(0, 2 * np.pi, segments, endpoint=False), seed)) * (rows - 1)
        at = np.linspace(0, 1, rows)[:, None] * ends[None, :]
        low = np.minimum(at.astype(int), rows - 2)
        share = (at - low)[..., None]
        columns = np.arange(segments)[None, :]
        points = points[low, columns] * (1 - share) + points[low + 1, columns] * share
        obj = self.builder.add_grid(name, points, material, bones, wrap=True)
        self.builder.recalculate(obj)
        centres = points.mean(1)
        score = sum(polygon.normal.dot(polygon.center - Vector(centres[polygon.index // segments])) for polygon in obj.data.polygons)
        if score < 0:
            obj.data.flip_normals()
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0030, offset=-1)

    def build_arm(self, side, label, sleeve_end):
        bones = [f"upper_arm.{label}", f"forearm.{label}"]
        path = self.arm_path(side)
        joint = np.array([side * (0.19 + self.arm_shift), 0.010, 1.485])
        path[0] = joint - np.array([0, 0, 0.004])
        path[1] += (0, 0, -0.006)
        skin = [(0.030, 0.038), (0.043, 0.048), (0.038, 0.042), (0.031, 0.034), (0.0320, 0.0340), (0.0245, 0.0295)]
        self.builder.add_tube(f"ArmSkin.{label}", path, skin, self.m["body_skin"], bones, 36, rows=44)

        def creases(t, angle):
            return 0.0040 * np.sin(t * 34 + 2.4 * np.sin(angle + side)) * smoothstep(0.15, 0.5, t) + 0.0030 * np.sin(angle * 5 + t * 9)

        radii = np.array([(0.034, 0.042), (0.050, 0.056), (0.053, 0.058), (0.050, 0.054), (0.050, 0.053), (0.049, 0.051)])
        keys = np.linspace(0, 1, 6)
        at = np.linspace(0, sleeve_end, 6)
        cut_path = np.stack([monotone_curve(keys, path[:, axis], at) for axis in range(3)], 1)
        dome = [joint + np.array([side * lean, 0, rise]) for lean, rise in ((-0.012, 0.038), (-0.009, 0.033), (-0.005, 0.020), (0.0, 0.0))]
        cut_path = np.concatenate([dome, cut_path[1:]])
        cut_radii = np.stack([monotone_curve(keys, radii[:, axis], at) for axis in range(2)], 1)
        cut_radii = np.concatenate([[(0.0008, 0.0008), (0.022, 0.026), (0.041, 0.047), (0.050, 0.056)], cut_radii[1:]])
        self.add_ragged_tube(f"Sleeve.{label}", cut_path, cut_radii, self.m["tunic"], bones, 0.30, 21 + side, displace=creases)

    def build_wrist_rag(self):
        shift = self.arm_shift
        path = [(-(0.306 + shift), 0.001, 1.092), (-(0.318 + shift), -0.010, 1.040), (-(0.330 + shift), -0.022, 0.990)]
        wound = lambda t, angle: 0.0024 * np.abs(np.sin(t * 13 + angle * 0.5))
        self.add_ragged_tube("WristRag", path, [(0.0385, 0.0405), (0.0355, 0.0385), (0.0310, 0.0360)], self.m["wraps"], ["forearm.R"], 0.16, 33, segments=24, rows=20, displace=wound)

    def build_shackle(self):
        centre = np.array([0.3235 + self.arm_shift, -0.018, 1.004])
        along = np.array([0.060, -0.052, -0.250])
        along /= np.linalg.norm(along)
        iron, bones = self.m["iron"], ["forearm.L"]
        self.builder.add_tube("Shackle", [centre - along * 0.015, centre + along * 0.015], [(0.0385, 0.0420)] * 2, iron, bones, 36, rows=6)
        for sign in (-1, 1):
            self.builder.add_tube(f"ShackleRim.{sign}", [centre + along * (sign * 0.015 - 0.003), centre + along * (sign * 0.015 + 0.003)], [(0.0415, 0.0450)] * 2, iron, bones, 36, rows=4)
        hinge = centre + np.array([0.004, 0.048, -0.004])
        turns = np.linspace(0, 2 * np.pi, 15)
        for index in range(4):
            middle = hinge + np.array([0.0, 0.003 * index, -0.024 * index])
            wide, tall = np.cos(turns) * 0.0090, np.sin(turns) * 0.0160
            if index == 3:
                keep = slice(2, 12)
                wide, tall = wide[keep], tall[keep]
            flat = np.zeros_like(wide)
            path = middle + (np.stack([wide, flat, tall], 1) if index % 2 else np.stack([flat, wide, tall], 1))
            self.builder.add_tube(f"ChainLink.{index}", path, [0.0036] * len(path), iron, bones, 12, rows=30, reference=(0, 1, 0) if index % 2 else (1, 0, 0))

    def build_leg(self, side, label):
        bones = ["hips", f"thigh.{label}", f"shin.{label}"]
        lower = [f"shin.{label}", f"foot.{label}"]
        calf = [(side * 0.115, -0.005, 0.520), (side * 0.118, 0.006, 0.400), (side * 0.124, 0.018, 0.270), (side * 0.130, 0.025, 0.130), (side * 0.131, 0.022, 0.060)]
        self.builder.add_tube(f"ShinSkin.{label}", calf, [(0.044, 0.048), (0.042, 0.051), (0.034, 0.039), (0.027, 0.032), (0.029, 0.036)], self.m["body_skin"], bones, 32, rows=34)

        def wrinkles(t, angle):
            knee = np.exp(-0.5 * ((t - 0.66) / 0.13) ** 2)
            return 0.0048 * np.sin(t * 40 + 2.6 * np.sin(angle)) * knee + 0.0040 * np.sin(angle * 4 + t * 8 + side) + 0.008 * fractal_noise(np.cos(angle) * 2 + 3, t * 9 + np.sin(angle) * 2, 3, 70 + side)

        hem = 0.235 if side > 0 else 0.375
        keys = np.array([0.965, 0.880, 0.720, 0.530, 0.420, 0.300, 0.200])
        depth = np.linspace(0.965, hem, 7)
        xs = monotone_curve(-keys, [0.074, 0.088, 0.101, 0.114, 0.118, 0.123, 0.127], -depth)
        ys = monotone_curve(-keys, [0.004, 0.000, -0.004, -0.004, 0.005, 0.016, 0.022], -depth)
        wide = monotone_curve(-keys, [0.088, 0.092, 0.082, 0.068, 0.068, 0.067, 0.066], -depth)
        path = np.stack([side * xs, ys, depth], 1)
        self.add_ragged_tube(f"Trousers.{label}", path, self.bulk(np.stack([wide, wide * 1.10], 1)), self.m["trousers"], bones, 0.20, 40 + side, segments=30, rows=28, displace=wrinkles)
        self.build_foot(side, label, lower)
        if side < 0:
            self.build_knee_patch(side, bones)

    def build_knee_patch(self, side, bones):
        across, up = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 9))
        angle, z = across * 0.72 + 0.1, 0.565 + up * 0.060 + across * 0.008
        x = side * 0.111 + 0.0665 * np.sin(angle)
        y = -0.004 - (0.0735 + 0.0020 * np.sin(up * 4)) * np.cos(angle)
        self.finish_cloth(self.builder.add_grid("KneePatch", np.stack([x, y, z], -1), self.m["patch"], bones), 0.0035)

    def build_foot(self, side, label, bones):
        wraps = self.m["wraps"]

        def layers(t, angle):
            return 0.0030 * np.abs(np.sin(t * 15 + 0.6 * np.sin(angle)))

        shaft = self.builder.add_tube("shaft", [(side * 0.127, 0.022, 0.215), (side * 0.130, 0.025, 0.130), (side * 0.131, 0.020, 0.050)], [(0.0400, 0.0450), (0.0370, 0.0430), (0.0400, 0.0540)], wraps, bones, 40, layers, rows=60)
        foot = self.add_foot(side, wraps, bones)
        self.fuse(f"FootWrap.{label}", [shaft, foot], wraps, bones, 0.005, 3)
        self.build_sole(side, label, bones)
        for index, (height, tilt, wide, deep) in enumerate(((0.190, 0.10, 0.0430, 0.0480), (0.158, -0.14, 0.0415, 0.0470), (0.124, 0.12, 0.0405, 0.0465))):
            centre = np.array([side * float(np.interp(height, [0.05, 0.13, 0.215], [0.131, 0.130, 0.127])), 0.023, height])
            lean = np.array([tilt, tilt * 0.6, 1.0]) * 0.0055
            self.builder.add_tube(f"AnkleCord.{label}.{index}", [centre - lean, centre + lean], [(wide, deep)] * 2, self.m["rope"], bones, 32, rows=4)
        for index, (y, wide, high, middle) in enumerate(((-0.030, 0.0470, 0.0475, 0.052), (-0.085, 0.0510, 0.0400, 0.046))):
            centre = np.array([side * (0.134 + 0.10 * abs(y) * 0.6), y, middle])
            lean = np.array([0.0012 * (-1) ** index, 0.0055, 0.0020])
            self.builder.add_tube(f"FootCord.{label}.{index}", [centre - lean, centre + lean], [(wide, high)] * 2, self.m["rope"], bones, 32, rows=4, reference=(0, 0, 1))


class UnboundRebelBuilder(ClubmanBuilder):
    def __init__(self):
        super().__init__("UnboundRebel", Path(__file__).resolve().parent)
        self.mesh.detail = self.weapon_mesh.detail = 0.5
        self.faces = ("1", "2", "3")
        self.separate_groups = ("Hood", "Bandana", *(f"{part}.{face}" for part in ("Head", "Hair") for face in self.faces))

    def create_materials(self):
        return RebelMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=-0.016)
        skeleton.forearm_twist = 0.5
        return skeleton

    def sculpt(self):
        for head in (StarvedHead, RunawayHead, OldHandHead):
            head(self.mesh).build()
        HoodShape(self.mesh).build_coif("Hood", self.materials["hood"], 2400)
        BandanaShape(self.mesh).build()
        RebelOutfit(self.mesh).build()

    def bake_passes(self):
        return self.swappable_passes(self.faces, ("Hood", "Bandana"))

    def weather(self):
        grime = GrimePainter()
        for mesh in self.meshes:
            if not mesh.name.startswith((f"{self.name}_Head", f"{self.name}_Hair")):
                grime.paint(mesh, *((2.1, 0.34) if "Skin" in mesh.name else (1.0, 0.20)))


if __name__ == "__main__":
    try:
        UnboundRebelBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
