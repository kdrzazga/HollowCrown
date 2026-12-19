import sys
import traceback
from pathlib import Path

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import SwordsmanBuilder
from common.modelling.faces import Cropped, EggHead, SquareHead
from common.modelling.head import CHIN_HEIGHT, VariedHead
from common.modelling.outfit import Outfit
from common.modelling.sculpting import MaterialLibrary, bump, fractal_noise, monotone_curve, smoothstep, superellipse
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.weapons import ArmingSword


class GuardMaterials(MaterialLibrary):
    def define(self):
        quilt = self.make_quilt_normal()
        return super().define() | {
            "gambeson": self.make("GambesonWool", (0.270, 0.165, 0.048), 0.90, normal=quilt),
            "coif": self.make("CoifLinen", (0.300, 0.255, 0.190), 0.92, normal=quilt),
            "jerkin": self.make_brigandine(),
            "leather": self.make("BrownLeather", (0.070, 0.036, 0.018), 0.48, normal=self.leather_normal),
            "trousers": self.make("GuardTrousers", (0.060, 0.050, 0.040), 0.90, normal=self.cloth_normal),
            "boots": self.make("GuardBoots", (0.036, 0.022, 0.014), 0.50, normal=self.leather_normal),
            "horn": self.make("HornBone", (0.330, 0.240, 0.130), 0.35),
            "badge": self.make_badge(),
        }

    def make_quilt_normal(self):
        ys, xs = np.mgrid[0:256, 0:256] / 256
        channel = np.abs(np.sin(np.pi * xs * 3)) ** 0.45
        pucker = 0.10 * np.sin(2 * np.pi * ys * 10) * (1 - channel)
        return self.normal_from_height("quilt_normal", channel + pucker, 5.0)

    def make_brigandine(self):
        size = 256
        ys, xs = np.mgrid[0:size, 0:size] / size
        radius = np.hypot((xs * 2) % 1 - 0.5, (ys * 2) % 1 - 0.5) / 2
        rivet = smoothstep(0.040, 0.030, radius)[..., None]
        wear = 1 + 0.35 * fractal_noise(xs * 8, ys * 8, 4, 5)[..., None]
        colour = np.array([0.290, 0.200, 0.135]) * wear * (1 - 0.45 * smoothstep(0.060, 0.038, radius)[..., None])
        colour = colour * (1 - rivet) + np.array([0.52, 0.50, 0.46]) * rivet
        dome = np.sqrt(np.clip(1 - (radius / 0.038) ** 2, 0, 1)) * 2.2
        normal = self.normal_from_height("brigandine_normal", dome, 1.2)
        return self.make("BrigandineLeather", (0.07, 0.04, 0.02), 0.50, normal=normal, colour_map=self.save_image("brigandine_colour", colour))

    def make_badge(self):
        size = 256
        ys, xs = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
        ring = np.abs(np.hypot(xs, ys - 0.66) - 0.14) < 0.055
        shank = (np.abs(xs) < 0.070) & (ys > -0.72) & (ys < 0.54)
        stock = (np.abs(ys - 0.34) < 0.060) & (np.abs(xs) < 0.40)
        arms = (np.abs(np.hypot(xs, ys + 0.08) - 0.62) < 0.075) & (ys < -0.16)
        flukes = np.abs(np.abs(xs) - 0.60) + 0.75 * np.abs(ys + 0.14) < 0.17
        mask = (ring | shank | stock | arms | flukes).astype(float)
        mask *= smoothstep(-0.52, -0.30, fractal_noise(xs * 9 + 4, ys * 9, 4, 2))
        pixels = np.concatenate([np.broadcast_to(np.array([0.80, 0.74, 0.60]), (size, size, 3)), mask[..., None]], -1)
        return self.make("AnchorBadge", (1, 1, 1), 0.7, colour_map=self.save_image("anchor_badge", pixels), alpha=True)


