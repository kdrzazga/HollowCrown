import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import SwordsmanBuilder
from common.modelling.crowdplay import WalkingStyle, relaxed_attitude
from common.modelling.faces import LongFace, LongNose, Receding
from common.modelling.head import CHIN_HEIGHT, VariedHead
from common.modelling.fallplay import Backward, Death, Forward
from common.modelling.knifeplay import DrawDagger, Flurry, KnifeHold, Slash, Stab, knife_guard
from common.modelling.motions import Run, Walk
from common.modelling.sculpting import bump, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.swordplay import Armed, Guard, SheatheSword
from common.modelling.townsfolk import CoifShape, TownsfolkBuilder, TownsfolkOutfit
from common.modelling.weapons import Dagger


class TownsmanHead(VariedHead):
    def __init__(self, builder, variant):
        super().__init__(builder, variant)
        self.neck_size = (0.0540, 0.045, 0.070)
        self.hair_shag = 0.0010
        self.weathering = 0.16

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        ax, red = np.abs(x), (0.720, 0.390, 0.310)
        shift_x, shift_z = self.cheek_shift()
        tint(front * self.weathering * bump(ax - 0.044 - shift_x, z - 0.086 - shift_z, 0.016, 0.013), red)
        tint(front * self.weathering * 1.2 * bump(ax, z - 0.080, 0.012, 0.009), red)
        tint(0.16 * smoothstep(0.05, 0.40, fractal_noise(azimuth * 3, z * 26, 4, int(self.variant) * 7)), (0.480, 0.330, 0.250))


class PorterHead(TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.cheekbone_form, self.cheek_span = (0.0085, 0.0545, 0.0910, 0.0150, 0.0100), 0.02
        self.skin_tone = np.array([0.690, 0.505, 0.405])
        self.ear_tone = np.array([0.635, 0.404, 0.308])
        self.hair_dark, self.hair_range = np.array([0.060, 0.044, 0.036]), np.array([0.085, 0.064, 0.050])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.105, 0.075, 0.060), (0.075, 0.052, 0.042), (0.321, 0.233, 0.187)
        self.stubble = (0.50, 0.30)
        self.iris_tone = np.array([0.17, 0.095, 0.045])
        self.size = np.array([1.035, 1.000, 0.990])
        self.jowls = 0.050
        self.eye_size, self.eye_gap = 0.93, 0.0008
        self.nose_width, self.nose_out, self.nose_drop = 0.34, 0.0020, 0.0015
        self.mouth_width = 0.07
        self.brow_drop = 0.0030
        self.beard_length = 0.0165
        self.beard_edge = (90, 74)
        self.moustache_length = 0.0070

    def relief(self, x, z):
        return super().relief(x, z) + 0.0036 * bump(np.abs(x), z - 0.1030, 0.0060, 0.0075)


class ApprenticeHead(TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "2")
        self.cheekbone_form, self.cheek_span = (0.0055, 0.0430, 0.0870, 0.0130, 0.0110), -0.01
        self.skin_tone = np.array([0.775, 0.600, 0.505])
        self.ear_tone = np.array([0.70, 0.485, 0.405])
        self.hair_dark, self.hair_range = np.array([0.420, 0.300, 0.165]), np.array([0.260, 0.205, 0.130])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.520, 0.385, 0.245), (0.440, 0.310, 0.190), (0.62, 0.45, 0.33)
        self.stubble = (0.04, 0.08)
        self.iris_tone = np.array([0.18, 0.27, 0.33])
        self.size = np.array([0.955, 0.965, 0.980])
        self.jowls = -0.070
        self.eye_size, self.eye_gap = 1.06, 0.0008
        self.nose_width, self.nose_out, self.nose_drop = 0.04, -0.0020, -0.0020
        self.mouth_width = 0.03
        self.brow_drop = -0.0020
        self.hair_volume, self.hair_shag, self.hair_floor = 1.30, 0.0085, 0.000
        self.weathering = 0.30

    def hairline(self, azimuth):
        angles = [0, 22, 42, 55, 66, 76, 86, 96, 112, 130, 180]
        heights = [0.1540, 0.1600, 0.1560, 0.1360, 0.1080, 0.0900, 0.0860, 0.1100, 0.0900, 0.0480, 0.0240]
        return monotone_curve(angles, heights, np.degrees(np.abs(azimuth))) + 0.006 * value_noise(azimuth * 11, azimuth * 0 + 5, 18) * smoothstep(180, 158, np.degrees(np.abs(azimuth)))


