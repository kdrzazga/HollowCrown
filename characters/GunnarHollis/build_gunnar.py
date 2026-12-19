import sys
import traceback
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import HumanoidBuilder
from common.modelling.head import VariedHead
from common.modelling.heavyplay import heavy_motions
from common.modelling.outfit import Outfit
from common.modelling.sculpting import MaterialLibrary, bump, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton
from GunnarHollis.iron_arm import IRON_ELBOW, IRON_KNUCKLE, IRON_SHOULDER, IRON_WRIST, IronArm, unit

SHOULDER_SHIFT = 0.052


class GunnarMaterials(MaterialLibrary):
    def define(self):
        hammered = self.make_hammered_normal()
        return super().define() | {
            "iron": self.make("BlackIron", (0.098, 0.097, 0.102), 0.50, metallic=0.80, normal=hammered),
            "iron_edge": self.make("RubbedIron", (0.270, 0.262, 0.252), 0.42, metallic=0.95, normal=hammered),
            "oxblood": self.make_cloth("OxbloodWool", (0.300, 0.062, 0.055), 11),
            "oxblood_leather": self.make("OxbloodLeather", (0.135, 0.018, 0.016), 0.46, normal=self.leather_normal),
            "trousers": self.make_cloth("SootTrousers", (0.130, 0.115, 0.110), 23),
            "boots": self.make("HobnailBoots", (0.032, 0.024, 0.020), 0.52, normal=self.leather_normal),
            "ember": self.make("EmberCoil", (0.400, 0.070, 0.015), 0.80, emission=(1.000, 0.230, 0.030)),
            "soot": self.make("SootedHollow", (0.012, 0.011, 0.011), 0.95),
        }

    def make_hammered_normal(self):
        ys, xs = np.mgrid[0:256, 0:256] / 256
        rng = np.random.default_rng(5)
        height = np.zeros((256, 256))
        for x, y, size in zip(rng.random(130), rng.random(130), rng.uniform(0.030, 0.062, 130)):
            distance = np.hypot((xs - x + 0.5) % 1 - 0.5, (ys - y + 0.5) % 1 - 0.5)
            height -= 0.5 * np.clip(1 - (distance / size) ** 2, 0, 1)
        return self.normal_from_height("hammered_normal", height, 0.85)