class GuardHead(VariedHead):
    def __init__(self, builder, variant):
        super().__init__(builder, variant)
        self.neck_size = (0.0740, 0.060, 0.086)
        self.size = np.array([1.10, 1.05, 1.03])
        self.jowls, self.cheeks = 0.20, 0.0100
        self.double_chin, self.chin_spread = 0.026, 0.10
        self.eye_size = 0.86
        self.nose_width = 0.40

    def hairline(self, azimuth):
        angles = [0, 22, 40, 50, 60, 69, 77, 86, 93, 99, 112, 125, 150, 180]
        heights = [0.1880, 0.1870, 0.1800, 0.1650, 0.1400, 0.1150, 0.0960, 0.0930, 0.1080, 0.1230, 0.1130, 0.0780, 0.0420, 0.0360]
        return monotone_curve(angles, heights, np.degrees(np.abs(azimuth)))

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        out -= 0.0055 * bump(ax - 0.0500, z - 0.0970, 0.0130, 0.0090)
        out += self.cheeks * bump(ax - 0.0420, z - 0.0660, 0.0170, 0.0200)
        out += 0.0022 * bump(ax - 0.0300, z - 0.1010, 0.0120, 0.0035)
        return out - 0.0030 * bump(ax, z - 0.0150, 0.0150, 0.0090)

    def redden(self, tint, x, z, front, strength):
        ax, red = np.abs(x), (0.74, 0.34, 0.27)
        shift_x, shift_z = self.cheek_shift()
        tint(front * strength * bump(ax - 0.046 - shift_x, z - 0.080 - shift_z, 0.016, 0.014), red)
        tint(front * strength * 1.2 * bump(ax, z - 0.079, 0.014, 0.010), red)


class SergeantHead(GuardHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.cheekbone_form, self.cheek_span = (0.0105, 0.0440, 0.0880, 0.0140, 0.0110), 0.0
        self.skin_tone = np.array([0.740, 0.520, 0.425])
        self.ear_tone = np.array([0.69, 0.42, 0.34])
        self.hair_dark, self.hair_range = np.array([0.230, 0.120, 0.055]), np.array([0.210, 0.120, 0.060])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.420, 0.270, 0.190), (0.260, 0.140, 0.075), (0.40, 0.27, 0.20)
        self.stubble = (0.22, 0.34)
        self.iris_tone = np.array([0.20, 0.26, 0.22])
        self.eye_size, self.eye_gap = 0.80, -0.0015
        self.nose_width, self.nose_out, self.nose_drop = 0.62, 0.0020, 0.0020
        self.brow_drop = 0.0035
        self.moustache_length = 0.0125

    def hair_inside(self, azimuth, z):
        return np.minimum(super().hair_inside(azimuth, z), 0.158 - z)

    def relief(self, x, z):
        out = super().relief(x, z) + 0.0045 * bump(np.abs(x), z - 0.0800, 0.0110, 0.0085)
        return out + 0.0030 * bump(np.abs(x), z - 0.1390, 0.0350, 0.0070)

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        self.redden(tint, x, z, front, 0.32)


class VeteranHead(GuardHead):
    def __init__(self, builder):
        super().__init__(builder, "2")
        self.cheekbone_form, self.cheek_span = (0.0140, 0.0530, 0.1010, 0.0100, 0.0060), 0.015
        self.skin_tone = np.array([0.665, 0.480, 0.385])
        self.ear_tone = np.array([0.60, 0.39, 0.31])
        self.hair_dark, self.hair_range = np.array([0.270, 0.260, 0.250]), np.array([0.240, 0.235, 0.225])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.420, 0.350, 0.310), (0.330, 0.310, 0.290), (0.34, 0.31, 0.29)
        self.stubble = (0.50, 0.30)
        self.iris_tone = np.array([0.15, 0.10, 0.05])
        self.jowls, self.cheeks = 0.13, 0.0040
        self.eye_size, self.eye_gap = 0.84, 0.0010
        self.nose_width, self.nose_out, self.nose_drop = 0.22, 0.0060, 0.0065
        self.brow_drop = 0.0060
        self.beard_length = 0.0200
        self.beard_edge = (80, 62)

    def hairline(self, azimuth):
        return super().hairline(azimuth) + 0.034 * smoothstep(58, 25, np.degrees(np.abs(azimuth)))

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z) + 0.0060 * bump(ax, z - 0.1040, 0.0060, 0.0090)
        out += 0.0030 * bump(ax - 0.030, z - 0.1000, 0.0120, 0.0035)
        for crease in (0.152, 0.162, 0.172):
            out -= 0.0012 * np.exp(-0.5 * ((z - crease - 0.002 * np.sin(x * 120)) / 0.0011) ** 2) * smoothstep(0.045, 0.030, ax)
        return out

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        self.redden(tint, x, z, front, 0.15)
        patch = bump(x - 0.030, z - 0.092, 0.0016, 0.0130)
        tint(front * 0.6 * patch, (0.86, 0.66, 0.58))