class ClerkHead(LongNose, Receding, TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "4")
        self.colour((0.740, 0.555, 0.455), (0.300, 0.150, 0.070), (0.160, 0.260, 0.170))
        self.stubble = (0.10, 0.12)


class GravediggerHead(LongFace, TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "5")
        self.colour((0.735, 0.580, 0.500), (0.060, 0.050, 0.046), (0.130, 0.075, 0.036))
        self.stubble = (0.36, 0.30)
        self.hair_volume = 0.60


class OldMasonHead(TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "3")
        self.cheekbone_form, self.cheek_span = (0.0095, 0.0475, 0.0995, 0.0095, 0.0070), 0.0
        self.skin_tone = np.array([0.700, 0.515, 0.425])
        self.ear_tone = np.array([0.64, 0.435, 0.350])
        self.hair_dark, self.hair_range = np.array([0.520, 0.510, 0.490]), np.array([0.260, 0.255, 0.245])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.640, 0.500, 0.430), (0.560, 0.520, 0.480), (0.60, 0.53, 0.48)
        self.stubble = (0.45, 0.30)
        self.iris_tone = np.array([0.23, 0.28, 0.31])
        self.size = np.array([0.975, 0.985, 1.015])
        self.jowls = -0.035
        self.eye_size, self.eye_gap = 0.90, -0.0004
        self.nose_width, self.nose_out, self.nose_drop = 0.26, 0.0045, 0.0050
        self.brow_drop = 0.0045
        self.beard_length = 0.0330
        self.beard_edge = (86, 68)
        self.moustache_length = 0.0090
        self.hair_volume = 0.75
        self.weathering = 0.26

    def hairline(self, azimuth):
        return super().hairline(azimuth) + 0.036 * smoothstep(62, 26, np.degrees(np.abs(azimuth)))

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z) - 0.0030 * bump(ax - 0.0440, z - 0.0640, 0.0120, 0.0150)
        for crease in (0.150, 0.159, 0.168):
            out -= 0.0012 * np.exp(-0.5 * ((z - crease - 0.002 * np.sin(x * 115)) / 0.0011) ** 2) * smoothstep(0.046, 0.030, ax)
        return out + 0.0022 * bump(ax - 0.0300, z - 0.1010, 0.0120, 0.0034)


class LongFaceCoif(LongFace, CoifShape):
    def __init__(self, builder):
        super().__init__(builder, "5")


