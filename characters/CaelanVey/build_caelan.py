import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from AldrenVey.build_aldren import AldrenHead, AldrenOutfit
from common.modelling.cape import Cape
from common.modelling.character import KnifeFighterBuilder
from common.modelling.head import EYE_Z, VariedHead
from common.modelling.outfit import Outfit
from common.modelling.runeplay import rune_motions
from common.modelling.seatedplay import seated_motions
from common.modelling.sculpting import MaterialLibrary, bump, fractal_noise, monotone_curve, polyline_distance, smoothstep, superellipse, tear_depth, value_noise
from common.modelling.weapons import Dagger, ThrowingKnife

WORN_SKIN = np.array([0.690, 0.520, 0.425])


def paint_wound(tint, distance, roughness, width):
    ragged = distance + width * 0.45 * roughness
    tint(0.60 * np.exp(-((ragged / (2.6 * width)) ** 2)), (0.640, 0.330, 0.275))
    tint(0.55 * np.exp(-(((ragged - 1.25 * width) / (0.45 * width)) ** 2)), (0.800, 0.600, 0.530))
    tint(0.88 * smoothstep(1.05 * width, 0.55 * width, ragged), (0.400, 0.105, 0.085))
    tint(0.80 * smoothstep(0.50 * width, 0.15 * width, ragged), (0.185, 0.040, 0.038))


class CaelanMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "jacket": self.make("JerkinLeather", (0.060, 0.036, 0.024), 0.60, normal=self.leather_normal),
            "cuirass": self.make("StrippedCuirass", (0.098, 0.056, 0.034), 0.58, normal=self.leather_normal),
            "cape": self.make_cloth("RustCloak", (0.465, 0.225, 0.130), 5),
            "lining": self.make_cloth("CloakLining", (0.300, 0.155, 0.100), 9),
            "linen": self.make_cloth("UndyedLinen", (0.640, 0.580, 0.470), 13),
            "bandage": self.make_cloth("Bandage", (0.590, 0.520, 0.420), 19),
            "rope": self.make_cloth("HempCord", (0.470, 0.385, 0.265), 37),
            "body_skin": self.make("BodySkin", (0.4, 0.25, 0.18), 0.60, colour_map=self.make_cloth_colour("body_skin_colour", WORN_SKIN, 0.05, 3)),
            "trousers": self.make_cloth("TrouserWool", (0.235, 0.205, 0.185), 23),
            "boots": self.make("BootLeather", (0.040, 0.027, 0.020), 0.62, normal=self.leather_normal),
        }