class GunnarHead(VariedHead):
    def __init__(self, builder):
        super().__init__(builder, "")
        self.texture_size = 2048
        self.skin_tone = np.array([0.700, 0.470, 0.385])
        self.ear_tone = np.array([0.66, 0.41, 0.33])
        self.hair_dark, self.hair_range = np.array([0.085, 0.060, 0.050]), np.array([0.170, 0.135, 0.120])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.600, 0.400, 0.330), (0.150, 0.105, 0.085), (0.270, 0.195, 0.165)
        self.stubble = (0.30, 0.34)
        self.bald = True
        self.iris_tone = np.array([0.30, 0.22, 0.10])
        self.neck_size = (0.0860, 0.068, 0.098)
        self.size = np.array([1.075, 1.065, 0.985])
        self.jowls, self.cheeks = 0.175, 0.004
        self.double_chin, self.chin_spread = 0.010, 0.10
        self.eye_size, self.eye_gap = 0.80, -0.0008
        self.nose_width, self.nose_out, self.nose_drop = 0.46, 0.0010, 0.0015
        self.mouth_width, self.mouth_drop = 0.16, 0.0010
        self.brow_drop = 0.0062
        self.beard_length = 0.0190
        self.beard_edge = (98, 88)
        self.budgets |= {"Head": 11000, "Beard": 2600, "Ear": 700, "Eye": 500}

    def hair_inside(self, azimuth, z):
        return np.full(np.broadcast(azimuth, z).shape, -0.030)

    def beard_cover(self, azimuth, ax, z):
        turn = np.degrees(np.abs(azimuth))
        upper = monotone_curve([0, 18, 34, 55, 75, 88, 100], [0.0270, 0.0270, 0.0480, 0.0660, 0.0860, 0.1060, 0.1080], turn)
        jaw = 0.050 * smoothstep(22, 99, turn)
        ragged = 0.0016 * value_noise(azimuth * 60, z * 30, 4)
        return smoothstep(0.0030, -0.0050, z - upper + ragged) * smoothstep(jaw - 0.034, jaw - 0.012, z) * smoothstep(*self.beard_edge, turn)

    def break_nose(self, x, z):
        return x - 0.0046 * np.exp(-0.5 * ((z - 0.0930) / 0.0130) ** 2)

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(self.break_nose(x, z), z)
        out += 0.0085 * bump(ax, z - 0.1375, 0.0420, 0.0078)
        out += 0.0052 * bump(x - 0.0035, z - 0.1010, 0.0062, 0.0068)
        out += 0.0048 * bump(ax - 0.0470, z - 0.0930, 0.0130, 0.0090)
        out += 0.0040 * bump(ax, z - 0.0130, 0.0280, 0.0110)
        out -= 0.0022 * np.exp(-0.5 * ((ax - 0.0225 - (0.074 - z) * 0.40) / 0.0030) ** 2) * smoothstep(0.040, 0.052, z) * smoothstep(0.084, 0.074, z)
        for crease in (0.1550, 0.1660):
            out -= 0.0012 * np.exp(-0.5 * ((z - crease - 0.0022 * np.sin(x * 95)) / 0.0012) ** 2) * smoothstep(0.048, 0.032, ax)
        return out - 0.0016 * self.scar(x, z)

    def scar(self, x, z):
        path = 0.0180 + 0.46 * (z - 0.0460)
        return np.exp(-0.5 * ((x - path) / 0.0012) ** 2) * smoothstep(0.0440, 0.0490, z) * smoothstep(0.1080, 0.1010, z)

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        ax = np.abs(x)
        shaved = smoothstep(0, 0.010, z - super().hairline(azimuth))
        tint(shaved * (0.20 + 0.16 * smoothstep(0.1, 0.4, value_noise(azimuth * 230, z * 2300, 8))), (0.300, 0.225, 0.200))
        tint(front * 0.34 * bump(ax - 0.044, z - 0.0820, 0.0170, 0.0140), (0.700, 0.300, 0.240))
        tint(front * 0.42 * bump(ax, z - 0.0800, 0.0150, 0.0110), (0.680, 0.290, 0.235))
        tint(front * 0.75 * self.scar(x, z), (0.860, 0.640, 0.570))
        tint(front * 0.30 * bump(ax - 0.030, z - 0.1035, 0.0140, 0.0060), (0.420, 0.250, 0.220))
        tint(0.24 * smoothstep(0.05, 0.40, fractal_noise(azimuth * 5, z * 42, 4, 37)), (0.560, 0.330, 0.260))
        burn = smoothstep(0.02, 0.28, fractal_noise(azimuth * 9, z * 80, 4, 51) + 0.25) * smoothstep(0.018, -0.012, z) * smoothstep(0.0, 0.03, -x)
        tint(0.55 * burn, (0.760, 0.400, 0.330))

    def build(self):
        super().build()
        self.build_skull_plate()

    def build_skull_plate(self):
        iron, edge = self.builder.materials["iron"], self.builder.materials["iron_edge"]
        theta, z = np.meshgrid(self.theta, self.levels)
        x, forward = self.surface(theta, z)
        azimuth = np.degrees(np.arctan2(x, forward))
        lower = monotone_curve([-180, -150, -110, -84, -60, -40, -20], [0.075, 0.085, 0.140, 0.146, 0.1500, 0.1620, 0.1900], azimuth)
        inside = np.minimum(z - lower, np.minimum((-18 - azimuth) * 0.0012, 0.2260 - z))
        radial = np.stack([x, forward, np.maximum(z - 0.11, 0)], -1)
        radial /= np.linalg.norm(radial, axis=-1, keepdims=True) + 1e-9
        lift = -0.004 + 0.0095 * smoothstep(-0.0025, 0.0020, inside) + 0.0016 * np.exp(-0.5 * ((inside - 0.0045) / 0.0022) ** 2)
        points = self.to_world(x + radial[..., 0] * lift, forward + radial[..., 1] * lift, z + radial[..., 2] * lift)
        obj = self.add_shell("SkullPlate", points, inside > -0.004, iron, ["head"], np.stack([theta * 1.1, z * 11], -1))
        self.builder.simplify(obj, 2600)
        for index, (angle, height) in enumerate(((-28, 0.1800), (-52, 0.1680), (-78, 0.1600), (-104, 0.1570), (-128, 0.1260), (-152, 0.0960), (-172, 0.0900), (-40, 0.2080), (-95, 0.2100), (-150, 0.2050))):
            spot_x, spot_forward = self.surface(np.radians(np.array(float(angle))), np.array(height))
            direction = unit([spot_x, spot_forward, max(height - 0.11, 0)])
            spot = self.to_world(spot_x + direction[0] * 0.0060, spot_forward + direction[1] * 0.0060, height + direction[2] * 0.0060)
            self.builder.add_stud(f"SkullBolt.{index}", spot, (direction[0], -direction[1], direction[2]), 0.0052, edge, ["head"])


