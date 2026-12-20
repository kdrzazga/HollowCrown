import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import HumanoidBuilder
from common.modelling.fallplay import Death, EmptyHandedBackward, Forward
from common.modelling.gestures import stooped_motions
from common.modelling.head import EYE_Z, VariedHead
from common.modelling.outfit import Outfit
from common.modelling.sculpting import MaterialLibrary, bump, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton

WEATHERED_SKIN = np.array([0.660, 0.475, 0.370])
OILSKIN_SPAN = 1.1


class FisherMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "oilskin": self.make("Oilskin", (0.1, 0.2, 0.2), 0.52, normal=self.make_wrinkles(), colour_map=self.make_oilskin()),
            "body_skin": self.make("BodySkin", (0.4, 0.25, 0.18), 0.60, colour_map=self.make_cloth_colour("body_skin_colour", WEATHERED_SKIN, 0.09, 3)),
            "knit": self.make_cloth("KnitWool", (0.640, 0.600, 0.510), 7),
            "skirt": self.make_cloth("SkirtWool", (0.235, 0.215, 0.205), 13),
            "kerchief": self.make_cloth("RustKerchief", (0.430, 0.225, 0.150), 29),
            "rope": self.make_cloth("HempRope", (0.540, 0.455, 0.320), 37),
            "net": self.make_cloth("NetTwine", (0.505, 0.460, 0.345), 41),
            "net_shadow": self.make_cloth("NetFolds", (0.215, 0.200, 0.160), 43),
            "cork": self.make_cloth("CorkFloat", (0.585, 0.400, 0.245), 47),
            "boots": self.make("SeaBoots", (0.030, 0.024, 0.020), 0.42, normal=self.leather_normal),
            "horn": self.make("HornHandle", (0.46, 0.37, 0.25), 0.40),
        }

    def noise_sheet(self, size):
        v, u = np.mgrid[0:size, 0:size] / size

        def around(across, up, seed, octaves=4):
            first = fractal_noise(u * across, v * up, octaves, seed)
            second = fractal_noise((u - 1) * across, v * up, octaves, seed)
            return first * (1 - u) + second * u

        return u, v, around

    def make_wrinkles(self):
        _, _, around = self.noise_sheet(1024)
        creases = 1 - np.abs(around(16, 22, 61, 3)) * 2.4
        return self.normal_from_height("oilskin_normal", np.clip(creases, 0, 1) ** 3 * 0.8 + 0.5 * around(60, 60, 67, 3), 2.2)

    def make_oilskin(self):
        u, v, around = self.noise_sheet(1024)

        colour = np.array([0.335, 0.425, 0.415]) * (1 + 0.22 * around(9, 11, 5) + 0.10 * around(90, 90, 9, 2))[..., None]

        def tint(mask, target):
            colour[:] += (np.array(target) - colour) * np.clip(mask, 0, 1)[..., None]

        tint(0.60 * smoothstep(0.06, 0.40, around(26, 3.2, 15)), (0.195, 0.285, 0.290))
        tint(0.45 * smoothstep(0.10, 0.42, around(7, 6, 21)), (0.470, 0.540, 0.515))
        salt = (0.640, 0.665, 0.625)
        for height, wave, strength, seed in ((0.045, 0.085, 0.50, 25), (0.095, 0.110, 0.28, 31)):
            edge = height + wave * around(13, 3, seed, 5)
            tint(strength * np.exp(-(((v - edge) / 0.0032) ** 2) * (0.55 + 0.9 * around(40, 20, seed + 3))), salt)
            tint(0.80 * strength * smoothstep(edge + 0.002, edge - 0.070, v), salt)
        tint(0.22 * smoothstep(0.10, 0.60, value_noise(u * 420, v * 420, 33)) * smoothstep(0.02, 0.30, around(9, 9, 35)), salt)
        return self.save_image("oilskin_colour", colour)