class CaelanHead(VariedHead, AldrenHead):
    def __init__(self, builder):
        super().__init__(builder, "")
        self.texture_size = 2048
        self.eye_glow = 0.0
        self.iris_tone = np.array([0.17, 0.25, 0.34])
        self.skin_tone = WORN_SKIN
        self.ear_tone = np.array([0.625, 0.425, 0.345])
        self.hair_dark, self.hair_range = np.array([0.085, 0.078, 0.076]), np.array([0.170, 0.160, 0.155])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.125, 0.110, 0.105), (0.095, 0.078, 0.072), (0.155, 0.130, 0.125)
        self.stubble = (0.42, 0.36)
        self.hair_volume, self.hair_shag, self.hair_floor = 1.15, 0.0075, -0.020
        self.neck_size = (0.0510, 0.043, 0.069)
        self.jowls = -0.055
        self.brow_drop = 0.0012
        self.beard_length, self.moustache_length = 0.0105, 0.0050
        self.beard_edge = (90, 74)
        self.budgets = {"Head": 15000, "Hair": 5200, "Beard": 2600, "Moustache": 1300, "Ear": 900, "Eye": 700}

    def hairline(self, azimuth):
        turn = np.degrees(np.abs(azimuth))
        long_back = monotone_curve([0, 92, 100, 114, 130, 150, 180], [0.1900, 0.1080, 0.1180, 0.0860, 0.0440, 0.0140, 0.0060], turn)
        loose = 0.007 * value_noise(azimuth * 11, azimuth * 0 + 4, 6) * smoothstep(96, 125, turn) * smoothstep(180, 160, turn)
        return np.where(turn < 96, super().hairline(azimuth), long_back + loose)

    def surface(self, theta, z):
        x, forward = super().surface(theta, z)
        azimuth, reach = np.arctan2(x, forward), np.hypot(x, forward)
        distance = self.rune_distance(azimuth, z)
        welt = 0.0013 * np.exp(-(((distance - 0.0034) / 0.0018) ** 2)) - 0.0016 * np.exp(-((distance / 0.0018) ** 2))
        scale = 1 + np.where(reach > 0.02, welt / np.maximum(reach, 0.02), 0)
        return x * scale, forward * scale

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        out -= 0.0046 * bump(ax - 0.0430, z - 0.0610, 0.0130, 0.0160)
        out += 0.0022 * bump(ax - 0.0505, z - 0.0965, 0.0120, 0.0070)
        out -= 0.0020 * bump(ax - 0.0270, z - 0.1025, 0.0110, 0.0040)
        return out - 0.0007 * self.age_lines(x, ax, z)

    def age_lines(self, x, ax, z):
        forehead = sum(np.exp(-0.5 * ((z - height - 0.0012 * np.sin(x * 110 + shift)) / 0.0010) ** 2) for height, shift in ((0.1500, 0.3), (0.1585, 1.4), (0.1670, 2.2))) * smoothstep(0.042, 0.026, ax)
        outward = ax - 0.0485
        crow = sum(np.exp(-0.5 * ((z - EYE_Z - start - slope * outward) / 0.0008) ** 2) for slope, start in ((0.40, 0.0012), (0.0, 0.0), (-0.36, -0.0014))) * smoothstep(0.0, 0.003, outward) * smoothstep(0.0150, 0.0080, outward)
        return forehead + crow

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        ax = np.abs(x)
        tint(front * 0.38 * self.age_lines(x, ax, z), (0.420, 0.270, 0.215))
        tint(front * 0.40 * bump(ax - 0.028, z - 0.1030, 0.014, 0.0060), (0.430, 0.275, 0.255))
        tint(0.22 * smoothstep(0.04, 0.36, fractal_noise(azimuth * 4, z * 34, 4, 63)), (0.470, 0.330, 0.250))
        open_skin = 1 - 0.9 * scalp
        roughness = fractal_noise(azimuth * 26, z * 260, 3, 19)

        def tint_skin(mask, target):
            tint(mask * open_skin, target)

        paint_wound(tint_skin, self.rune_distance(azimuth, z), roughness, 0.0021)


