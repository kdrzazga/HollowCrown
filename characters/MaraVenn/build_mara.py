import sys
import traceback
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from AldrenVey.build_aldren import AldrenOutfit
from common.modelling.cape import Cape
from common.modelling.character import CrossbowHunterBuilder
from common.modelling.head import CHIN_HEIGHT, VariedHead
from common.modelling.outfit import Outfit
from common.modelling.sculpting import MaterialLibrary, bump, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.wardenplay import CallOut, WardenDraw, WardenStance, warden_moves
from common.modelling.weapons import Longsword

SHOULDER_SHIFT = -0.012


class MaraMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "mail": self.make("MailRings", (0.200, 0.205, 0.205), 0.46, metallic=0.75, normal=self.make_mail_normal()),
            "cuirass": self.make("GreenLeather", (0.058, 0.076, 0.062), 0.52, normal=self.leather_normal),
            "tabard": self.make_cloth("TabardWool", (0.375, 0.420, 0.365), 17),
            "cape": self.make_cloth("HalfCapeWool", (0.255, 0.300, 0.265), 27),
            "lining": self.make_cloth("HalfCapeLining", (0.330, 0.300, 0.235), 31),
            "trousers": self.make_cloth("HunterWool", (0.220, 0.215, 0.205), 23),
            "boots": self.make("HunterBoots", (0.034, 0.027, 0.021), 0.46, normal=self.leather_normal),
            "brass": self.make("Brass", (0.560, 0.365, 0.135), 0.34, metallic=0.95),
            "brass_dark": self.make("TarnishedBrass", (0.170, 0.115, 0.050), 0.52, metallic=0.85),
            "wood": self.make("CrossbowWalnut", (0.085, 0.045, 0.022), 0.46),
            "fletching": self.make_cloth("BoltFletching", (0.500, 0.470, 0.400), 41),
            "string": self.make("BowString", (0.420, 0.360, 0.260), 0.85),
        }

    def make_mail_normal(self):
        size = 256
        ys, xs = np.mgrid[0:size, 0:size] / size * 8
        height = np.zeros((size, size))
        for shift_x, shift_y in ((0, 0), (0.5, 0.5)):
            radius = np.hypot((xs + shift_x) % 1 - 0.5, (ys + shift_y) % 1 - 0.5)
            height = np.maximum(height, np.sqrt(np.clip(1 - ((radius - 0.36) / 0.13) ** 2, 0, 1)))
        return self.normal_from_height("mail_normal", height, 3.0)