class RecruitHead(GuardHead):
    def __init__(self, builder):
        super().__init__(builder, "3")
        self.cheekbone_form, self.cheek_span = (0.0095, 0.0490, 0.0940, 0.0170, 0.0110), 0.01
        self.skin_tone = np.array([0.725, 0.545, 0.450])
        self.ear_tone = np.array([0.667, 0.436, 0.342])
        self.hair_dark, self.hair_range = np.array([0.040, 0.033, 0.030]), np.array([0.045, 0.038, 0.034])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.075, 0.055, 0.045), (0.055, 0.042, 0.038), (0.323, 0.243, 0.203)
        self.stubble = (0.03, 0.06)
        self.iris_tone = np.array([0.13, 0.075, 0.035])
        self.jowls, self.cheeks, self.double_chin = 0.15, 0.0120, 0.018
        self.eye_size, self.eye_gap = 1.02, 0.0020
        self.nose_width, self.nose_out, self.nose_drop = 0.60, -0.0060, -0.0030
        self.mouth_width, self.mouth_drop = 0.06, 0.0020
        self.brow_drop = -0.0030

    def relief(self, x, z):
        lips = np.clip(1 - (np.abs(x) / 0.024) ** 2, 0, 1)
        out = super().relief(x, z) + 0.0030 * lips * np.exp(-0.5 * ((z - 0.0475) / 0.0090) ** 2)
        return out - 0.0045 * bump(np.abs(x) - 0.027, z - 0.137, 0.022, 0.006)


class BruiserHead(SquareHead, Cropped, GuardHead):
    def __init__(self, builder):
        super().__init__(builder, "4")
        self.colour((0.700, 0.500, 0.405), (0.170, 0.110, 0.070), (0.170, 0.220, 0.260))
        self.stubble = (0.34, 0.30)
        self.jaw_width, self.chin_width = 0.02, 0.08
        self.hair_volume = 0.45


class QuartermasterHead(EggHead, GuardHead):
    def __init__(self, builder):
        super().__init__(builder, "5")
        self.colour((0.780, 0.585, 0.490), (0.400, 0.250, 0.120), (0.200, 0.300, 0.340))
        self.stubble = (0.04, 0.06)
        self.moustache_length = 0.0060