class TownsmanHats:
    def __init__(self, builder):
        self.builder = builder
        self.centre = np.array([0.0, 0.008, CHIN_HEIGHT])
        self.angles = np.linspace(-np.pi, np.pi, 44, endpoint=False)

    def build(self):
        CoifShape(self.builder).build_coif("Coif", self.builder.materials["linen"], 2400)
        LongFaceCoif(self.builder).build_coif("Coif.5", self.builder.materials["linen"], 2400)
        self.build_felt_hat()
        self.build_cap()

    def ring(self, grow, height, shape=lambda theta: (0.0, 0.0)):
        spread, rise = shape(self.angles)
        x, forward = superellipse(self.angles, 0.0935 + grow, 0.1115 + grow, 0.1115 + grow, 2.05)
        reach = np.hypot(x, forward)
        return np.stack([x * (1 + spread / reach), -forward * (1 + spread / reach), height + rise + np.zeros_like(x)], -1) + self.centre

    def build_felt_hat(self):
        def brim(theta):
            back = smoothstep(0.1, 1.0, -np.cos(theta))
            return -0.016 * back + 0.004 * np.sin(theta * 3 + 0.6), 0.034 * back + 0.007 * np.sin(theta * 3 + 0.4) - 0.012 * smoothstep(0.2, 1.0, np.cos(theta))

        felt = self.builder.materials["felt"]
        profile = [(0.060, 0.1530, 1.0), (0.063, 0.1570, 1.0), (0.040, 0.1600, 0.70), (0.016, 0.1650, 0.22), (0.004, 0.1730, 0.0), (0.0015, 0.1880, 0.0), (-0.0020, 0.2130, 0.0), (-0.0120, 0.2370, 0.0), (-0.0310, 0.2560, 0.0), (-0.0560, 0.2660, 0.0), (-0.0800, 0.2690, 0.0), (-0.0900, 0.2690, 0.0)]
        rings = [self.ring(grow, height, lambda theta, share=share: tuple(share * part for part in brim(theta))) for grow, height, share in profile]
        obj = self.builder.add_grid("Hat", np.stack(rings), felt, ["head"], wrap=True, cap_end=True)
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0040, offset=-1)
        for index, height in enumerate((0.1770, 0.1830)):
            cord = self.ring(0.0050, height)
            self.builder.add_tube(f"HatCord.{index}", np.concatenate([cord, cord[:1]]), [0.0034] * 45, self.builder.materials["rope"], ["head"], 10, rows=100, reference=(0, 0, 1))

    def build_cap(self):
        wool = self.builder.materials["cap"]

        def slouch(theta, share):
            side = np.sin(theta - 0.5)
            return share * (0.012 * side + 0.0035 * np.sin(theta * 9 + 1.0)), share * -0.014 * side

        profile = [(-0.002, 0.1600, 0.0), (0.0050, 0.1615, 0.0), (0.0060, 0.1720, 0.0), (0.0040, 0.1830, 0.1), (0.0190, 0.1960, 0.6), (0.0250, 0.2120, 1.0), (0.0160, 0.2330, 1.0), (-0.0060, 0.2500, 0.9), (-0.0400, 0.2590, 0.7), (-0.0700, 0.2620, 0.4), (-0.0880, 0.2620, 0.2)]
        rings = [self.ring(grow, height, lambda theta, share=share: slouch(theta, share)) for grow, height, share in profile]
        obj = self.builder.add_grid("Cap", np.stack(rings), wool, ["head"], wrap=True, cap_end=True)
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0035, offset=-1)