class GunnarOutfit(Outfit):
    def __init__(self, builder, skeleton):
        super().__init__(builder, None)
        self.arm_shift = SHOULDER_SHIFT
        self.leg_bulk = 1.26
        self.iron_arm = IronArm(builder, skeleton)

    def torso_shape(self, theta, z, inflate=0.0):
        keys = [0.90, 0.98, 1.06, 1.14, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.565]
        width = monotone_curve(keys, [0.212, 0.216, 0.218, 0.222, 0.234, 0.252, 0.262, 0.256, 0.222, 0.172, 0.124], z) + inflate
        front = monotone_curve(keys, [0.146, 0.160, 0.176, 0.184, 0.192, 0.204, 0.200, 0.170, 0.134, 0.106, 0.090], z) + inflate
        back = monotone_curve(keys, [0.140, 0.146, 0.142, 0.144, 0.158, 0.180, 0.194, 0.196, 0.180, 0.152, 0.124], z) + inflate
        return superellipse(theta, width, front, back, 2.55)

    def torso_point(self, theta, z, lift=0.0):
        x, forward = self.torso_shape(theta, z, 0.004 + lift)
        return np.stack([x, -forward, np.broadcast_to(z, x.shape)], -1)

    def plate_point(self, theta, z, lift=0.0):
        points = self.torso_point(theta, z, 0.016 + lift)
        ax, facing = np.abs(points[..., 0]), smoothstep(0.1, 0.5, np.cos(theta))
        keel = 0.016 * np.exp(-((ax / 0.060) ** 2)) * smoothstep(1.10, 1.25, z) * smoothstep(1.50, 1.42, z)
        points[..., 1] -= keel * facing
        return points

    def build(self):
        self.build_gambeson()
        self.build_plates()
        self.build_plate_straps()
        self.build_gorget()
        self.build_skirts()
        self.build_tassets()
        self.build_belt()
        self.iron_arm.build()
        self.build_left_arm()
        self.build_spaulder()
        self.build_hand(1, "L")
        for side, label in ((1, "L"), (-1, "R")):
            self.build_leg(side, label)
            self.build_greave(side, label)

    def build_gambeson(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 65), np.linspace(0.985, 1.518, 40))
        quilt = 0.0030 * np.abs(np.sin(theta * 12))
        self.builder.recalculate(self.builder.add_grid("Gambeson", self.torso_point(theta, z, quilt), self.m["oxblood"], self.torso_bones, np.stack([theta / np.pi * 8, z * 13], -1)))

    def build_plates(self):
        for name, middle, reach, low, high, dip in (("BreastPlate", 0.0, 1.34, 1.115, 1.500, 0.058), ("BackPlate", np.pi, 1.28, 1.130, 1.530, 0.030)):
            across, rise = np.meshgrid(np.linspace(-1, 1, 57), np.linspace(0, 1, 36))
            top = high - dip * np.exp(-((across / 0.34) ** 2)) - 0.085 * smoothstep(0.62, 1.0, np.abs(across))
            bottom = low - 0.028 * np.exp(-((across / 0.45) ** 2))
            z = bottom + (top - bottom) * rise
            theta = middle + across * reach * (1 - 0.16 * smoothstep(0.70, 1.0, rise))
            rim = 0.0045 * (smoothstep(0.95, 1.0, np.abs(across)) + smoothstep(0.96, 1.0, rise) + smoothstep(0.04, 0.0, rise))
            dents = -0.0150 * np.clip(fractal_noise(across * 4 + 7, z * 14, 3, 23) - 0.16, 0, 1)
            points = self.plate_point(theta, z, rim + dents)
            obj = self.builder.add_grid(name, points, self.m["iron"], self.torso_bones, np.stack([theta / np.pi * 3, z * 5], -1))
            self.finish_cloth(obj, 0.009)
            edge = np.concatenate([points[::3, 0], points[-1, ::4], points[::-3, -1], points[0, ::-4]])
            self.builder.add_tube(f"{name}Edge", edge, [0.0055] * len(edge), self.m["iron_edge"], self.torso_bones, 8, rows=210, reference=(0.03, 0.02, 1))
            for column in (4, 14, 42, 52):
                for row in (4, 17, 29):
                    normal = self.normal_at(self.plate_point, float(theta[row, column]), float(z[row, column]))
                    self.builder.add_stud(f"{name}Bolt.{column}.{row}", points[row, column] + normal * 0.003, normal, 0.0085, self.m["iron_edge"], self.torso_bones)

    def build_plate_straps(self):
        strap = [(-0.060, -0.013), (0.060, -0.013), (0.060, 0.013), (-0.060, 0.013)]
        buckle, opening = ([(-wide, -tall), (wide, -tall), (wide, tall), (-wide, tall)] for wide, tall in ((0.015, 0.019), (0.008, 0.012)))
        for angle in (1.46, -1.46):
            for height in (1.190, 1.290):
                spot, normal = self.torso_point(np.array(angle), np.array(height), 0.024), self.normal_at(self.torso_point, angle, height)
                self.builder.add_plate(f"PlateStrap.{angle}.{height}", strap, 0.007, spot, normal, (0, 0, 1), self.m["oxblood_leather"], self.torso_bones)
                self.builder.add_plate(f"PlateBuckle.{angle}.{height}", buckle, 0.006, spot + normal * 0.006, normal, (0, 0, 1), self.m["iron_edge"], self.torso_bones, hole=opening)

    def build_gorget(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 65), np.linspace(0, 1, 12))
        roll = 0.007 * smoothstep(0.80, 1.0, rise)
        x, forward = superellipse(theta, 0.226 - 0.116 * rise**0.62 + roll, 0.142 - 0.048 * rise**0.62 + roll, 0.188 - 0.066 * rise**0.62 + roll, 2.15)
        tall = 0.046 + 0.034 * (1 - np.cos(theta)) / 2 + 0.016 * np.exp(-(((theta + 1.5) / 0.8) ** 2))
        points = np.stack([x, 0.004 - forward, 1.496 + rise * (tall + 0.016)], -1)
        obj = self.builder.add_grid("Gorget", points, self.m["iron"], ["chest"], np.stack([theta, rise * 0.6], -1))
        self.builder.recalculate(obj)
        self.face_outward(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.007, offset=-1)
        rim = points[-1][::2]
        self.builder.add_tube("GorgetRim", rim, [0.0058] * len(rim), self.m["iron_edge"], ["chest"], 10, rows=120, reference=(0.01, 0.02, 1))
        for column in range(4, 64, 8):
            spot = points[3, column]
            self.builder.add_stud(f"GorgetBolt.{column}", spot, (spot[0], spot[1], 0.03), 0.0078, self.m["iron_edge"], ["chest"])

    def skirt_point(self, theta, fall, lift, pleat):
        spread = np.clip(fall / 0.30, 0, None) ** 0.8
        x, forward = superellipse(theta, 0.220 + lift + 0.058 * spread, 0.164 + lift + 0.056 * spread, 0.152 + lift + 0.052 * spread, 2.45)
        wave = 1 + pleat * np.minimum(spread, 1.3) * np.sin(theta * 11 + 0.7 * np.sin(theta * 3))
        return np.stack([x * wave, -forward * wave, 1.030 - fall], -1)

    def build_skirts(self):
        theta, part = np.meshgrid(np.linspace(-np.pi, np.pi, 105), np.linspace(0, 1, 18))
        fray = 0.020 * np.clip(value_noise(theta * 7, theta * 0 + 2, 9), 0, 1)
        points = self.skirt_point(theta, part * (0.420 - fray), 0.004, 0.030)
        self.finish_cloth(self.builder.add_grid("OxbloodSkirt", points, self.m["oxblood"], self.skirt_weights, np.stack([theta / np.pi * 8, points[..., 2] * 13], -1)), 0.0055)
        for layer in range(3):
            theta, part = np.meshgrid(np.linspace(-np.pi, np.pi, 81), np.linspace(0, 1, 6))
            fall = 0.012 + layer * 0.046 + part * 0.058
            obj = self.builder.add_grid(f"Fauld.{layer}", self.skirt_point(theta, fall, 0.022 + 0.005 * part - 0.001 * layer, 0.0), self.m["iron"], self.fauld_weights, np.stack([theta / np.pi * 3, part * 0.3], -1))
            self.finish_cloth(obj, 0.006)
            edge = self.skirt_point(np.linspace(-np.pi, np.pi, 65), np.full(65, 0.070 + layer * 0.046), 0.0265 - 0.001 * layer, 0.0)
            self.builder.add_tube(f"FauldEdge.{layer}", edge, [0.0042] * 65, self.m["iron_edge"], self.fauld_weights, 8, rows=130, reference=(0.01, 0.02, 1))

    def build_tassets(self):
        for side, label in ((1, "L"), (-1, "R")):
            across, part = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(0, 1, 16))
            theta = side * (0.62 + 0.40 * across * (1 - 0.15 * part))
            points = self.skirt_point(theta, 0.140 + 0.215 * part * (1 - 0.13 * across**2), 0.030 + 0.006 * np.cos(across * 1.5), 0.0)
            obj = self.builder.add_grid(f"Tasset.{label}", points, self.m["iron"], self.skirt_weights, np.stack([theta, points[..., 2] * 5], -1))
            self.finish_cloth(obj, 0.007)
            edge = np.concatenate([points[::2, 0], points[-1, ::2], points[::-2, -1]])
            self.builder.add_tube(f"TassetEdge.{label}", edge, [0.0048] * len(edge), self.m["iron_edge"], self.skirt_weights, 8, rows=80, reference=(0.03, 0.02, 1))
            for row, column in ((2, 3), (2, 13), (12, 4), (12, 12)):
                spot = points[row, column]
                self.builder.add_stud(f"TassetBolt.{label}.{row}.{column}", spot + unit((spot[0], spot[1], 0)) * 0.003, (spot[0], spot[1], 0), 0.0078, self.m["iron_edge"], self.skirt_weights)

    def fauld_weights(self, points):
        legs = 0.55 * smoothstep(1.00, 0.84, points[:, 2])
        left = smoothstep(-0.09, 0.09, points[:, 0])
        return {"hips": 1 - legs, "thigh.L": legs * left, "thigh.R": legs * (1 - left)}

    def build_belt(self):
        self.add_belt("Belt", 1.062, 0.030, 0.020)
        self.add_buckle("main", 0.0, 1.062, 0.022, 0.044)
        for angle in (-1.15, -0.85, -0.55, 0.55, 0.85, 1.15):
            spot = self.torso_point(np.array(angle), np.array(1.062), 0.024)
            self.builder.add_stud(f"BeltStud.{angle}", spot, self.normal_at(self.torso_point, angle, 1.062), 0.0080, self.m["iron_edge"], self.torso_bones)

    def build_left_arm(self):
        bones = ["upper_arm.L", "forearm.L"]
        path = self.arm_path(1)
        joint = np.array([0.19 + self.arm_shift, 0.010, 1.485])
        dome = [joint + np.array([lean, 0, rise]) for lean, rise in ((-0.012, 0.052), (-0.009, 0.045), (-0.005, 0.028), (0.0, 0.0))]
        radii = [(0.0008, 0.0008), (0.030, 0.034), (0.060, 0.066), (0.077, 0.084), (0.083, 0.089), (0.080, 0.085), (0.071, 0.075), (0.063, 0.066), (0.050, 0.053)]

        def quilting(t, angle):
            elbow = np.exp(-0.5 * ((t - 0.58) / 0.12) ** 2)
            return 0.0030 * np.abs(np.sin(angle * 5)) + 0.0040 * np.sin(t * 50 + 2.2 * np.sin(angle)) * elbow

        self.builder.add_tube("GambesonSleeve", np.concatenate([dome, path[1:]]), radii, self.m["oxblood"], bones, 44, quilting, rows=84)
        cuff = np.array([(0.287, 0.014, 1.165), (0.311, -0.005, 1.065), (0.332, -0.026, 0.975)]) + (self.arm_shift, 0, 0)
        self.builder.add_tube("Vambrace", cuff, [(0.0790, 0.0820), (0.0720, 0.0745), (0.0585, 0.0605)], self.m["iron"], bones, 40, rows=14)
        for index, t in enumerate((0.04, 0.50, 0.96)):
            centre, reach = cuff[0] + (cuff[2] - cuff[0]) * t, (cuff[2] - cuff[0]) * 0.04
            size = (0.0825 - 0.0205 * t, 0.0855 - 0.0215 * t)
            self.builder.add_tube(f"VambraceBand.{index}", [centre - reach, centre + reach], [size] * 2, self.m["iron_edge"], bones, 40, rows=4)

    def build_hand(self, side, label):
        first = len(self.builder.parts)
        super().build_hand(side, label)
        wrist = np.array([0.335 + self.arm_shift, -0.030, 0.965])
        for obj, _ in self.builder.parts[first:]:
            for vertex in obj.data.vertices:
                vertex.co = Vector(wrist + (np.array(vertex.co) - wrist) * (1.22, 1.22, 1.08))

    def build_spaulder(self):
        bones = ["clavicle.L", "upper_arm.L"]
        for layer in range(3):
            spread, tilt = np.meshgrid(np.linspace(-1, 1, 23), np.linspace(0, 1, 9))
            centre = np.array([0.232 + layer * 0.018, 0.012, 1.444 - layer * 0.036])
            radius = 0.126 - layer * 0.002
            start, end = 1.95 - layer * 0.34, 0.50 - layer * 0.26
            lift, phi = start + (end - start) * tilt, spread * (1.25 + 0.08 * layer)
            x = centre[0] + radius * np.cos(lift) * np.cos(phi)
            y = centre[1] + radius * 1.12 * np.sin(phi) * (0.75 + 0.25 * np.cos(lift))
            z = centre[2] + radius * np.sin(lift) * (0.72 + 0.28 * np.cos(phi)) - 0.008 * np.abs(spread) ** 3
            points = np.stack([x, y, z], -1)
            obj = self.builder.add_grid(f"Spaulder.{layer}", points, self.m["iron"], bones)
            if sum(p.normal.dot(p.center - Vector(centre)) * p.area for p in obj.data.polygons) < 0:
                obj.data.flip_normals()
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.007, offset=1)
            edge = points[-1][::2]
            self.builder.add_tube(f"SpaulderEdge.{layer}", edge, [0.0050] * len(edge), self.m["iron_edge"], bones, 8, rows=34, reference=(0, 0, 1))

    def build_greave(self, side, label):
        shin, knee = [f"shin.{label}"], [f"thigh.{label}", f"shin.{label}"]
        path = [(side * 0.1170, -0.002, 0.445), (side * 0.1210, 0.010, 0.360), (side * 0.1260, 0.019, 0.250), (side * 0.1300, 0.023, 0.140)]
        self.builder.add_tube(f"Greave.{label}", path, [(0.0860, 0.0900), (0.0840, 0.0890), (0.0720, 0.0760), (0.0620, 0.0680)], self.m["iron"], shin, 32, rows=18)
        for index, (height, y, size) in enumerate(((0.440, -0.001, 0.0890), (0.146, 0.023, 0.0660))):
            x = side * float(np.interp(height, [0.14, 0.45], [0.130, 0.117]))
            self.builder.add_tube(f"GreaveBand.{label}.{index}", [(x, y, height - 0.010), (x, y, height + 0.010)], [(size, size + 0.0045)] * 2, self.m["iron_edge"], shin, 32, rows=4)
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1)
        cap = np.array([side * 0.117, -0.092, 0.512])
        self.builder.add_plate(f"KneePlate.{label}", octagon * 0.066, 0.020, cap, (0, -1, 0.08), (0, 0, 1), self.m["iron"], knee, bevel=0.009)
        self.builder.add_stud(f"KneeBoss.{label}", cap + (0, -0.010, 0), (0, -1, 0.08), 0.0300, self.m["iron_edge"], knee)

    def build_boot_straps(self, side, label, boot_bones):
        toe = [(side * 0.1390, -0.090, 0.046), (side * 0.1430, -0.130, 0.041), (side * 0.1480, -0.178, 0.033), (side * 0.1505, -0.208, 0.026)]
        self.builder.add_tube(f"ToeCap.{label}", toe, [(0.0540, 0.0430), (0.0560, 0.0380), (0.0460, 0.0300), (0.0160, 0.0140)], self.m["iron"], [f"foot.{label}"], 24, rows=14, reference=(0, 0, 1))