class CaelanOutfit(AldrenOutfit):
    def __init__(self, builder, weapon):
        super().__init__(builder, weapon)
        self.leg_bulk = 0.95
        self.cape_heights = [1.545, 1.532, 1.508, 1.478, 1.430, 1.370, 1.260, 1.130, 0.970, 0.740, 0.420]
        self.arm_length, self.arm_girth = 0.560, 0.046
        self.graft_scars = [
            [(3.35, 0.135), (3.35, 0.230), (3.95, 0.290), (3.95, 0.420), (3.45, 0.475), (3.45, 0.640), (4.05, 0.700), (4.05, 0.885)],
            [(3.95, 0.340), (4.75, 0.380), (4.75, 0.470)], [(3.45, 0.560), (2.75, 0.600), (2.75, 0.780), (3.20, 0.830)],
            [(3.35, 0.185), (2.65, 0.230), (2.65, 0.330)], [(4.05, 0.760), (4.65, 0.800)],
        ]
        self.graft_sockets = [(3.95, 0.355), (3.45, 0.600), (4.05, 0.820), (2.65, 0.330), (4.75, 0.470)]

    def rest_on_sheath(self, x, y, z):
        return np.stack([x, y, z], -1)

    def torso_shape(self, theta, z, inflate=0.0):
        x, forward = super().torso_shape(theta, z, 0.0)
        reach = np.hypot(x, forward)
        scale = 0.955 + inflate / np.maximum(reach, 0.03)
        return x * scale, forward * scale

    def cloth_point(self, theta, z, lift):
        x, forward = self.torso_shape(theta, z, lift)
        return np.stack([x, -forward, np.broadcast_to(z, x.shape)], -1)

    def build(self):
        self.build_chest()
        self.build_shirt()
        self.build_jerkin()
        self.build_belts()
        self.build_shirt_tail()
        self.build_cape()
        self.build_cowl()
        self.build_bandolier()
        self.build_sleeve()
        self.build_bare_arm()
        for side, label in ((1, "L"), (-1, "R")):
            self.hand_material = "body_skin" if side > 0 else "strap"
            self.build_hand(side, label)
            self.build_leg(side, label)
        self.build_frog()

    def build_hand(self, side, label):
        Outfit.build_hand(self, side, label)

    def build_knuckles(self, side, bone, places):
        if side < 0:
            super().build_knuckles(side, bone, places)

    def build_chest(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 61), np.linspace(1.300, 1.585, 24))
        points = self.cloth_point(theta, z, -0.0110 - 0.030 * smoothstep(1.535, 1.585, z))
        ax, front = np.abs(points[..., 0]), smoothstep(0.2, 0.7, np.cos(theta))
        collar = 0.0060 * np.exp(-0.5 * ((z - 1.492 - 0.10 * ax) / 0.0070) ** 2) * smoothstep(0.012, 0.035, ax)
        sternum = 0.0045 * np.exp(-0.5 * (ax / 0.012) ** 2) * smoothstep(1.49, 1.45, z)
        points[..., 1] -= front * (collar - sternum)
        obj = self.builder.add_grid("Chest", points, self.m["body_skin"], ["chest", "neck"])
        self.builder.recalculate(obj)
        self.face_outward(obj)

    def build_shirt(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 97), np.linspace(0, 1, 24))
        top = 1.552 - 0.130 * np.exp(-((theta / 0.20) ** 2)) - 0.012 * tear_depth(theta, 3)
        z = 1.280 + (top - 1.280) * rise
        folds = 0.0022 * np.sin(theta * 13 + 2 * np.sin(z * 30))
        self.finish_cloth(self.builder.add_grid("Shirt", self.cloth_point(theta, z, -0.0025 + folds), self.m["linen"], self.torso_bones, np.stack([theta / np.pi * 7, z * 13], -1)))

    def jerkin_top(self, theta):
        return 1.506 - 0.125 * np.exp(-((theta / 0.36) ** 2)) - 0.030 * np.exp(-(((np.abs(theta) - np.pi) / 0.5) ** 2))

    def build_jerkin(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 113), np.linspace(0, 1, 70))
        z = 0.985 + (self.jerkin_top(theta) - 0.985) * rise
        obj = self.builder.add_grid("Jerkin", self.torso_point(theta, z, 0.002), self.m["cuirass"], self.torso_bones, np.stack([theta / np.pi * 6, z * 13], -1))
        self.finish_cloth(obj, 0.0045)
        around = np.linspace(-np.pi, np.pi, 97)
        rim = self.torso_point(around, self.jerkin_top(around), 0.004)
        self.builder.add_tube("JerkinRim", rim, [0.0046] * len(rim), self.m["strap"], self.torso_bones, 8, rows=170, reference=(0.01, 0.02, 1))
        for index, height in enumerate(np.linspace(1.215, 1.365, 6)):
            if index in (0, 1, 3):
                self.add_clasp(index, float(height))
            else:
                self.add_lost_clasp(index, float(height))

    def add_lost_clasp(self, index, height):
        for side in (-1, 1):
            point = self.torso_point(np.array(side * 0.115), np.array(height), 0.003)
            self.builder.add_tube(f"LooseThread.{index}.{side}", [point, point + (side * 0.004, -0.006, -0.006), point + (side * 0.009, -0.005, -0.022)], [0.0016, 0.0014, 0.0009], self.m["rope"], self.torso_bones, 8, rows=8)

    def tail_point(self, theta, fall, lift):
        spread = np.clip(fall / 0.26, 0, None) ** 0.8
        x, forward = superellipse(theta, 0.163 + lift + 0.048 * spread, 0.107 + lift + 0.054 * spread, 0.116 + lift + 0.046 * spread, 2.4)
        pleats = 1 + 0.040 * spread * np.sin(theta * 11 + 0.8 * np.sin(theta * 2))
        return np.stack([x * pleats, -forward * pleats, 1.015 - fall], -1)

    def build_shirt_tail(self):
        theta, part = np.meshgrid(np.linspace(-np.pi, np.pi, 121), np.linspace(0, 1, 14))
        for name, length, tatter, lift, material, seed in (("ShirtTail", 0.300, 0.085, -0.002, "linen", 14), ("JerkinSkirt", 0.170, 0.022, 0.0060, "cuirass", 27)):
            split = 0.55 * np.exp(-((theta / 0.20) ** 2)) if name == "JerkinSkirt" else 0.0
            fall = part * (length * (1 - split) - tatter * tear_depth(theta, seed))
            points = self.tail_point(theta, fall, lift)
            self.finish_cloth(self.builder.add_grid(name, points, self.m[material], self.skirt_weights, np.stack([theta / np.pi * 6, points[..., 2] * 13], -1)))

    def cloak_tear(self, around):
        broad = 0.5 + 0.5 * value_noise(around * 3.1 + 5, around * 0 + 2, 31)
        sharp = np.clip(value_noise(around * 13 + 9, around * 0 + 4, 37), 0, 1)
        threads = np.abs((around * 17) % 2 - 1)
        return 0.030 + 0.085 * broad + 0.230 * sharp + 0.022 * threads

    def build_cape(self):
        along = np.r_[np.linspace(0, 0.22, 24, endpoint=False), np.linspace(0.22, 1, 44)]
        grid_around, grid_along = np.meshgrid(np.linspace(-1, 1, 145), along)
        torn = grid_along * (1 - self.cloak_tear(grid_around) * grid_along**2)
        points = self.cape_point(torn, grid_around)
        obj = self.builder.add_grid("Cloak", points, self.m["cape"], self.cape_bones)
        self.face_outward(obj)
        obj.data.materials.append(self.m["lining"])
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0045, offset=-1, material_offset=1)
        self.build_cape_fastening()

    def build_cape_fastening(self):
        angles = np.linspace(-0.62, 0.62, 13)
        heights = 1.488 - 0.026 * (1 - (angles / 0.62) ** 2)
        path = np.array([self.torso_point(np.array(a), np.array(h), 0.012) for a, h in zip(angles, heights)])

        def twist(t, angle):
            return 0.0011 * np.cos(2 * angle - t * 2 * np.pi * 22)

        self.builder.add_tube("CloakCord", path, [0.0052] * len(path), self.m["rope"], ["chest"], 12, twist, rows=130, reference=(0, 0, 1))
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1) * 0.021
        for sign in (1, -1):
            point = self.torso_point(np.array(sign * 0.64), np.array(1.490), 0.016)
            normal = self.normal_at(self.torso_point, sign * 0.64, 1.470)
            self.builder.add_plate(f"EmptyBrooch.{sign}", octagon, 0.008, point, normal, (0, 0, 1), self.m["steel"], ["chest"], hole=octagon * 0.46, bevel=0.003)

    def build_cowl(self):
        theta = np.linspace(-np.pi, np.pi, 49)
        x, forward = superellipse(theta, 0.088, 0.076, 0.102, 2.1)

        def folds(t, angle):
            return 0.0050 * np.sin(angle * 3 + 2.4 * np.sin(t * 2 * np.pi * 2)) + 0.0032 * np.sin(t * 2 * np.pi * 11 + angle * 2)

        path = np.stack([x, 0.012 - forward, 1.556 - 0.024 * np.cos(theta) + 0.006 * np.sin(theta * 2)], -1)
        self.builder.add_tube("Cowl", path, [(0.0330, 0.0225)] * 49, self.m["cape"], ["chest", "neck"], 34, folds, rows=150, reference=(0, 0, 1))
        turn = np.linspace(-1.25, 1.25, 11)
        hood = np.stack([0.118 * np.sin(turn), 0.030 + 0.118 * np.cos(turn), 1.532 - 0.050 * np.cos(turn) ** 2], -1)
        thick = 0.016 + 0.034 * np.cos(turn * 1.2) ** 2
        self.builder.add_tube("HoodDown", hood, np.stack([thick * 1.15, thick * 0.80], 1), self.m["cape"], ["chest"], 34, folds, rows=70, reference=(0, 0, 1))

    def strap_path(self, at):
        angle = -0.95 + 1.95 * at
        height = 1.492 - 0.400 * at**1.05
        return angle, height

    def build_bandolier(self):
        at = np.linspace(0, 1, 40)
        angle, height = self.strap_path(at)
        centre = self.torso_point(angle, height, 0.009)
        along = np.gradient(centre, axis=0)
        along /= np.linalg.norm(along, axis=1)[:, None]
        normals = np.array([self.normal_at(self.torso_point, a, h) for a, h in zip(angle, height)])
        across = np.cross(normals, along)
        profile = [(-0.017, -0.003), (-0.017, 0.002), (0.017, 0.002), (0.017, -0.003)]
        strip = np.stack([centre + across * wide + normals * out for wide, out in profile], 1)
        self.builder.recalculate(self.builder.add_grid("Bandolier", strip, self.m["strap"], self.torso_bones, wrap=True, cap_start=True, cap_end=True))
        for index, place in enumerate((0.27, 0.38, 0.49, 0.60)):
            row = int(round(place * 39))
            down = across[row] * (1 if across[row][2] < 0 else -1)
            middle, flat = centre[row] + normals[row] * 0.0085, normals[row]
            ThrowingKnife.build_at(None, self.builder, f"BandolierKnife.{index}", middle, down, flat, self.torso_bones)
            pocket = [middle + down * 0.006, middle + down * 0.060, middle + down * 0.100]
            self.builder.add_tube(f"KnifePocket.{index}", pocket, [(0.0155, 0.0052), (0.0140, 0.0048), (0.0070, 0.0035)], self.m["jacket"], self.torso_bones, 16, rows=10, reference=tuple(flat))

    def build_sleeve(self):
        side, label, bones = -1, "R", ["upper_arm.R", "forearm.R"]
        joint = np.array([-0.19, 0.010, 1.485])
        dome = [joint + np.array([-lean, 0, rise]) for lean, rise in ((-0.012, 0.040), (-0.009, 0.035), (-0.005, 0.022), (0.0, 0.0))]
        path = np.concatenate([dome, self.arm_path(side)[1:]])
        radii = [(0.0008, 0.0008), (0.022, 0.026), (0.043, 0.049), (0.054, 0.060), (0.058, 0.064), (0.056, 0.061), (0.052, 0.056), (0.0445, 0.0475), (0.038, 0.041)]

        def creases(t, angle):
            elbow = np.exp(-0.5 * ((t - 0.58) / 0.13) ** 2)
            return 0.0045 * np.sin(t * 50 + 2.4 * np.sin(angle)) * elbow + 0.0030 * np.sin(angle * 5 + t * 10)

        self.builder.add_tube("LinenSleeve", path, radii, self.m["linen"], bones, 36, creases, rows=80)
        cuff = np.array([(side * 0.293, 0.011, 1.145), (side * 0.311, -0.005, 1.065), (side * 0.332, -0.026, 0.975)])
        self.builder.add_tube(f"Bracer.{label}", cuff, [(0.0545, 0.0575), (0.0525, 0.0550), (0.0490, 0.0510)], self.m["cuirass"], bones, 40, rows=12)
        for index, t in enumerate((0.10, 0.50, 0.90)):
            centre = cuff[0] + (cuff[2] - cuff[0]) * t
            step = (cuff[2] - cuff[0]) * 0.05
            self.builder.add_tube(f"BracerStrap.{index}", [centre - step, centre + step], [(0.0575 - 0.0055 * t, 0.0605 - 0.0065 * t)] * 2, self.m["strap"], bones, 40, rows=4)

    def wound_distance(self, t, angle):
        strokes = [[(a * self.arm_girth, along * self.arm_length) for a, along in stroke] for stroke in self.graft_scars]
        lines = polyline_distance(angle * self.arm_girth, t * self.arm_length, strokes)
        sockets = np.min([np.hypot((angle - a) * self.arm_girth, (t - along) * self.arm_length) for a, along in self.graft_sockets], axis=0)
        return np.minimum(lines, np.maximum(sockets - 0.0060, 0))

    def paint_arm(self):
        size = 1024
        t, u = np.mgrid[0:size, 0:size] / (size - 1)
        angle = u * 2 * np.pi
        around, across = np.cos(angle) * 2.2 + 5, np.sin(angle) * 2.2 + 5
        colour = WORN_SKIN * (1 + 0.16 * fractal_noise(around * 3, across * 3 + t * 22, 4, 8))[..., None]

        def tint(mask, target):
            colour[:] += (np.asarray(target) - colour) * np.clip(mask, 0, 1)[..., None]

        tint(0.28 * smoothstep(0.05, 0.40, fractal_noise(around, across + t * 8, 4, 15)), (0.500, 0.345, 0.265))
        tint(0.22 * np.exp(-0.5 * ((t - 0.57) / 0.035) ** 2) * smoothstep(-0.1, 0.8, np.sin(angle)), (0.620, 0.370, 0.300))
        paint_wound(tint, self.wound_distance(t, angle), fractal_noise(around * 14, across * 14 + t * 120, 3, 23), 0.0036)
        return self.m.make("ScarredArm", (0.4, 0.25, 0.18), 0.54, colour_map=self.m.save_image("scarred_arm_colour", colour))

    def muscle_relief(self, t, angle):
        biceps = 0.0065 * np.exp(-0.5 * ((t - 0.37) / 0.085) ** 2) * np.exp(-((np.angle(np.exp(1j * (angle - 4.55))) / 0.8) ** 2))
        triceps = 0.0055 * np.exp(-0.5 * ((t - 0.32) / 0.10) ** 2) * np.exp(-((np.angle(np.exp(1j * (angle - 1.75))) / 0.8) ** 2))
        forearm = 0.0050 * np.exp(-0.5 * ((t - 0.70) / 0.08) ** 2) * np.exp(-((np.angle(np.exp(1j * (angle - 3.4))) / 0.9) ** 2))
        elbow = 0.0040 * np.exp(-0.5 * ((t - 0.565) / 0.025) ** 2) * np.exp(-((np.angle(np.exp(1j * (angle - 1.6))) / 0.5) ** 2))
        return biceps + triceps + forearm + elbow

    def build_bare_arm(self):
        bones = ["upper_arm.L", "forearm.L"]
        joint = np.array([0.19, 0.010, 1.485])
        dome = [joint + np.array([lean, 0, rise]) for lean, rise in ((-0.010, 0.030), (-0.007, 0.026), (-0.004, 0.014), (0.002, -0.006))]
        path = np.concatenate([dome, self.arm_path(1)[1:]])
        radii = [(0.0008, 0.0008), (0.020, 0.024), (0.039, 0.044), (0.049, 0.053), (0.0525, 0.0560), (0.0450, 0.0490), (0.0385, 0.0410), (0.0405, 0.0420), (0.0270, 0.0320)]

        def muscle(t, angle):
            distance = self.wound_distance(t, angle)
            welt = 0.0016 * np.exp(-(((distance - 0.0055) / 0.0030) ** 2)) - 0.0024 * np.exp(-((distance / 0.0030) ** 2))
            return self.muscle_relief(t, angle) + welt

        rows, segments = 150, 72
        points = self.builder.tube_points(path, radii, segments, muscle, rows)
        points = np.concatenate([points, points[:, :1]], 1)
        u, v = np.meshgrid(np.linspace(0, 1, segments + 1), np.linspace(0, 1, rows))
        obj = self.builder.add_grid("BareArm", points, self.paint_arm(), bones, np.stack([u, v], -1))
        self.builder.weld(obj)
        self.builder.recalculate(obj)

        def creases(t, angle):
            return 0.0030 * np.sin(angle * 5 + t * 6) * smoothstep(0.2, 0.7, t)

        stump = [joint + np.array([lean, 0, rise]) for lean, rise in ((-0.012, 0.042), (-0.009, 0.036), (-0.004, 0.020), (0.002, -0.004), (0.018, -0.056))]
        self.add_ragged_tube("TornSleeve", stump, [(0.0008, 0.0008), (0.024, 0.028), (0.045, 0.051), (0.056, 0.061), (0.0605, 0.0650)], self.m["linen"], bones, 0.42, 21, segments=44, rows=26, displace=creases)

        def wound(t, angle):
            return 0.0020 * np.abs(np.sin(t * 15 + angle * 0.5))

        self.add_ragged_tube("WristBandage", [(0.309, -0.003, 1.076), (0.320, -0.013, 1.030), (0.334, -0.028, 0.972)], [(0.0385, 0.0400), (0.0345, 0.0380), (0.0300, 0.0355)], self.m["bandage"], ["forearm.L"], 0.06, 33, segments=40, rows=40, displace=wound)

    def build_frog(self):
        for index, reach in enumerate((0.022, 0.120)):
            band = self.weapon.mouth + self.weapon.axis * reach
            angle = float(np.arctan2(band[0], -band[1] * 1.35))
            height = 1.018 if index == 0 else 1.000
            belt = self.torso_point(np.array(angle + 0.30 * index), np.array(height), 0.016)
            self.builder.add_tube(f"Frog.{index}", [belt, (belt + band) / 2 + (0.010, -0.004, 0.002), band], [(0.0120, 0.0034)] * 3, self.m["strap"], ["hips"], 12, rows=12, reference=(0.6, -0.6, 0.5))


class CaelanVeyBuilder(KnifeFighterBuilder):
    def __init__(self):
        super().__init__("CaelanVey", Path(__file__).resolve().parent)

    def create_materials(self):
        return CaelanMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = super().create_skeleton()
        skeleton.forearm_twist = 0.5
        return skeleton

    def create_motions(self):
        return [*super().create_motions(), *seated_motions(), *rune_motions()]

    def create_weapon(self):
        return Dagger(mouth=(0.212, -0.104, 1.050), direction=(0.080, 0.600, -0.796), flat_hint=(1, 0, 0))

    def sculpt(self):
        CaelanHead(self.mesh).build()
        outfit = CaelanOutfit(self.mesh, self.weapon)
        self.cape = Cape(outfit.cape_point, self.skeleton)
        outfit.cape_bones = self.cape.weights
        outfit.build()


if __name__ == "__main__":
    try:
        CaelanVeyBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