class OldBerrinHead(VariedHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.texture_size = 2048
        self.skin_tone = WEATHERED_SKIN
        self.ear_tone = np.array([0.60, 0.41, 0.325])
        self.hair_dark, self.hair_range = np.array([0.430, 0.425, 0.410]), np.array([0.260, 0.255, 0.245])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.480, 0.455, 0.430), (0.545, 0.460, 0.395), (0.66, 0.475, 0.37)
        self.stubble = (0.0, 0.0)
        self.hair_volume, self.hair_shag, self.hair_floor = 1.05, 0.0040, 0.020
        self.iris_tone = np.array([0.30, 0.36, 0.30])
        self.neck_size = (0.0455, 0.037, 0.060)
        self.size = np.array([0.940, 0.955, 0.940])
        self.jowls = -0.055
        self.double_chin, self.chin_spread = 0.003, 0.0
        self.eye_size, self.eye_gap = 1.04, 0.0005
        self.nose_width, self.nose_out, self.nose_drop = 0.02, -0.0005, 0.0030
        self.mouth_width, self.mouth_drop = 0.02, 0.0
        self.brow_drop = -0.0030
        self.budgets |= {"Head": 8600, "Hair": 2200}

    def hairline(self, azimuth):
        return super().hairline(azimuth) - 0.004 + 0.003 * value_noise(azimuth * 10, azimuth * 0 + 3, 6) * smoothstep(180, 158, np.degrees(np.abs(azimuth)))

    def fold_line(self, ax, z):
        fold = 0.0180 + (0.078 - z) * 0.56
        return np.exp(-0.5 * ((ax - fold) / 0.0024) ** 2) * smoothstep(0.034, 0.048, z) * smoothstep(0.086, 0.074, z)

    def jowl_line(self, ax, z):
        return np.exp(-0.5 * ((ax - 0.0300 - (0.040 - z) * 0.20) / 0.0022) ** 2) * smoothstep(0.010, 0.020, z) * smoothstep(0.043, 0.034, z)

    def forehead_lines(self, x, ax, z):
        lines = sum(np.exp(-0.5 * ((z - height - 0.0016 * np.sin(x * 120 + shift)) / 0.0010) ** 2) for height, shift in ((0.1475, 0.4), (0.1545, 1.2), (0.1615, 2.1), (0.1685, 2.8)))
        return lines * smoothstep(0.048, 0.030, ax)

    def crow_feet(self, ax, z):
        out, lines = ax - 0.0480, 0.0
        for slope, start in ((0.42, 0.0015), (0.05, 0.0), (-0.34, -0.0015)):
            lines = lines + np.exp(-0.5 * ((z - EYE_Z - start - slope * out) / 0.0008) ** 2)
        return lines * smoothstep(0.0, 0.0035, out) * smoothstep(0.0175, 0.0090, out)

    def eye_bags(self, ax, z):
        arc = 0.1055 + 12.0 * (ax - 0.031) ** 2
        return np.exp(-0.5 * ((z - arc) / 0.0011) ** 2) * smoothstep(0.0155, 0.0105, np.abs(ax - 0.031))

    def lip_lines(self, x, ax, z):
        lines = np.clip(np.sin(x * 1500), 0, 1) ** 3
        return lines * smoothstep(0.0215, 0.0150, ax) * (bump(0 * x, z - 0.0605, 1, 0.0032) + 0.5 * bump(0 * x, z - 0.0335, 1, 0.0028))

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        out -= 0.0046 * bump(ax - 0.0270, z - 0.1365, 0.0200, 0.0058) + 0.0030 * bump(ax, z - 0.0140, 0.0190, 0.0110)
        out -= 0.0008 * bump(ax, z - 0.0480, 0.0230, 0.0080)
        out += 0.0034 * bump(ax - 0.0420, z - 0.0880, 0.0130, 0.0100)
        out -= 0.0050 * bump(ax - 0.0480, z - 0.0620, 0.0110, 0.0130)
        out += 0.0036 * bump(ax - 0.0380, z - 0.0260, 0.0090, 0.0090)
        out += 0.0022 * bump(x, z - 0.1010, 0.0055, 0.0065)
        out += 0.0016 * bump(ax - 0.0310, z - 0.1085, 0.0100, 0.0028)
        out -= 0.0030 * self.fold_line(ax, z) + 0.0024 * self.jowl_line(ax, z)
        return out - 0.0011 * self.forehead_lines(x, ax, z) - 0.0010 * self.crow_feet(ax, z) - 0.0010 * self.eye_bags(ax, z)

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        ax = np.abs(x)
        line = (0.385, 0.240, 0.180)
        tint(front * 0.22 * bump(ax - 0.0430, z - 0.0880, 0.0150, 0.0120), (0.690, 0.350, 0.270))
        tint(front * 0.18 * bump(ax, z - 0.0800, 0.0120, 0.0090), (0.680, 0.350, 0.275))
        for mask, strength in ((self.fold_line(ax, z), 0.60), (self.jowl_line(ax, z), 0.45), (self.forehead_lines(x, ax, z), 0.55), (self.crow_feet(ax, z), 0.65), (self.eye_bags(ax, z), 0.50), (self.lip_lines(x, ax, z), 0.10)):
            tint(front * strength * mask, line)
        creases = np.exp(-0.5 * ((np.abs(np.sin(z * 150 + 0.5 * np.sin(azimuth * 2))) - 0.0) / 0.22) ** 2) * smoothstep(-0.008, -0.025, z)
        tint(0.13 * creases, line)
        spots = smoothstep(0.30, 0.42, fractal_noise(azimuth * 11, z * 95, 3, 71)) * smoothstep(0.02, 0.06, ax)
        tint(0.26 * spots, (0.460, 0.285, 0.195))
        tint(0.22 * smoothstep(0.02, 0.36, fractal_noise(azimuth * 5, z * 40, 4, 77)), (0.540, 0.350, 0.265))