class Headgear:
    def __init__(self, builder):
        self.builder = builder
        self.head = GuardHead(builder, "0")
        self.centre = np.array([0.0, 0.006, CHIN_HEIGHT])
        self.pivot = np.array([0.0, 0.0, 0.160])
        self.tilt = np.array(Matrix.Rotation(np.radians(-4), 3, "X"))

    def build(self):
        self.head.build_coif("Coif", self.builder.materials["coif"], 2200)
        BruiserHead(self.builder).build_coif("Coif.4", self.builder.materials["coif"], 2200)
        self.build_kettle_hat()

    def place(self, x, y, z):
        return (np.stack([x, y, z * self.head.size[2]], -1) - self.pivot) @ self.tilt.T + self.pivot + self.centre

    def build_kettle_hat(self):
        steel = self.builder.materials["steel"]
        theta = np.linspace(-np.pi, np.pi, 30, endpoint=False)
        profile = [(0.058, 0.1385), (0.061, 0.1410), (0.056, 0.1435), (0.030, 0.1530), (0.008, 0.1620), (0.001, 0.1700), (0.0, 0.1950), (-0.008, 0.2230), (-0.024, 0.2470), (-0.048, 0.2640), (-0.074, 0.2725), (-0.090, 0.2745)]
        rings = []
        for grow, height in profile:
            x, forward = superellipse(theta, 0.107 + grow, 0.124 + grow, 0.124 + grow, 2.0)
            rings.append(self.place(x, -forward, np.full(len(theta), height)))
        obj = self.builder.add_grid("KettleHat", np.stack(rings), steel, ["head"], wrap=True, cap_end=True)
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.003, offset=-1)
        grow, height = np.array(profile[6:]).T
        half = np.stack([np.zeros(len(grow)), 0.124 + grow, height], 1)
        crest = self.place(*np.concatenate([half * (1, -1, 1), half[::-1]]).T)
        self.builder.add_tube("KettleHat.Crest", crest, [(0.0045, 0.0050)] * 12, steel, ["head"], 12, rows=26, reference=(1, 0, 0))
        for index, angle in enumerate(np.linspace(0, 2 * np.pi, 12, endpoint=False) + 0.26):
            x, forward = superellipse(angle, 0.1085, 0.1255, 0.1255, 2.0)
            self.builder.add_stud(f"KettleHat.Rivet.{index}", self.place(x, -forward, np.array(0.181)), (x, -forward, 0), 0.0045, steel, ["head"])
        self.build_chin_strap()

    def build_chin_strap(self):
        across = np.linspace(-1, 1, 25)
        z = 0.163 - 0.168 * np.cos(np.radians(90) * across) ** 0.8
        theta = np.sign(across) * np.interp(np.abs(across), [0, 0.45, 1], [0.0, 1.0, 1.72])
        x, forward = self.head.surface(theta, z)
        grow = 1 + (0.013 + 0.008 * bump(np.abs(across) - 0.75, 0, 0.18, 1)) / np.hypot(x, forward)
        path = self.head.to_world(x * grow, forward * grow, z - 0.010 * np.cos(np.radians(90) * across) ** 4)
        self.builder.add_tube("KettleHat.Strap", path, [(0.0050, 0.0018)] * 25, self.builder.materials["strap"], ["head"], 12, rows=48, reference=(0, 1, 0.02))