class MaraHead(VariedHead):
    def __init__(self, builder):
        super().__init__(builder, "")
        self.texture_size = 2048
        self.skin_tone = np.array([0.700, 0.520, 0.430])
        self.ear_tone = np.array([0.64, 0.43, 0.35])
        self.hair_dark, self.hair_range = np.array([0.150, 0.095, 0.060]), np.array([0.150, 0.105, 0.072])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.215, 0.150, 0.110), (0.185, 0.125, 0.090), (0.70, 0.52, 0.43)
        self.stubble = (0.0, 0.0)
        self.hair_volume = 0.92
        self.iris_tone = np.array([0.22, 0.29, 0.22])
        self.neck_size = (0.0485, 0.040, 0.061)
        self.size = np.array([0.930, 0.955, 0.990])
        self.jowls = -0.070
        self.eye_size, self.eye_gap = 1.10, 0.0002
        self.nose_width, self.nose_out, self.nose_drop = -0.18, -0.0030, 0.0008
        self.mouth_width, self.mouth_drop = -0.06, 0.0
        self.brow_drop = -0.0026
        self.budgets |= {"Head": 13000, "Hair": 3600, "Ear": 700, "Eye": 600}

    def hairline(self, azimuth):
        angles = [0, 16, 32, 48, 60, 69, 77, 86, 93, 99, 112, 125, 150, 180]
        heights = [0.1860, 0.1845, 0.1790, 0.1650, 0.1480, 0.1290, 0.1080, 0.0960, 0.1080, 0.1230, 0.1130, 0.0820, 0.0480, 0.0400]
        return monotone_curve(angles, heights, np.degrees(np.abs(azimuth)))

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        out -= 0.0052 * bump(ax - 0.0270, z - 0.1365, 0.0200, 0.0058)
        out += 0.0030 * bump(ax - 0.0440, z - 0.0930, 0.0130, 0.0090)
        out -= 0.0028 * bump(ax - 0.0440, z - 0.0660, 0.0110, 0.0140)
        out += 0.0010 * np.clip(1 - (ax / 0.0215) ** 2, 0, 1) * bump(0 * x, z - 0.0475, 1, 0.0085)
        return out

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        ax = np.abs(x)
        tint(front * 0.16 * bump(ax - 0.030, z - 0.1030, 0.014, 0.0060), (0.470, 0.320, 0.300))
        tint(front * 0.30 * bump(ax - 0.0315, z - 0.1245, 0.0130, 0.0016), (0.16, 0.11, 0.09))
        lips = np.clip(1 - (ax / 0.0235) ** 2, 0, 1) * bump(0 * x, z - 0.0475, 1, 0.0075)
        tint(front * 0.35 * lips, (0.560, 0.300, 0.265))
        scar = np.exp(-0.5 * ((x + 0.0335 + (z - 0.130) * 0.28) / 0.0008) ** 2) * smoothstep(0.1290, 0.1340, z) * smoothstep(0.1600, 0.1540, z)
        tint(front * 0.60 * scar, (0.86, 0.68, 0.61))
        edge = self.jaw_edge(np.degrees(np.abs(azimuth)))
        sore = np.exp(-0.5 * ((z - edge - 0.0015) / 0.0030) ** 2) * smoothstep(100, 92, np.degrees(np.abs(azimuth)))
        tint(0.45 * sore, (0.560, 0.285, 0.250))

    def jaw_edge(self, turn):
        return monotone_curve([0, 14, 24, 40, 62, 80, 92, 100], [0.0300, 0.0300, 0.0350, 0.0430, 0.0500, 0.0680, 0.0760, 0.0740], turn)

    def plate_points(self, theta, z, lift):
        x, forward = self.surface(theta, z)
        scale = 1 + lift / np.maximum(np.hypot(x, forward), 0.02)
        return self.to_world(x * scale, forward * scale, z), np.degrees(np.arctan2(x, forward))

    def build(self):
        super().build()
        self.build_bun()
        self.build_jaw()
        self.build_throat()

    def build_bun(self):
        centre = np.array([0.0, 0.104, CHIN_HEIGHT + 0.118])

        def coil(t, angle):
            return 0.0032 * np.sin(angle * 5 + t * 26) * np.sin(np.pi * t)

        self.builder.add_tube("Hair..Bun", [centre + (0, -0.020, 0.004), centre + (0, -0.008, 0.002), centre + (0, 0.012, 0), centre + (0, 0.030, -0.003), centre + (0, 0.037, -0.004)], [0.022, 0.036, 0.040, 0.026, 0.004], self.hair, ["head"], 40, coil, rows=36, reference=(1, 0, 0))
        self.builder.add_tube("HairPin", [centre + (-0.058, 0.004, 0.026), centre + (0.056, 0.012, -0.024)], [0.0024, 0.0030], self.builder.materials["brass"], ["head"], 10, rows=4, reference=(0, 1, 0))
        self.builder.add_stud("HairPinHead", centre + (-0.060, 0.004, 0.027), (-1, 0, 0.4), 0.0050, self.builder.materials["brass"], ["head"])

    def build_jaw(self):
        brass, dark = self.builder.materials["brass"], self.builder.materials["brass_dark"]
        around, rise = np.meshgrid(np.linspace(-98, 98, 99), np.linspace(0, 1, 19))
        theta = np.radians(around)
        turn = np.abs(around)
        top = self.jaw_edge(turn)
        bottom = monotone_curve([0, 40, 70, 98], [-0.0100, -0.0040, 0.0140, 0.0400], turn)
        z = bottom + (top - bottom) * rise
        grooves = sum(np.exp(-0.5 * ((turn - place) / 0.9) ** 2) for place in (19, 45, 72))
        ridge = 0.0012 * np.exp(-0.5 * ((rise - 0.93) / 0.05) ** 2)
        points, _ = self.plate_points(theta, z, 0.0040 + ridge - 0.0016 * grooves)
        obj = self.builder.add_grid("JawPlate", points, brass, ["head"])
        self.orient(obj, (0, -1, 0))
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0040, offset=-1)
        for side in (1, -1):
            for index, (angle, share) in enumerate(((10, 0.22), (28, 0.28), (36, 0.80), (54, 0.25), (63, 0.80), (84, 0.50))):
                low = float(np.interp(angle, [0, 40, 70, 98], [-0.0100, -0.0040, 0.0140, 0.0400]))
                height = low + (float(self.jaw_edge(np.array(float(angle)))) - low) * share
                point, _ = self.plate_points(np.array(np.radians(side * angle)), np.array(height), 0.0044)
                self.builder.add_stud(f"JawBolt.{side}.{index}", point, (point[0], point[1], 0), 0.0034, dark, ["head"])
            hinge = np.array([side * 0.0715, 0.0090, CHIN_HEIGHT + 0.0700])
            corners = np.radians(np.arange(8) * 45 + 22.5)
            octagon = np.stack([np.cos(corners), np.sin(corners)], 1) * 0.0125
            self.builder.add_plate(f"JawHinge.{side}", octagon, 0.0080, hinge, (side, -0.15, 0), (0, 0, 1), brass, ["head"], bevel=0.002)
            self.builder.add_stud(f"JawHingeBolt.{side}", hinge + (side * 0.0042, 0, 0), (side, -0.15, 0), 0.0058, dark, ["head"])
            foot, _ = self.plate_points(np.array(np.radians(side * 46.0)), np.array(0.016), 0.0090)
            self.builder.add_tube(f"JawRod.{side}", [hinge + (side * 0.004, -0.006, -0.008), (hinge + foot) / 2 + (side * 0.006, 0, 0), foot], [0.0026, 0.0036, 0.0026], self.builder.materials["steel"], ["head"], 12, rows=14, reference=(0, 1, 0.1))

    def build_throat(self):
        materials = self.builder.materials
        weights = self.skin_weights
        for index, (low, high, reach) in enumerate(((-0.040, -0.016, 60), (-0.062, -0.037, 68), (-0.090, -0.059, 78))):
            around, rise = np.meshgrid(np.linspace(-reach, reach, 49), np.linspace(0, 1, 7))
            z = low + (high - low) * rise + 0.010 * (np.abs(around) / reach) ** 2
            points, _ = self.plate_points(np.radians(around), z, 0.0055 - 0.0016 * rise + 0.0004 * index)
            obj = self.builder.add_grid(f"ThroatPlate.{index}", points, materials["brass"], weights)
            self.orient(obj, (0, -1, 0))
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0030, offset=-1)
            for side in (1, -1):
                spot, _ = self.plate_points(np.array(np.radians(side * (reach - 7.0))), np.array((low + high) / 2 + 0.008), 0.0056)
                self.builder.add_stud(f"ThroatBolt.{side}.{index}", spot, (spot[0], spot[1], 0), 0.0034, materials["brass_dark"], weights)
        node, _ = self.plate_points(np.array(0.0), np.array(-0.050), 0.0070)
        self.builder.add_stud("ThroatRing", node, (0, -1, 0), 0.0100, materials["brass_dark"], weights)
        self.builder.add_stud("ThroatNode", node + (0, -0.0030, 0), (0, -1, 0), 0.0062, materials["leyiron"], weights)