class Kerchief(OldBerrinHead):
    def build(self):
        theta, z = np.meshgrid(self.theta, self.levels)
        x, forward = self.surface(theta, z)
        azimuth = np.arctan2(x, forward)
        turn = np.degrees(np.abs(azimuth))
        edge = monotone_curve([0, 40, 75, 100, 135, 180], [0.2010, 0.1950, 0.1580, 0.1310, 0.0820, 0.0560], turn)
        radial = np.stack([x, forward, np.maximum(z - 0.11, 0)], -1)
        radial /= np.linalg.norm(radial, axis=-1, keepdims=True) + 1e-9
        bun = 0.032 * smoothstep(105, 170, turn) * np.exp(-0.5 * ((z - 0.118) / 0.034) ** 2)
        folds = 0.0020 * np.sin(z * 210 + turn * 0.05 + 2.2 * np.sin(azimuth * 3)) * smoothstep(40, 120, turn) + 0.0016 * np.sin(turn * 0.20 + z * 60)
        offset = 0.0205 + bun + folds - 0.012 * smoothstep(0.026, 0.0, z - edge)
        points = self.to_world(x + radial[..., 0] * offset, forward + radial[..., 1] * offset, z + radial[..., 2] * offset)
        material = self.builder.materials["kerchief"]
        obj = self.add_shell("Kerchief", points, z > edge - 0.004, material, ["head"], np.stack([theta * 4, z * 36], -1))
        self.builder.simplify(obj, 2600)
        knot = np.array([0.0, 0.112, 1.684])
        self.builder.add_tube("KerchiefKnot", [knot + (-0.017, -0.006, 0.004), knot, knot + (0.017, -0.006, 0.004)], [0.009, 0.0145, 0.009], material, ["head"], 18, rows=14)
        for side, drop in ((1, 0.085), (-1, 0.066)):
            along = np.linspace(0, 1, 9)
            middle = np.stack([side * (0.008 + 0.030 * along), 0.114 + 0.020 * np.sin(along * 1.6), 1.682 - drop * along], -1)
            half = 0.005 + 0.015 * along
            cloth = np.stack([middle + np.stack([half * across, 0.004 * np.sin(across * 3 + along * 5), 0.010 * across * along], -1) for across in (-1, -0.33, 0.33, 1)], 1)
            tail = self.builder.add_grid(f"KerchiefTail.{side}", cloth, material, ["head"])
            self.builder.apply_modifier(tail, "SOLIDIFY", thickness=0.0025, offset=0)