class GuardOutfit(Outfit):
    def __init__(self, builder, weapon):
        super().__init__(builder, weapon)
        self.arm_shift = 0.032
        self.leg_bulk = 1.17
        self.horn_offset = np.array([-0.026, 0.020, 0.0])

    def torso_shape(self, theta, z, inflate=0.0):
        keys = [0.90, 0.98, 1.06, 1.14, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.560]
        width = monotone_curve(keys, [0.206, 0.216, 0.230, 0.238, 0.235, 0.225, 0.216, 0.206, 0.172, 0.126, 0.094], z) + inflate
        front = monotone_curve(keys, [0.142, 0.166, 0.216, 0.242, 0.236, 0.200, 0.168, 0.138, 0.108, 0.086, 0.076], z) + inflate
        back = monotone_curve(keys, [0.138, 0.144, 0.134, 0.130, 0.133, 0.140, 0.143, 0.138, 0.122, 0.106, 0.094], z) + inflate
        return superellipse(theta, width, front, back, 2.5)

    def torso_point(self, theta, z, lift=0.0):
        x, forward = self.torso_shape(theta, z, 0.005 + lift)
        facing = smoothstep(0.1, 0.5, np.cos(theta))
        relief = 0.008 * bump(np.abs(x) - 0.078, z - 1.385, 0.048, 0.038)
        relief -= 0.005 * np.exp(-0.5 * ((z - 1.325) / 0.012) ** 2) * smoothstep(0.17, 0.11, np.abs(x))
        return np.stack([x, -(forward + relief * facing), np.broadcast_to(z, x.shape)], -1)

    def build(self):
        self.build_jerkin()
        self.build_collar()
        self.build_skirts()
        self.build_belt()
        self.build_badge()
        self.build_horn()
        self.build_pouch()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            self.build_spaulder(side, label)
            self.build_hand(side, label)
            self.build_leg(side, label)
        self.build_hangers()

    def build_jerkin(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 45), np.r_[np.linspace(0.985, 1.44, 17), np.linspace(1.465, 1.556, 7)])
        uv = np.stack([theta / np.pi * 8, z * 13], -1)
        self.builder.recalculate(self.builder.add_grid("Jerkin", self.torso_point(theta, z), self.m["jerkin"], self.torso_bones, uv))
        strap = [(-0.036, -0.010), (0.036, -0.010), (0.036, 0.010), (-0.036, 0.010)]
        buckle = [(-0.011, -0.014), (0.011, -0.014), (0.011, 0.014), (-0.011, 0.014)]
        for angle in (1.36, -1.36):
            for height in (1.13, 1.24, 1.35):
                spot = self.torso_point(np.array(angle), np.array(height), 0.003)
                normal = self.normal_at(self.torso_point, angle, height)
                self.builder.add_plate(f"SideStrap.{angle}.{height}", strap, 0.006, spot, normal, (0, 0, 1), self.m["strap"], self.torso_bones)
                self.builder.add_plate(f"SideBuckle.{angle}.{height}", buckle, 0.005, spot + normal * 0.005, normal, (0, 0, 1), self.m["steel"], self.torso_bones, hole=[(x * 0.55, y * 0.65) for x, y in buckle])

    def build_collar(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 33), np.linspace(0, 1, 9))
        roll = 0.010 * np.sin(np.pi * rise) ** 0.6
        x, forward = superellipse(theta, 0.114 - 0.018 * rise + roll, 0.092 - 0.008 * rise + roll, 0.114 - 0.010 * rise + roll, 2.1)
        points = np.stack([x, -(forward - 0.010 * (1 - rise)), 1.515 + rise * (0.076 - 0.010 * np.cos(theta))], -1)
        obj = self.builder.add_grid("GambesonCollar", points, self.m["gambeson"], ["chest", "neck"], np.stack([theta / np.pi * 4, rise * 0.8], -1))
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.008, offset=-1)

    def skirt_ring(self, theta, drop, lift):
        spread = drop**0.8
        x, forward = superellipse(theta, 0.216 + lift + 0.056 * spread, 0.166 + lift + 0.050 * spread, 0.149 + lift + 0.046 * spread, 2.4)
        pleats = 1 + 0.022 * drop * np.sin(theta * 10 + 0.5 * np.sin(theta * 3))
        return x * pleats, -forward * pleats

    def build_skirts(self):
        for name, material, length, lift, rows, notch in (("GambesonSkirt", "gambeson", 0.290, 0.0, 9, 0.0), ("JerkinSkirt", "jerkin", 0.135, 0.009, 5, 0.030)):
            theta, part = np.meshgrid(np.linspace(-np.pi, np.pi, 61), np.linspace(0, 1, rows))
            fall = part * (length - notch * np.abs(np.cos(theta * 5)) ** 3)
            x, y = self.skirt_ring(theta, fall / 0.245, lift)
            points = np.stack([x, y, 1.015 - fall], -1)
            obj = self.builder.add_grid(name, points, self.m[material], self.skirt_weights, np.stack([theta / np.pi * 8, points[..., 2] * 13], -1))
            self.builder.recalculate(obj)
            self.face_outward(obj)
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.006, offset=-1)

    def build_belt(self):
        self.add_belt("Belt", 1.020, 0.026, 0.012, 48)
        self.add_buckle("main", 0.0, 1.020, 0.012, 0.036)
        for angle in (-1.05, -0.85, 0.85, 1.05):
            spot = self.torso_point(np.array(angle), np.array(1.020), 0.016)
            self.builder.add_stud(f"BeltStud.{angle}", spot, self.normal_at(self.torso_point, angle, 1.020), 0.0055, self.m["steel"], self.torso_bones)

    def build_badge(self):
        u, v = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 1, 13))
        points = self.torso_point((u - 0.5) * 1.12, 1.205 + 0.200 * v, 0.0025)
        obj = self.builder.add_grid("AnchorBadge", points, self.m["badge"], self.torso_bones, np.stack([u, v], -1))
        if sum((p.normal * p.area for p in obj.data.polygons), Vector()).y > 0:
            obj.data.flip_normals()

    def hip_gear_weights(self, points):
        share = 0.55 * smoothstep(1.0, 0.93, points[:, 2])
        return {"hips": 1 - share, "thigh.R": share}

    def build_horn(self):
        path = np.array([(-0.196, 0.128, 0.950), (-0.214, 0.150, 0.905), (-0.236, 0.150, 0.850), (-0.252, 0.122, 0.800), (-0.258, 0.080, 0.775)]) + self.horn_offset
        self.builder.add_tube("Horn", path, [0.0075, 0.0125, 0.0185, 0.0250, 0.0310], self.m["horn"], self.hip_gear_weights, 20, rows=24)
        end = path[-1]
        along = (end - path[-2]) / np.linalg.norm(end - path[-2])
        self.builder.add_tube("HornRim", [end - along * 0.012, end + along * 0.003], [0.0335, 0.0340], self.m["steel"], self.hip_gear_weights, 20, rows=4)
        self.builder.add_tube("HornMouth", [end + along * 0.001, end + along * 0.0042], [0.0275, 0.0275], self.m["cloth"], self.hip_gear_weights, 20, rows=4)
        belt = self.torso_point(np.array(-2.28), np.array(1.020), 0.018)
        for index, target in enumerate(np.array([(-0.200, 0.135, 0.940), (-0.238, 0.148, 0.842)]) + self.horn_offset):
            middle = (belt + target) / 2 + np.array([-0.012 * index, 0.014, 0.0])
            self.builder.add_tube(f"HornCord.{index}", [belt, middle, target], [0.0035] * 3, self.m["strap"], self.hip_gear_weights, 12, rows=14)

    def build_pouch(self):
        angle = -1.02
        normal = self.normal_at(self.torso_point, angle, 1.020)
        spot = self.torso_point(np.array(angle), np.array(0.955), 0.034)
        corners = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        bag = np.stack([0.046 * np.sign(np.cos(corners)) * np.abs(np.cos(corners)) ** 0.5, 0.048 * np.sign(np.sin(corners)) * np.abs(np.sin(corners)) ** 0.5], 1)
        self.builder.add_plate("Pouch", bag, 0.040, spot, normal, (0, 0, 1), self.m["leather"], ["hips"], bevel=0.008)
        flap = [(0.048, 0.050), (0.048, 0.010), (0.026, -0.012), (-0.026, -0.012), (-0.048, 0.010), (-0.048, 0.050)]
        self.builder.add_plate("PouchFlap", flap, 0.006, spot + normal * 0.022, normal, (0, 0, 1), self.m["strap"], ["hips"])
        self.builder.add_stud("PouchStud", spot + normal * 0.026 - np.array([0, 0, 0.002]), normal, 0.006, self.m["steel"], ["hips"])

    def build_arm(self, side, label):
        bones = self.arm_sets[label]

        def creases(t, angle):
            elbow = np.exp(-0.5 * ((t - 0.56) / 0.10) ** 2)
            return np.sin(t * 60 + 2.2 * np.sin(angle)) * 0.0028 * elbow * (0.4 + 0.6 * smoothstep(-0.6, 0.8, -np.sin(angle)))

        radii = [(0.062, 0.070), (0.070, 0.077), (0.075, 0.080), (0.067, 0.070), (0.060, 0.063), (0.045, 0.047)]
        self.builder.add_tube(f"Sleeve.{label}", self.arm_path(side), radii, self.m["gambeson"], bones, 36, creases, rows=56)
        cuff = np.array([(side * (0.291 + self.arm_shift), 0.012, 1.150), (side * (0.311 + self.arm_shift), -0.005, 1.065), (side * (0.332 + self.arm_shift), -0.026, 0.975)])
        self.builder.add_tube(f"Bracer.{label}", cuff, [(0.0675, 0.0705), (0.0600, 0.0625), (0.0490, 0.0510)], self.m["leather"], bones, 36, rows=10)
        for index, t in enumerate((0.15, 0.82)):
            centre, reach = cuff[0] + (cuff[2] - cuff[0]) * t, (cuff[2] - cuff[0]) * 0.05
            size = (0.0715 - 0.0195 * t, 0.0745 - 0.0205 * t)
            self.builder.add_tube(f"BracerStrap.{label}.{index}", [centre - reach, centre + reach], [size] * 2, self.m["strap"], bones, 36, rows=4)

    def build_spaulder(self, side, label):
        bones = [f"clavicle.{label}", f"upper_arm.{label}"]
        for layer in range(2):
            spread, tilt = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(0, 1, 7))
            centre = np.array([side * (0.208 + layer * 0.020), 0.012, 1.438 - layer * 0.042])
            radius = 0.099 - layer * 0.001
            start, end = 1.95 - layer * 0.30, 0.42 - layer * 0.30
            lift, phi = start + (end - start) * tilt, spread * (1.25 + 0.10 * layer)
            x = centre[0] + side * radius * np.cos(lift) * np.cos(phi)
            y = centre[1] + radius * 1.12 * np.sin(phi) * (0.75 + 0.25 * np.cos(lift))
            z = centre[2] + radius * np.sin(lift) * (0.72 + 0.28 * np.cos(phi)) - 0.006 * np.abs(spread) ** 3
            points = np.stack([x, y, z], -1)
            obj = self.builder.add_grid(f"Spaulder.{label}.{layer}", points, self.m["leather"], bones)
            if sum(p.normal.dot(p.center - Vector(centre)) * p.area for p in obj.data.polygons) < 0:
                obj.data.flip_normals()
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.006, offset=1)
            edge = points[-1][::2]
            self.builder.add_tube(f"SpaulderEdge.{label}.{layer}", edge, [0.0046] * len(edge), self.m["strap"], bones, 12, rows=28, reference=(0, 0, 1))
            for index in (2, 7, 12):
                outward = points[5, index] - centre
                outward /= np.linalg.norm(outward)
                self.builder.add_stud(f"SpaulderStud.{label}.{layer}.{index}", points[5, index] + outward * 0.006, outward, 0.0055, self.m["steel"], bones)


class DockGuardBuilder(SwordsmanBuilder):
    def __init__(self):
        super().__init__("DockGuard", Path(__file__).resolve().parent)
        self.mesh.detail = self.weapon_mesh.detail = 0.5
        self.girth = 0.10
        self.faces = ("1", "2", "3", "4", "5")
        self.separate_groups = ("Scabbard", "Coif.4", "Coif", "KettleHat", *(f"{part}.{face}" for part in ("Head", "Hair") for face in self.faces))

    def create_materials(self):
        return GuardMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        return HumanoidSkeleton(self.name, shoulder_shift=0.032)

    def create_weapon(self):
        return ArmingSword(mouth=(0.272, -0.125, 1.050), direction=(0.080, 0.600, -0.796), flat_hint=(1, 0, 0))

    def sculpt(self):
        for head in (SergeantHead, VeteranHead, RecruitHead, BruiserHead, QuartermasterHead):
            head(self.mesh).build()
        Headgear(self.mesh).build()
        GuardOutfit(self.mesh, self.weapon).build()

    def bake_passes(self):
        return self.swappable_passes(self.faces, ("Coif", "Coif.4", "KettleHat"))


if __name__ == "__main__":
    try:
        DockGuardBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