class TownsmanOutfit(TownsfolkOutfit):
    def __init__(self, builder):
        super().__init__(builder)
        self.arm_shift = 0.010
        self.hem = 0.640
        self.coat_keys = [0.60, 0.72, 0.84, 0.94, 1.03, 1.12, 1.22, 1.33, 1.42, 1.48, 1.53, 1.56]
        self.coat_width = [0.240, 0.228, 0.212, 0.196, 0.176, 0.179, 0.188, 0.197, 0.194, 0.181, 0.122, 0.074]
        self.coat_front = [0.186, 0.176, 0.162, 0.152, 0.140, 0.146, 0.146, 0.142, 0.126, 0.104, 0.074, 0.060]
        self.coat_back = [0.190, 0.178, 0.164, 0.150, 0.130, 0.128, 0.132, 0.138, 0.137, 0.126, 0.104, 0.082]
        self.mantle_keys = [1.270, 1.320, 1.400, 1.470, 1.505, 1.530, 1.556]
        self.mantle_width = [0.348, 0.342, 0.322, 0.286, 0.244, 0.172, 0.082]
        self.mantle_front = [0.196, 0.190, 0.174, 0.148, 0.122, 0.094, 0.070]
        self.mantle_back = [0.184, 0.179, 0.166, 0.147, 0.130, 0.110, 0.084]

    def build(self):
        self.build_tunic()
        self.build_shirt_collar()
        self.girdle("Belt", self.belt_height, 0.0165, 0.012)
        self.build_pouch(-0.95, (0.040, 0.026, 0.100))
        for side, label in ((1, "L"), (-1, "R")):
            self.build_sleeve(side, label)
            self.build_hand(side, label)
            self.build_leg(side, label)
        self.build_apron()
        self.build_hood_cape()

    def neckline(self, theta):
        return 1.540 - 0.105 * np.exp(-((theta / 0.15) ** 2)) - 0.008 * np.cos(theta)

    def tunic_folds(self, theta, z):
        skirt = 0.0125 * np.sin(theta * 10 + 1.2 * np.sin(theta * 2 + 0.6)) * smoothstep(1.00, 0.66, z)
        gathers = 0.0030 * np.sin(theta * 19 + 2.0 * np.sin(theta * 3)) * np.exp(-0.5 * ((z - 1.045) / 0.040) ** 2)
        chest = 0.0036 * np.sin(theta * 6 + z * 18 + 1.5 * np.sin(z * 10)) * smoothstep(1.47, 1.30, z) * smoothstep(1.06, 1.14, z)
        blouse = 0.0080 * bump(z - 1.085, 0 * z, 0.032, 1)
        return skirt + gathers + chest + blouse

    def build_tunic(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 105), np.linspace(0, 1, 44))
        z = self.hem + (self.neckline(theta) - self.hem) * rise
        points = self.torso_point(theta, z, self.tunic_folds(theta, z))
        self.finish_cloth(self.builder.add_grid("Tunic", points, self.m["dyed"], self.coat_weights, self.cloth_uv(theta, z)), 0.0040)
        around = np.linspace(-np.pi, np.pi, 81)
        for name, edge in (("TunicHem", np.full(81, self.hem + 0.005)), ("TunicNeck", self.neckline(around))):
            rim = self.torso_point(around, edge, self.tunic_folds(around, edge) + 0.001)
            self.builder.add_tube(name, rim, [0.0040] * 81, self.m["second"], self.coat_weights, 10, rows=170, reference=(0.01, 0.02, 1))

    def build_shirt_collar(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 61), np.linspace(1.400, 1.552, 12))
        self.builder.recalculate(self.builder.add_grid("Shirt", self.torso_point(theta, z, -0.006), self.m["linen"], ["chest", "neck"], self.cloth_uv(theta, z)))
        around = np.linspace(0.26, 2 * np.pi - 0.26, 49)
        x, forward = superellipse(around, 0.077, 0.064, 0.088, 2.1)

        def creases(t, angle):
            return 0.0028 * np.sin(angle * 3 + t * 40) + 0.0016 * np.sin(t * 90)

        self.builder.add_tube("ShirtCollar", np.stack([x, 0.006 - forward, 1.568 - 0.018 * np.cos(around)], -1), [(0.0190, 0.0100)] * 49, self.m["linen"], ["chest", "neck"], 20, creases, rows=110, reference=(0, 0, 1))
        for index, height in enumerate((1.462, 1.486, 1.508)):
            ends = [self.torso_point(np.array(sign * 0.115), np.array(height + 0.005 * sign * (-1) ** index), 0.008) for sign in (-1, 1)]
            self.builder.add_tube(f"NeckLace.{index}", [ends[0], (ends[0] + ends[1]) / 2 + (0, -0.002, 0), ends[1]], [0.0021] * 3, self.m["rope"], ["chest"], 8, rows=10, reference=(0, 0, 1))

    def build_sleeve(self, side, label):
        radii = [(0.046, 0.054), (0.053, 0.059), (0.058, 0.063), (0.056, 0.061), (0.049, 0.053), (0.044, 0.048)]
        end, along = self.add_sleeve(f"Sleeve.{label}", side, label, 0.0, 0.90, radii, self.m["dyed"], side)
        self.add_band(f"SleeveHem.{label}", end - along * 0.010, along, 0.014, (0.0475, 0.0515), self.m["second"], [f"forearm.{label}"])
        wrist = self.arm_path(side)[-1]
        self.builder.add_tube(f"ShirtCuff.{label}", [end - along * 0.02, wrist, wrist + along * 0.016], [(0.0405, 0.0445), (0.0360, 0.0405), (0.0350, 0.0400)], self.m["linen"], [f"forearm.{label}"], 40, lambda t, a: 0.0016 * np.sin(a * 13), rows=10)

    def build_leg(self, side, label):
        bones = ["hips", f"thigh.{label}", f"shin.{label}"]

        def wrinkles(t, angle):
            knee = np.exp(-0.5 * ((t - 0.80) / 0.12) ** 2)
            return np.sin(t * 46 + 2.4 * np.sin(angle)) * 0.0032 * knee + 0.008 * fractal_noise(np.cos(angle) * 2 + 3, t * 10 + np.sin(angle) * 2, 3, 30 + side)

        path = [(side * 0.078, 0.004, 0.965), (side * 0.092, 0.000, 0.880), (side * 0.103, -0.004, 0.720), (side * 0.115, -0.006, 0.530), (side * 0.121, 0.008, 0.380), (side * 0.126, 0.018, 0.270)]
        self.builder.add_tube(f"Trousers.{label}", path, [(0.088, 0.104), (0.092, 0.104), (0.082, 0.090), (0.067, 0.071), (0.064, 0.069), (0.058, 0.063)], self.m["trousers"], bones, 36, wrinkles, rows=80)
        self.build_shoe(side, label, 0.320, self.m["boots"])

    def apron_point(self, across, z, lift=0.0):
        edge = monotone_curve([0.50, 0.70, 0.95, 1.06, 1.18, 1.30, 1.42], [1.15, 1.18, 1.22, 1.20, 0.92, 0.66, 0.52], z)
        theta = across * edge
        loose = smoothstep(1.00, 0.60, z)
        folds = 0.0100 * np.sin(across * 8 + 1.2 * np.sin(across * 3)) * loose
        return self.torso_point(theta, z, 0.0200 + 0.0080 * loose + 0.0130 * np.exp(-0.5 * ((z - 1.030) / 0.040) ** 2) + lift + folds)

    def build_apron(self):
        leather = self.m["apron"]
        across, rise = np.meshgrid(np.linspace(-1, 1, 61), np.linspace(0, 1, 46))
        hem = 0.555 + 0.030 * np.abs(across) ** 4
        z = hem + (1.395 - hem) * rise
        points = self.apron_point(across, z)
        self.finish_cloth(self.builder.add_grid("Apron", points, leather, self.coat_weights, np.stack([across * 0.5 + 0.5, rise], -1)), 0.0045)
        edge = np.concatenate([points[:, 0], points[-1, 1:-1], points[::-1, -1], points[0, -2:0:-1]])
        self.builder.add_tube("ApronEdge", edge, [0.0036] * len(edge), self.m["pouch"], self.coat_weights, 8, rows=280, reference=(0.03, 0.02, 1))
        for side in (1, -1):
            spot = self.apron_point(np.array(side * 0.92), np.array(1.385), 0.004)
            neck = [spot, self.torso_point(np.array(side * 0.62), np.array(1.470), 0.013), (side * 0.092, 0.000, 1.574), (side * 0.060, 0.092, 1.572), (0.0, 0.108, 1.566)]
            self.builder.add_tube(f"ApronNeck.{side}", neck, [(0.0032, 0.0105)] * 5, self.m["pouch"], ["chest"], 12, rows=44, reference=(1, 0, 0.1))
            turns = np.linspace(1.20, np.pi + 0.05, 12)
            tie = np.array([self.torso_point(np.array(side * turn), np.array(1.074), 0.018) for turn in turns])
            self.builder.add_tube(f"ApronTie.{side}", tie, [(0.0090, 0.0030)] * 12, self.m["pouch"], self.coat_weights, 10, rows=50, reference=(0, 0, 1))
            tail = [self.torso_point(np.array(np.pi), np.array(1.074), 0.024), self.torso_point(np.array(np.pi - side * 0.12), np.array(1.000), 0.036), self.torso_point(np.array(np.pi - side * 0.16), np.array(0.900), 0.036)]
            self.builder.add_tube(f"ApronTail.{side}", tail, [(0.0080, 0.0028)] * 3, self.m["pouch"], self.coat_weights, 10, rows=18, reference=(0, 1, 0.1))

    def build_hood_cape(self):
        self.add_shoulder_cloth("HoodCape", self.m["over"], lambda theta: 1.285 - 0.016 * np.cos(theta), (0.0, 0.0))
        theta = np.linspace(-np.pi, np.pi, 45)
        x, forward = superellipse(theta, 0.092, 0.074, 0.104, 2.1)
        back = smoothstep(0.1, 1.0, -np.cos(theta))

        def folds(t, angle):
            return 0.0050 * np.sin(angle * 3 + 2.5 * np.sin(t * 2 * np.pi * 2)) + 0.0030 * np.sin(t * 2 * np.pi * 7 + angle)

        path = np.stack([x * 1.05, 0.010 - forward * 1.10 + 0.020 * back, 1.560 - 0.026 * np.cos(theta) - 0.004 * back], -1)
        self.builder.add_tube("HoodCapeRoll", path, np.stack([0.026 + 0.012 * back, 0.018 + 0.016 * back], 1), self.m["over"], ["chest"], 30, folds, rows=110, reference=(0, 0, 1))
        fall = np.linspace(0, 1, 9)
        down = np.stack([0.010 * np.sin(fall * 3), 0.120 + 0.074 * np.sin(fall * 1.9), 1.588 - 0.298 * fall], -1)
        self.builder.add_tube("HoodCapePeak", down, np.stack([np.interp(fall, [0, 0.4, 0.9, 1], [0.088, 0.072, 0.026, 0.004]), np.interp(fall, [0, 0.4, 0.9, 1], [0.028, 0.030, 0.016, 0.003])], 1), self.m["over"], ["chest"], 30, lambda t, a: 0.0040 * np.sin(a * 5 + t * 5) * (1 - t), rows=34)