class FisherOutfit(Outfit):
    def __init__(self, builder, hair):
        super().__init__(builder, None)
        self.hair = hair
        self.arm_shift = 0.006
        self.hand_material = "body_skin"
        self.coat_keys = [0.26, 0.50, 0.65, 0.80, 0.92, 1.03, 1.12, 1.22, 1.33, 1.42, 1.48, 1.53, 1.56]
        self.coat_width = [0.268, 0.260, 0.242, 0.220, 0.200, 0.172, 0.176, 0.182, 0.186, 0.180, 0.166, 0.112, 0.072]
        self.coat_front = [0.205, 0.200, 0.182, 0.162, 0.147, 0.130, 0.134, 0.139, 0.141, 0.126, 0.104, 0.074, 0.060]
        self.coat_back = [0.215, 0.205, 0.187, 0.168, 0.152, 0.128, 0.127, 0.131, 0.136, 0.134, 0.124, 0.104, 0.082]
        self.mantle_keys = [1.270, 1.320, 1.400, 1.470, 1.505, 1.530, 1.556]
        self.mantle_width = [0.338, 0.332, 0.312, 0.272, 0.226, 0.150, 0.070]
        self.mantle_front = [0.180, 0.173, 0.156, 0.130, 0.108, 0.082, 0.058]
        self.mantle_back = [0.178, 0.173, 0.160, 0.142, 0.126, 0.106, 0.080]

    def build(self):
        self.build_coat()
        self.build_skirt()
        self.build_mantle()
        self.build_collars()
        self.add_belt("Belt", 1.030, 0.017, 0.010)
        self.add_buckle("Front", 0.0, 1.030, 0.010, 0.024)
        for index, height in enumerate((1.235, 1.160, 1.090)):
            self.build_toggle(index, height)
        for side, label in ((1, "L"), (-1, "R")):
            self.build_sleeve(side, label)
            self.build_hand(side, label)
            self.build_leg(side, label)
        self.build_knife()
        self.build_braid()
        self.build_net()

    def build_knuckles(self, side, bone, places):
        return

    def shape_point(self, theta, z, keys, sizes, lift, power):
        width, front, back = (monotone_curve(keys, size, z) + lift for size in sizes)
        x, forward = superellipse(theta, width, front, back, power)
        return np.stack([x, -forward, np.broadcast_to(z, x.shape)], -1)

    def torso_point(self, theta, z, lift=0.0):
        return self.shape_point(theta, z, self.coat_keys, (self.coat_width, self.coat_front, self.coat_back), lift, 2.35)

    def mantle_point(self, theta, z, lift=0.0):
        return self.shape_point(theta, z, self.mantle_keys, (self.mantle_width, self.mantle_front, self.mantle_back), lift, 2.25)

    def coat_weights(self, points):
        x, _, z = points.T
        legs = 0.97 * smoothstep(1.00, 0.86, z)
        shins = smoothstep(0.58, 0.40, z)
        left = smoothstep(-0.09, 0.09, x)
        chest = smoothstep(1.18, 1.36, z)
        spine = (1 - chest) * smoothstep(1.03, 1.17, z)
        hips = (1 - chest - spine) * (1 - legs)
        weights = {"hips": hips, "spine": spine, "chest": chest}
        for label, share in (("L", left), ("R", 1 - left)):
            weights[f"thigh.{label}"] = legs * share * (1 - shins)
            weights[f"shin.{label}"] = legs * share * shins
        return weights

    def arm_cover_weights(self, points):
        x, _, z = points.T
        outside = smoothstep(0.115, 0.215, np.abs(x))
        arms = outside * smoothstep(1.555, 1.500, z)
        shoulders = (1 - arms) * 0.60 * smoothstep(0.06, 0.16, np.abs(x))
        weights = {"chest": 1 - arms - shoulders}
        for label, mine in (("L", x > 0), ("R", x <= 0)):
            weights[f"upper_arm.{label}"] = arms * mine
            weights[f"clavicle.{label}"] = shoulders * mine
        return weights

    def oilskin_uv(self, points, hem):
        around = np.cumsum(np.r_[0, np.linalg.norm(np.diff(points, axis=1), axis=2).mean(0)])
        return np.stack([np.broadcast_to(around, points.shape[:2]), points[..., 2] - hem], -1) / OILSKIN_SPAN

    def coat_folds(self, theta, z):
        loose = smoothstep(1.02, 0.62, z)
        pleats = 0.0130 * np.sin(theta * 10 + 1.2 * np.sin(theta * 2 + 0.6)) * loose
        gathers = 0.0030 * np.sin(theta * 17 + 2.0 * np.sin(theta * 3)) * np.exp(-0.5 * ((z - 1.035) / 0.045) ** 2)
        drape = 0.0040 * np.sin(theta * 5 + z * 19 + 1.5 * np.sin(z * 11)) * smoothstep(1.45, 1.25, z) * smoothstep(1.06, 1.14, z)
        return pleats + gathers + drape

    def build_coat(self):
        across, rise = np.meshgrid(np.linspace(0, 1, 92), np.linspace(0, 1, 44))
        z = 0.450 + (1.545 - 0.450) * rise
        gap = -0.10 + 0.44 * smoothstep(0.98, 0.52, z)
        theta = gap + (2 * np.pi - 2 * gap) * across
        z = z + 0.010 * np.sin(theta * 4 + 1) * (1 - rise) ** 4
        lap = 0.0075 * smoothstep(0.965, 0.980, across) * smoothstep(0.90, 1.0, z)
        points = self.torso_point(theta, z, self.coat_folds(theta, z) + lap)
        obj = self.builder.add_grid("Coat", points, self.m["oilskin"], self.coat_weights, self.oilskin_uv(points, 0.450))
        self.builder.recalculate(obj)
        self.face_outward(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0050, offset=-1)

    def build_skirt(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 61), np.linspace(0, 1, 14))
        z = 0.270 + (1.010 - 0.270) * rise
        points = self.torso_point(theta, z, -0.026 + 0.0110 * np.sin(theta * 13 + 1.1 * np.sin(theta * 3)) * smoothstep(0.98, 0.60, z))
        self.finish_cloth(self.builder.add_grid("Skirt", points, self.m["skirt"], self.coat_weights, np.stack([theta / np.pi * 7, z * 13], -1)))

    def build_mantle(self):
        across, rise = np.meshgrid(np.linspace(0, 1, 82), np.linspace(0, 1, 20))
        z = 1.270 + (1.556 - 1.270) * rise
        gap = 0.10 + 0.16 * (1 - rise)
        theta = gap + (2 * np.pi - 2 * gap) * across
        folds = 0.0060 * np.sin(theta * 8 + 1.4 * np.sin(theta * 2)) * (1 - rise) ** 1.3
        points = self.mantle_point(theta, z, folds)
        obj = self.builder.add_grid("Mantle", points, self.m["oilskin"], self.arm_cover_weights, self.oilskin_uv(points, 1.270))
        self.builder.recalculate(obj)
        self.face_outward(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0050, offset=-1)

    def build_collars(self):
        ribs = lambda t, angle: 0.0018 * np.sin(angle * 22)
        theta = np.linspace(-np.pi, np.pi, 37)
        x, forward = superellipse(theta, 0.058, 0.050, 0.070, 2.0)
        roll = np.stack([x, 0.010 - forward, 1.572 - 0.012 * np.cos(theta)], -1)
        self.builder.add_tube("KnitCollar", roll, [(0.0190, 0.0125)] * 37, self.m["knit"], ["neck", "chest"], 22, lambda t, angle: 0.0013 * np.sin(t * 2 * np.pi * 44), rows=150, reference=(0, 0, 1))
        across, rise = np.meshgrid(np.linspace(0, 1, 49), np.linspace(0, 1, 7))
        turn = 0.42 + (2 * np.pi - 0.84) * across
        wide = 0.004 + 0.016 * rise
        x, forward = superellipse(turn, 0.074 + wide, 0.062 + wide, 0.082 + wide, 2.1)
        points = np.stack([x, -forward + 0.006, 1.540 + 0.052 * rise - 0.014 * np.cos(turn)], -1)
        obj = self.builder.add_grid("Collar", points, self.m["oilskin"], ["chest"], self.oilskin_uv(points, 1.40))
        self.builder.recalculate(obj)
        self.face_outward(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0050, offset=-1)
        for side, label in ((1, "L"), (-1, "R")):
            path = self.arm_path(side)
            along = (path[5] - path[4]) / np.linalg.norm(path[5] - path[4])
            self.builder.add_tube(f"KnitCuff.{label}", [path[5] - along * 0.030, path[5], path[5] + along * 0.022], [(0.0370, 0.0400), (0.0350, 0.0395), (0.0320, 0.0385)], self.m["knit"], [f"forearm.{label}"], 60, ribs, rows=8)

    def build_toggle(self, index, height):
        centre = self.torso_point(np.array(0.0), np.array(height), 0.0165)
        tilt = np.array([0.0, 0.0, 0.004])
        self.builder.add_tube(f"Toggle.{index}", [centre + (-0.021, 0, 0) - tilt, centre, centre + (0.021, 0, 0) + tilt], [0.0040, 0.0072, 0.0040], self.m["horn"], ["spine", "chest", "hips"], 14, rows=10, reference=(0, 0, 1))
        for sign in (-1, 1):
            path = [self.torso_point(np.array(sign * angle), np.array(height + drop), 0.0125) for angle, drop in ((0.0, 0.0), (0.10, 0.006), (0.26, 0.0), (0.10, -0.006), (0.0, 0.0))]
            self.builder.add_tube(f"ToggleLoop.{index}.{sign}", path, [0.0030] * 5, self.m["rope"], ["spine", "chest", "hips"], 10, rows=22, reference=(0, 0, 1))

    def build_sleeve(self, side, label):
        bones = [f"upper_arm.{label}", f"forearm.{label}"]
        joint = np.array([side * (0.19 + self.arm_shift), 0.010, 1.485])
        path = self.arm_path(side)
        dome = [joint + np.array([side * lean, 0, rise]) for lean, rise in ((-0.008, 0.018), (-0.006, 0.015), (-0.003, 0.008), (0.0, -0.004))]
        path = np.concatenate([dome, path[1:]])
        radii = [(0.0008, 0.0008), (0.018, 0.022), (0.032, 0.037), (0.040, 0.046), (0.045, 0.050), (0.053, 0.058), (0.056, 0.061), (0.056, 0.060), (0.056, 0.060)]

        def creases(t, angle):
            elbow = np.exp(-0.5 * ((t - 0.56) / 0.13) ** 2)
            return 0.0050 * np.sin(t * 46 + 2.4 * np.sin(angle + side)) * elbow + 0.0030 * np.sin(angle * 4 + t * 8)

        self.builder.add_tube(f"Sleeve.{label}", path, radii, self.m["oilskin"], bones, 34, creases, rows=54)
        along = (path[-1] - path[-2]) / np.linalg.norm(path[-1] - path[-2])
        end = path[-1]
        self.builder.add_tube(f"SleeveCuff.{label}", [end - along * 0.062, end - along * 0.058, end + along * 0.002, end + along * 0.005], [(0.0570, 0.0610), (0.0620, 0.0660), (0.0620, 0.0660), (0.0580, 0.0620)], self.m["oilskin"], [f"forearm.{label}"], 34, rows=12)

    def build_leg(self, side, label):
        bones = [f"shin.{label}", f"foot.{label}"]
        shaft = self.builder.add_tube("shaft", [(side * 0.116, -0.004, 0.500), (side * 0.120, 0.008, 0.400), (side * 0.125, 0.018, 0.260), (side * 0.130, 0.024, 0.130), (side * 0.131, 0.020, 0.050)], [(0.066, 0.070), (0.066, 0.071), (0.062, 0.067), (0.053, 0.059), (0.047, 0.060)], self.m["boots"], bones, 36)
        foot = self.add_foot(side, self.m["boots"], bones)
        self.fuse(f"Boot.{label}", [shaft, foot], self.m["boots"], bones, 0.006, 5)
        self.build_sole(side, label, bones)

    def build_knife(self):
        top = self.torso_point(np.array(-0.72), np.array(1.045), 0.026)
        hang = np.array([-0.020, -0.034, -0.205])
        along = hang / np.linalg.norm(hang)
        sideways = np.array([0.80, -0.58, 0.02])
        self.builder.add_tube("KnifeSheath", [top, top + hang * 0.10, top + hang * 0.75, top + hang], [(0.0190, 0.0090), (0.0200, 0.0095), (0.0165, 0.0080), (0.0050, 0.0040)], self.m["strap"], self.coat_weights, 20, rows=18, reference=tuple(sideways))
        handle = [top - along * reach for reach in (0.0, 0.020, 0.060, 0.095, 0.108)]
        self.builder.add_tube("KnifeHandle", handle, [(0.0125, 0.0085), (0.0110, 0.0080), (0.0135, 0.0095), (0.0120, 0.0090), (0.0060, 0.0050)], self.m["horn"], ["hips"], 18, rows=18, reference=tuple(sideways))
        self.builder.add_tube("KnifeCollar", [top + along * 0.004, top - along * 0.006], [(0.0215, 0.0110)] * 2, self.m["steel"], ["hips"], 20, rows=3, reference=tuple(sideways))
        outward = np.cross(sideways, along)
        outward /= np.linalg.norm(outward)
        outward *= 1 if outward[1] < 0 else -1
        turns = np.linspace(0, 1, 49)
        angle = turns * 2 * np.pi * 4
        reach = 0.034 - 0.062 * turns
        tie = top - along * reach[:, None] + sideways * (0.0200 + 0.004 * turns)[:, None] * np.cos(angle)[:, None] + outward * 0.0135 * np.sin(angle)[:, None]
        self.builder.add_tube("PeaceTie", tie, [0.0032] * 49, self.m["rope"], ["hips"], 10, rows=120, reference=(0, 0, 1))
        knot = top + outward * 0.018
        self.builder.add_tube("PeaceKnot", [knot - sideways * 0.010, knot, knot + sideways * 0.010], [0.0045, 0.0085, 0.0045], self.m["rope"], ["hips"], 14, rows=10, reference=(0, 0, 1))
        for sign, length in ((-1, 0.060), (1, 0.045)):
            self.builder.add_tube(f"PeaceEnd.{sign}", [knot, knot + sideways * sign * 0.012 + outward * 0.004 + (0, 0, -length * 0.5), knot + sideways * sign * 0.015 + (0, 0, -length)], [0.0034, 0.0032, 0.0046], self.m["rope"], ["hips"], 10, rows=12, reference=(0, 1, 0))

    def braid_weights(self, points):
        z = points[:, 2]
        head = smoothstep(1.600, 1.660, z)
        neck = (1 - head) * smoothstep(1.545, 1.590, z)
        body = 1 - head - neck
        return {"head": head, "neck": neck} | {bone: value * body for bone, value in self.arm_cover_weights(points).items()}

    def build_braid(self):
        start = [(-0.008, 0.088, 1.690), (-0.030, 0.104, 1.650), (-0.068, 0.100, 1.608), (-0.104, 0.052, 1.580)]
        front = [self.mantle_point(np.array(turn), np.array(height), lift) for turn, height, lift in ((-1.05, 1.520, 0.026), (-0.66, 1.470, 0.020), (-0.50, 1.400, 0.020), (-0.44, 1.330, 0.020), (-0.42, 1.275, 0.021))]
        path = np.array([*start, *front])

        def plait(t, angle):
            phase = t * np.pi * 15
            return 0.0046 * np.abs(np.sin(phase + angle)) + 0.0030 * np.abs(np.cos(phase - angle)) - 0.0035

        self.builder.add_tube("Braid", path, [0.0150, 0.0165, 0.0165, 0.0165, 0.0160, 0.0155, 0.0150, 0.0135, 0.0115], self.hair, self.braid_weights, 24, plait, rows=170)
        end, along = path[-1], (path[-1] - path[-2]) / np.linalg.norm(path[-1] - path[-2])
        self.builder.add_tube("BraidTie", [end - along * 0.004, end + along * 0.010], [0.0135] * 2, self.m["kerchief"], self.braid_weights, 18, rows=5)
        self.builder.add_tube("BraidTuft", [end + along * 0.008, end + along * 0.026, end + along * 0.056], [0.0090, 0.0150, 0.0030], self.hair, self.braid_weights, 20, lambda t, angle: 0.0016 * np.sin(angle * 7), rows=12)

    def net_weights(self, points):
        x, _, z = points.T
        chest = smoothstep(1.12, 1.30, z)
        lower = self.coat_weights(points)
        return {bone: value * (1 - chest) + (chest if bone == "chest" else 0) for bone, value in lower.items()}

    def add_strands(self, name, points, pairs, radius):
        starts, ends = points[pairs[:, 0]], points[pairs[:, 1]]
        along = ends - starts
        along /= np.linalg.norm(along, axis=1)[:, None] + 1e-9
        side = np.cross(along, np.array([0.31, 0.57, 0.76]))
        side /= np.linalg.norm(side, axis=1)[:, None]
        other = np.cross(along, side)
        corners = [radius * (np.cos(turn) * side + np.sin(turn) * other) for turn in (0, 2 * np.pi / 3, 4 * np.pi / 3)]
        vertices = np.stack([starts + corner for corner in corners] + [ends + corner for corner in corners], 1).reshape(-1, 3)
        faces = [(base + a, base + b, base + 3 + b, base + 3 + a) for base in range(0, len(vertices), 6) for a, b in ((0, 1), (1, 2), (2, 0))]
        obj = self.builder.add_mesh(name, vertices, faces, self.m["net"], self.net_weights)
        self.builder.recalculate(obj)

    def mesh_net(self, name, surface, rows, columns, closed):
        row, column = np.mgrid[0:rows, 0:columns]
        points = surface(row / (rows - 1), (column + 0.5 * (row % 2)) / (columns if closed else columns - 0.5)).reshape(-1, 3)
        pairs = []
        for r in range(rows - 1):
            for c in range(columns):
                for neighbour in (c, c + 1 if r % 2 else c - 1):
                    if closed or 0 <= neighbour < columns:
                        pairs.append((r * columns + c, (r + 1) * columns + neighbour % columns))
        self.add_strands(name, points, np.array(pairs), 0.0023)

    def build_net(self):
        path = np.array([
            (0.122, -0.212, 0.960), (0.124, -0.214, 1.080), (0.122, -0.212, 1.220), (0.118, -0.196, 1.330), (0.112, -0.158, 1.440), (0.108, -0.088, 1.530),
            (0.108, 0.004, 1.574), (0.110, 0.092, 1.536), (0.116, 0.154, 1.440), (0.122, 0.186, 1.320), (0.126, 0.180, 1.180), (0.126, 0.178, 1.020), (0.126, 0.200, 0.880),
        ])
        radii = np.array([(0.034, 0.016), (0.066, 0.034), (0.060, 0.035), (0.053, 0.031), (0.048, 0.026), (0.044, 0.021), (0.042, 0.020), (0.044, 0.021), (0.049, 0.026), (0.055, 0.032), (0.064, 0.036), (0.070, 0.036), (0.036, 0.018)])

        def folds(t, angle):
            return (0.0065 * np.sin(angle * 4 + 3 * np.sin(t * 9)) + 0.0045 * np.sin(t * 47 + 2 * angle)) * smoothstep(0.0, 0.06, t) * smoothstep(1.0, 0.94, t)

        self.builder.add_tube("NetBundle", path, radii, self.m["net_shadow"], self.net_weights, 30, folds, rows=72, reference=(0, 1, 0.001))
        fine = self.builder.tube_points(path, radii + 0.0035, 60, folds, 200, (0, 1, 0.001))

        def around_bundle(along, around):
            return fine[np.rint(along * 199).astype(int), np.rint(around * 60).astype(int) % 60]

        self.mesh_net("NetMesh", around_bundle, 64, 9, True)

        def hanging(along, across):
            z = 1.200 - 0.520 * along * (0.86 + 0.14 * np.cos(across * 6))
            theta = np.pi - (-0.35 + 1.30 * across)
            sag = 0.028 + 0.010 * np.sin(across * 9 + along * 4)
            return self.torso_point(theta, z, sag + self.coat_folds(theta, z))

        self.mesh_net("NetLoose", hanging, 17, 8, False)
        self.build_floats(path, radii)

    def build_floats(self, path, radii):
        for index, (place, side, drop) in enumerate(((0, -0.7, 0.0), (1, 0.75, 0.0), (2, -0.6, 0.02), (9, 0.6, 0.0), (10, -0.7, 0.01), (12, 0.1, 0.0))):
            outward = -1 if path[place][1] < 0 else 1
            centre = path[place] + np.array([side * radii[place][0], outward * (radii[place][1] + 0.010), -drop])
            lean = np.array([0.016 * np.sign(side), 0, 0.022])
            self.builder.add_tube(f"Float.{index}", [centre - lean, centre - lean * 0.6, centre, centre + lean * 0.6, centre + lean], [0.0070, 0.0165, 0.0195, 0.0165, 0.0070], self.m["cork"], self.net_weights, 16, rows=10)


class FisherwomanBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("Fisherwoman", Path(__file__).resolve().parent)
        self.mesh.detail = 0.7

    def create_materials(self):
        return FisherMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        return HumanoidSkeleton(self.name, shoulder_shift=0.006)

    def sculpt(self):
        head = OldBerrinHead(self.mesh)
        head.build()
        Kerchief(self.mesh).build()
        FisherOutfit(self.mesh, head.hair).build()

    def create_motions(self):
        return stooped_motions()

    def create_falls(self):
        calm = self.motions[0]
        return [Death(calm, EmptyHandedBackward()), Death(calm, Forward())]


if __name__ == "__main__":
    try:
        FisherwomanBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