class MaraOutfit(AldrenOutfit):
    def __init__(self, builder, weapon):
        super().__init__(builder, weapon)
        self.arm_shift = SHOULDER_SHIFT
        self.leg_bulk = 0.90
        self.cape_heights = [1.545, 1.532, 1.508, 1.478, 1.430, 1.370, 1.280, 1.170, 1.020, 0.830, 0.600]

    def torso_shape(self, theta, z, inflate=0.0):
        keys = [0.90, 0.98, 1.06, 1.14, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.560]
        width = monotone_curve(keys, [0.166, 0.164, 0.142, 0.124, 0.131, 0.150, 0.160, 0.160, 0.134, 0.086, 0.058], z) + inflate
        front = monotone_curve(keys, [0.104, 0.104, 0.094, 0.088, 0.098, 0.120, 0.126, 0.108, 0.082, 0.058, 0.046], z) + inflate
        back = monotone_curve(keys, [0.118, 0.120, 0.096, 0.084, 0.088, 0.102, 0.110, 0.108, 0.096, 0.080, 0.066], z) + inflate
        return superellipse(theta, width, front, back, 2.3)

    def torso_point(self, theta, z, lift=0.0):
        x, forward = self.torso_shape(theta, z, 0.004 + lift)
        facing = smoothstep(0.1, 0.5, np.cos(theta))
        relief = 0.010 * bump(np.abs(x) - 0.058, z - 1.372, 0.046, 0.044) - 0.004 * np.exp(-0.5 * ((z - 1.300) / 0.012) ** 2) * smoothstep(0.13, 0.08, np.abs(x))
        return np.stack([x, -(forward + relief * facing), np.broadcast_to(z, x.shape)], -1)

    def half(self, around):
        return -0.47 + 0.53 * around

    def half_cape_point(self, along, around):
        return self.cape_point(along, self.half(around))

    def build(self):
        self.build_mail()
        self.build_cuirass()
        self.build_tabard()
        self.build_belts()
        self.build_cape()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            Outfit.build_hand(self, side, label)
            self.build_leg(side, label)
        self.build_shoulder_plate()
        self.build_bolt_case()
        self.build_crossbow_sling()
        self.build_hangers()

    def build_knuckles(self, side, bone, places):
        for index, y in enumerate(places):
            self.builder.add_stud(f"Knuckle.{bone[-1]}.{index}", (side * (0.3555 + self.arm_shift), y, 0.876), (side, 0, 0.2), 0.0062, self.m["brass"], [bone])

    def build_mail(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 73), np.linspace(1.36, 1.560, 14))
        self.builder.recalculate(self.builder.add_grid("MailShirt", self.torso_point(theta, z, -0.0005), self.m["mail"], self.torso_bones, np.stack([theta / np.pi * 6, z * 13], -1)))
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 49), np.linspace(0, 1, 12))
        roll = 0.007 * np.sin(np.pi * rise) ** 0.6
        x, forward = superellipse(theta, 0.074 - 0.011 * rise + roll, 0.061 - 0.007 * rise + roll, 0.085 - 0.012 * rise + roll, 2.0)
        points = np.stack([x, -(forward - 0.010 * (1 - rise)), 1.518 + rise * (0.044 + 0.016 * (1 - np.cos(theta)))], -1)
        obj = self.builder.add_grid("MailCollar", points, self.m["mail"], ["chest", "neck"], np.stack([theta / np.pi * 3, rise * 0.8], -1))
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=-1)
        theta, drop = np.meshgrid(np.linspace(-np.pi, np.pi, 81), np.linspace(0, 1, 12))
        points = self.skirt_point(theta, drop * 0.300, 0.000, 0.012)
        obj = self.builder.add_grid("MailSkirt", points, self.m["mail"], self.skirt_weights, np.stack([theta / np.pi * 6, points[..., 2] * 13], -1))
        self.finish_cloth(obj, 0.004)

    def skirt_point(self, theta, fall, lift, pleat):
        spread = np.clip(fall / 0.30, 0, None) ** 0.8
        x, forward = superellipse(theta, 0.168 + lift + 0.046 * spread, 0.108 + lift + 0.050 * spread, 0.124 + lift + 0.044 * spread, 2.35)
        wave = 1 + pleat * np.minimum(spread, 1.2) * np.sin(theta * 12 + 0.6 * np.sin(theta * 3))
        return np.stack([x * wave, -forward * wave, 1.015 - fall], -1)

    def cuirass_top(self, theta):
        return 1.488 - 0.034 * np.exp(-((theta / 0.42) ** 2)) - 0.020 * np.exp(-(((np.abs(theta) - np.pi) / 0.5) ** 2))

    def build_cuirass(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 97), np.linspace(0, 1, 56))
        z = 0.985 + (self.cuirass_top(theta) - 0.985) * rise
        seams = sum(np.exp(-0.5 * ((np.abs(theta) - place) / 0.016) ** 2) for place in (0.0, 0.62))
        points = self.torso_point(theta, z, 0.0040 - 0.0022 * seams)
        self.finish_cloth(self.builder.add_grid("Cuirass", points, self.m["cuirass"], self.torso_bones, np.stack([theta / np.pi * 6, z * 13], -1)), 0.0045)
        around = np.linspace(-np.pi, np.pi, 81)
        rim = self.torso_point(around, self.cuirass_top(around), 0.0055)
        self.builder.add_tube("CuirassRim", rim, [0.0042] * len(rim), self.m["brass"], self.torso_bones, 8, rows=150, reference=(0.01, 0.02, 1))
        for side in (1, -1):
            for index, height in enumerate(np.linspace(1.205, 1.425, 7)):
                spot = self.torso_point(np.array(side * 0.50), np.array(float(height)), 0.0058)
                self.builder.add_stud(f"CuirassStud.{side}.{index}", spot, self.normal_at(self.torso_point, side * 0.50, float(height)), 0.0046, self.m["brass"], self.torso_bones)

    def build_tabard(self):
        for name, centre, width, length, lift in (("TabardFront", 0.0, 0.62, 0.470, 0.012), ("TabardBack", np.pi, 0.66, 0.500, 0.012)):
            across, fall = np.meshgrid(np.linspace(-1, 1, 33), np.linspace(0, 1, 24))
            theta = centre + across * width
            point = 1 - 0.09 * np.abs(across)
            points = self.skirt_point(theta, fall * length * point, lift, 0.018)
            obj = self.builder.add_grid(name, points, self.m["tabard"], self.skirt_weights, np.stack([theta * 2.2, points[..., 2] * 13], -1))
            self.finish_cloth(obj, 0.0035)
            edge = np.concatenate([points[:, 0], points[-1, 1:-1], points[::-1, -1]])
            self.builder.add_tube(f"{name}Hem", edge, [0.0034] * len(edge), self.m["cape"], self.skirt_weights, 8, rows=150, reference=(0.03, 0.02, 1))

    def build_belts(self):
        for index, (height, half, lift) in enumerate(((1.130, 0.015, 0.007), (1.010, 0.022, 0.013))):
            self.add_belt(f"Belt.{index}", height, half, lift)
            self.add_buckle(str(index), 0.0, height, lift, (0.023, 0.031)[index])

    def build_cape(self):
        along = np.r_[np.linspace(0, 0.22, 22, endpoint=False), np.linspace(0.22, 1, 40)]
        grid_around, grid_along = np.meshgrid(np.linspace(-1, 1, 77), along)
        points = self.half_cape_point(grid_along, grid_around)
        obj = self.builder.add_grid("HalfCape", points, self.m["cape"], self.cape_bones)
        self.face_outward(obj)
        obj.data.materials.append(self.m["lining"])
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=-1, material_offset=1)
        for name, edge, reference in (("Front", points[::2, 0], (0, 1, 0)), ("Spine", points[::2, -1], (0, 1, 0)), ("Hem", points[-1, ::2], (0, 0, 1))):
            self.builder.add_tube(f"HalfCape{name}", edge, [0.0040] * len(edge), self.m["brass_dark"], self.cape_bones, 8, rows=90, reference=reference)
        clasp = self.torso_point(np.array(0.60), np.array(1.472), 0.018)
        normal = self.normal_at(self.torso_point, 0.60, 1.460)
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1)
        self.builder.add_plate("HalfCapeClasp", octagon * 0.026, 0.009, clasp, normal, (0, 0, 1), self.m["brass"], ["chest"], bevel=0.003)
        self.builder.add_stud("HalfCapeClaspStud", clasp + normal * 0.004, normal, 0.0120, self.m["brass_dark"], ["chest"])

    def build_arm(self, side, label):
        bones = self.arm_sets[label]
        radii = [(0.050, 0.056), (0.055, 0.061), (0.054, 0.059), (0.046, 0.050), (0.044, 0.047), (0.038, 0.041)]

        def creases(t, angle):
            return 0.0022 * np.sin(t * 54 + 2.2 * np.sin(angle)) * np.exp(-0.5 * ((t - 0.56) / 0.11) ** 2)

        self.builder.add_tube(f"MailSleeve.{label}", self.arm_path(side), radii, self.m["mail"], bones, 36, creases, rows=72)
        shift = np.array([side * self.arm_shift, 0, 0])
        cuff = np.array([(side * 0.288, 0.014, 1.165), (side * 0.311, -0.005, 1.065), (side * 0.332, -0.026, 0.975)]) + shift
        self.builder.add_tube(f"Bracer.{label}", cuff, [(0.0505, 0.0535), (0.0480, 0.0505), (0.0425, 0.0450)], self.m["cuirass"], bones, 36, rows=12)
        for index, t in enumerate((0.06, 0.50, 0.94)):
            centre, reach = cuff[0] + (cuff[2] - cuff[0]) * t, (cuff[2] - cuff[0]) * 0.035
            size = (0.0535 - 0.0075 * t, 0.0565 - 0.0080 * t)
            self.builder.add_tube(f"BracerBand.{label}.{index}", [centre - reach, centre + reach], [size] * 2, self.m["brass"], bones, 36, rows=4)

    def build_shoulder_plate(self):
        bones = ["clavicle.R", "upper_arm.R"]
        for layer in range(4):
            spread, tilt = np.meshgrid(np.linspace(-1, 1, 27), np.linspace(0, 1, 9))
            centre = np.array([-(0.168 + layer * 0.015), 0.012, 1.444 - layer * 0.032])
            radius = 0.077 - layer * 0.001
            start, end = 1.95 - layer * 0.42, 0.60 - layer * 0.25
            lift, phi = start + (end - start) * tilt, spread * (1.25 + 0.08 * layer)
            x = centre[0] - radius * np.cos(lift) * np.cos(phi)
            y = centre[1] + radius * 1.12 * np.sin(phi) * (0.75 + 0.25 * np.cos(lift))
            z = centre[2] + radius * np.sin(lift) * (0.72 + 0.28 * np.cos(phi)) - 0.006 * np.abs(spread) ** 3
            points = np.stack([x, y, z], -1)
            obj = self.builder.add_grid(f"ShoulderPlate.{layer}", points, self.m["brass" if layer == 0 else "cuirass"], bones)
            if sum(p.normal.dot(p.center - Vector(centre)) * p.area for p in obj.data.polygons) < 0:
                obj.data.flip_normals()
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=1)
            edge = points[-1][::2]
            self.builder.add_tube(f"ShoulderEdge.{layer}", edge, [0.0038] * len(edge), self.m["brass"], bones, 8, rows=34, reference=(0, 0, 1))

    def build_bolt_case(self):
        angle = -0.66
        spot = self.torso_point(np.array(angle), np.array(0.985), 0.052)
        lean = np.array([0.16, -0.06, 1.0]) / np.linalg.norm((0.16, -0.06, 1.0))
        normal = self.normal_at(self.torso_point, angle, 1.010)
        path = [spot - lean * 0.150, spot - lean * 0.140, spot + lean * 0.060, spot + lean * 0.064]
        self.builder.add_tube("BoltCase", path, [(0.030, 0.018), (0.036, 0.022), (0.041, 0.026), (0.041, 0.026)], self.m["cuirass"], self.case_weights, 24, rows=14, reference=tuple(normal))
        self.builder.add_tube("BoltCaseRim", [spot + lean * 0.052, spot + lean * 0.066], [(0.0435, 0.0285)] * 2, self.m["brass"], self.case_weights, 24, rows=4, reference=tuple(normal))
        across = np.cross(normal, lean)
        for index, (aside, out, rise) in enumerate(((-0.026, 0.006, 0.094), (-0.013, -0.008, 0.100), (0.000, 0.007, 0.092), (0.013, -0.007, 0.101), (0.026, 0.005, 0.095))):
            base = spot + across * aside + normal * out
            self.builder.add_tube(f"CaseBolt.{index}", [base + lean * 0.030, base + lean * rise], [0.0042, 0.0042], self.m["wood"], self.case_weights, 8, rows=4)
            for turn in (0.5, 2.6, 4.7):
                vane = across * np.cos(turn) + normal * np.sin(turn)
                fletching = np.array([[base + lean * (rise - 0.034), base + lean * (rise - 0.030) + vane * 0.0090], [base + lean * (rise - 0.004), base + lean * (rise - 0.002) + vane * 0.0090]])
                obj = self.builder.add_grid(f"CaseVane.{index}.{turn}", fletching, self.m["tabard"], self.case_weights)
                self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0012, offset=0)

    def case_weights(self, points):
        share = 0.45 * smoothstep(0.99, 0.88, points[:, 2])
        return {"hips": 1 - share, "thigh.R": share}

    def build_crossbow_sling(self):
        at = np.linspace(0, 1, 34)
        angle = np.where(at < 0.5, -0.15 - 1.10 * (0.5 - at) / 0.5, -0.15 + 1.55 * (at - 0.5) / 0.5)
        height = 1.470 - 0.330 * at
        centre = self.torso_point(angle, height, 0.0105)
        along = np.gradient(centre, axis=0)
        along /= np.linalg.norm(along, axis=1)[:, None]
        normals = np.array([self.normal_at(self.torso_point, float(a), float(h)) for a, h in zip(angle, height)])
        across = np.cross(normals, along)
        strip = np.stack([centre + across * wide + normals * out for wide, out in ((-0.0135, -0.004), (-0.0135, 0.002), (0.0135, 0.002), (0.0135, -0.004))], 1)
        self.builder.recalculate(self.builder.add_grid("CrossbowSling", strip, self.m["strap"], self.torso_bones, wrap=True, cap_start=True, cap_end=True))
        for height in (1.150, 1.300):
            spot = self.torso_point(np.array(np.pi + 0.62), np.array(height), 0.012)
            self.builder.add_tube(f"SlingHook.{height}", [spot, spot + (0, 0.018, -0.010), spot + (0, 0.034, 0.006)], [0.0050, 0.0050, 0.0040], self.m["steel"], ["spine", "chest"], 10, rows=12, reference=(1, 0, 0))


class MaraVennBuilder(CrossbowHunterBuilder):
    def __init__(self):
        super().__init__("MaraVenn", Path(__file__).resolve().parent)

    def create_materials(self):
        return MaraMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=SHOULDER_SHIFT)
        skeleton.forearm_twist = 0.5
        return skeleton

    def create_draw(self):
        return WardenDraw(self.weapon.blade_length, self.girth)

    def create_stance(self):
        return WardenStance()

    def create_weapon(self):
        return Longsword(mouth=(0.222, -0.100, 1.050), direction=(0.080, 0.600, -0.796), flat_hint=(1, 0, 0))

    def create_fight_moves(self):
        return [*warden_moves(), CallOut()]

    def sculpt(self):
        MaraHead(self.mesh).build()
        outfit = MaraOutfit(self.mesh, self.weapon)
        self.cape = Cape(outfit.half_cape_point, self.skeleton, outfit.sheath_contact)
        outfit.cape_bones = self.cape.weights
        outfit.build()


if __name__ == "__main__":
    try:
        MaraVennBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