class GunnarSkeleton(HumanoidSkeleton):
    def __init__(self, name):
        super().__init__(name, shoulder_shift=SHOULDER_SHIFT)
        fingers, tips = np.array([-0.461, -0.071, 0.585]), np.array([-0.436, -0.073, 0.525])
        thumb = IRON_WRIST + (0.006, -0.058, -0.045)
        for bone, head, tail in (
            ("clavicle.R", (-0.03, 0.01, 1.50), IRON_SHOULDER), ("upper_arm.R", IRON_SHOULDER, IRON_ELBOW), ("forearm.R", IRON_ELBOW, IRON_WRIST), ("hand.R", IRON_WRIST, IRON_KNUCKLE),
            ("fingers.R", IRON_KNUCKLE, fingers), ("fingertips.R", fingers, tips), ("thumb.R", thumb, thumb + (0.022, -0.060, -0.095)),
        ):
            self.add_bone(bone, head, tail, self.bones[bone][2])
        self.add_bone("grip.R", (-0.415, -0.160, 0.640), (-0.415, -0.260, 0.640), "hand.R", (0, 0, -1))


class GunnarHollisBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("GunnarHollis", Path(__file__).resolve().parent)

    def create_materials(self):
        return GunnarMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        return GunnarSkeleton(self.name)

    def sculpt(self):
        GunnarHead(self.mesh).build()
        outfit = GunnarOutfit(self.mesh, self.skeleton)
        outfit.build()
        self.followers = outfit.iron_arm.followers

    def create_motions(self):
        return heavy_motions()


if __name__ == "__main__":
    try:
        GunnarHollisBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