class TownsmanBuilder(TownsfolkBuilder, SwordsmanBuilder):
    def __init__(self):
        super().__init__("Townsman", Path(__file__).resolve().parent, ("Hat", "Cap", "Coif.5", "Coif"), ("Apron", "HoodCape"))
        self.separate_groups = (*self.separate_groups, "Scabbard")

    def create_weapon(self):
        return Dagger(mouth=(0.200, -0.075, 1.045), direction=(0.110, 0.550, -0.800), flat_hint=(1, 0, 0))

    def create_motions(self):
        draw = DrawDagger(self.weapon.blade_length, self.girth)
        armed = [Guard(knife_guard()), Armed(Walk(), KnifeHold(), "walk_armed"), Armed(Run(), KnifeHold(), "run_armed")]
        return [*super().create_motions(), *armed, draw, SheatheSword(draw), Slash(), Stab(), Flurry()]

    def create_falls(self):
        guard = self.fighting_guard()
        return [Death(guard, Backward()), Death(guard, Forward())]

    def shoulder_shift(self):
        return 0.010

    def sculpt(self):
        for head in (PorterHead, ApprenticeHead, OldMasonHead, ClerkHead, GravediggerHead):
            head(self.mesh).build()
        TownsmanHats(self.mesh).build()
        TownsmanOutfit(self.mesh).build()

    def calm_attitude(self):
        return relaxed_attitude()

    def walking_style(self):
        return WalkingStyle("", 0.92, 1.0)


if __name__ == "__main__":
    try:
        TownsmanBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
