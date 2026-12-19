import sys
import traceback
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import SwordsmanBuilder
from common.modelling.faces import Cropped, LongFace, SquareHead
from common.modelling.head import CHIN_HEIGHT, VariedHead
from common.modelling.outfit import Outfit
from common.modelling.sculpting import MaterialLibrary, bump, monotone_curve, smoothstep, superellipse
from common.modelling.fallplay import ShieldedBackward, ShieldedForward, fall_motions
from common.modelling.shieldplay import shield_motions
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.weapons import ArmingSword
from CrownSoldier.round_shield import RoundShield, crown_badge, shield_paint
from MaraVenn.build_mara import MaraMaterials

SHOULDER_SHIFT = 0.010


class SoldierMaterials(MaterialLibrary):
    make_mail_normal = MaraMaterials.make_mail_normal

    def define(self):
        return super().define() | {
            "mail": self.make("SoldierMail", (0.230, 0.232, 0.238), 0.44, metallic=0.80, normal=self.make_mail_normal()),
            "surcoat": self.make_cloth("SurcoatWool", (0.800, 0.800, 0.800), 13),
            "gambeson": self.make_cloth("SoldierGambeson", (0.420, 0.370, 0.290), 19),
            "trousers": self.make_cloth("SoldierHose", (0.200, 0.175, 0.150), 23),
            "boots": self.make("SoldierBoots", (0.040, 0.026, 0.018), 0.50, normal=self.leather_normal),
            "leather": self.make("SoldierLeather", (0.095, 0.048, 0.024), 0.48, normal=self.leather_normal),
            "gilt": self.make("GiltBand", (0.680, 0.440, 0.140), 0.34, metallic=0.95),
            "wood": self.make("ShieldWood", (0.130, 0.080, 0.042), 0.75),
            "shield_paint": shield_paint(self),
            "crown_badge": crown_badge(self),
        }


class SoldierHead(VariedHead):
    def __init__(self, builder, variant):
        super().__init__(builder, variant)
        self.neck_size = (0.0620, 0.052, 0.074)
        self.cheekbones, self.hollows, self.scar_at = 0.0, 0.0, None

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        out += self.cheekbones * bump(ax - self.cheekbone_form[1], z - self.cheekbone_form[2], 0.0130, 0.0090)
        return out - self.hollows * bump(ax - 0.0440, z - 0.0640, 0.0120, 0.0150)

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        shift_x, shift_z = self.cheek_shift()
        tint(front * 0.22 * bump(np.abs(x) - 0.044 - shift_x, z - 0.0820 - shift_z, 0.0170, 0.0140), (0.66, 0.34, 0.27))
        if self.scar_at:
            side, slope = self.scar_at
            scar = np.exp(-0.5 * ((x - side - (z - 0.080) * slope) / 0.0009) ** 2) * smoothstep(0.052, 0.058, z) * smoothstep(0.122, 0.112, z)
            tint(front * 0.70 * scar, (0.86, 0.64, 0.57))


class CorporalHead(SoldierHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.cheekbone_form, self.cheek_span = (0.0075, 0.0530, 0.0910, 0.0150, 0.0100), 0.01
        self.skin_tone = np.array([0.680, 0.485, 0.390])
        self.ear_tone = np.array([0.62, 0.40, 0.32])
        self.hair_dark, self.hair_range = np.array([0.120, 0.078, 0.048]), np.array([0.130, 0.090, 0.060])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.190, 0.130, 0.095), (0.140, 0.095, 0.065), (0.230, 0.160, 0.115)
        self.stubble = (0.40, 0.40)
        self.iris_tone = np.array([0.16, 0.20, 0.24])
        self.size = np.array([1.045, 1.020, 1.020])
        self.jowls, self.cheekbones, self.hollows = 0.100, 0.0030, 0.0010
        self.eye_size, self.eye_gap = 0.88, 0.0008
        self.nose_width, self.nose_out, self.nose_drop = 0.30, 0.0030, 0.0030
        self.brow_drop = 0.0040
        self.beard_length = 0.0130
        self.beard_edge = (84, 66)
        self.scar_at = (-0.040, 0.35)


class ConscriptHead(SoldierHead):
    def __init__(self, builder):
        super().__init__(builder, "2")
        self.cheekbone_form, self.cheek_span = (0.0035, 0.0470, 0.1010, 0.0100, 0.0080), -0.02
        self.skin_tone = np.array([0.765, 0.570, 0.475])
        self.ear_tone = np.array([0.71, 0.47, 0.39])
        self.hair_dark, self.hair_range = np.array([0.330, 0.215, 0.105]), np.array([0.230, 0.160, 0.085])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.470, 0.330, 0.215), (0.360, 0.235, 0.135), (0.66, 0.48, 0.38)
        self.stubble = (0.02, 0.04)
        self.iris_tone = np.array([0.20, 0.32, 0.40])
        self.size = np.array([0.945, 0.975, 1.015])
        self.jowls, self.hollows = -0.060, 0.0015
        self.eye_size, self.eye_gap = 1.06, 0.0006
        self.nose_width, self.nose_out, self.nose_drop = -0.06, -0.0020, 0.0030
        self.mouth_width, self.brow_drop = -0.04, -0.0020


class OldHandHead(SoldierHead):
    def __init__(self, builder):
        super().__init__(builder, "3")
        self.cheekbone_form, self.cheek_span = (0.0085, 0.0540, 0.1005, 0.0110, 0.0065), 0.04
        self.skin_tone = np.array([0.665, 0.485, 0.390])
        self.ear_tone = np.array([0.612, 0.388, 0.296])
        self.hair_dark, self.hair_range = np.array([0.095, 0.088, 0.084]), np.array([0.120, 0.112, 0.108])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.120, 0.100, 0.090), (0.085, 0.070, 0.064), (0.317, 0.236, 0.194)
        self.stubble = (0.12, 0.22)
        self.iris_tone = np.array([0.12, 0.070, 0.035])
        self.size = np.array([1.000, 1.030, 1.035])
        self.jowls, self.cheekbones, self.hollows = 0.030, 0.0050, 0.0030
        self.eye_size, self.eye_gap = 0.94, 0.0016
        self.nose_width, self.nose_out, self.nose_drop = 0.48, -0.0020, 0.0005
        self.mouth_width, self.brow_drop = 0.06, 0.0015
        self.moustache_length = 0.0090


class BreacherHead(SquareHead, Cropped, SoldierHead):
    def __init__(self, builder):
        super().__init__(builder, "4")
        self.colour((0.735, 0.550, 0.450), (0.045, 0.037, 0.034), (0.130, 0.075, 0.036))
        self.stubble = (0.45, 0.35)
        self.hair_volume = 0.50


class LancerHead(LongFace, SoldierHead):
    def __init__(self, builder):
        super().__init__(builder, "5")
        self.colour((0.775, 0.595, 0.505), (0.480, 0.350, 0.190), (0.200, 0.300, 0.340))
        self.stubble = (0.08, 0.10)
        self.moustache_length = 0.0055


class SoldierHeadgear:
    def __init__(self, builder):
        self.builder = builder
        self.head = SoldierHead(builder, "0")
        self.head.size = np.array([1.045, 1.030, 1.030])

    def build(self):
        self.head.build_coif("Coif", self.builder.materials["mail"], 2600)
        for head in (BreacherHead(self.builder), LancerHead(self.builder)):
            head.size = head.size * self.head.size
            head.build_coif(f"Coif.{head.variant}", self.builder.materials["mail"], 2600)
        self.build_helm()

    def shell(self, theta, height, grow):
        share = np.clip((height - 0.150) / 0.155, 0, 1)
        shrink = np.sqrt(np.clip(1 - share**1.75, 0, 1))
        x, forward = superellipse(theta, (0.099 + grow) * shrink + 0.0005, (0.119 + grow) * shrink + 0.0005, (0.116 + grow) * shrink + 0.0005, 2.1)
        return np.stack([x, 0.004 - forward, np.broadcast_to(height * 1.03 + CHIN_HEIGHT, x.shape)], -1)

    def build_helm(self):
        m = self.builder.materials
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 48, endpoint=False), np.linspace(0, 1, 18))
        helm = self.builder.add_grid("NasalHelm", self.shell(theta, 0.138 + 0.167 * np.sin(rise * np.pi / 2) ** 0.9, 0.004), m["steel"], ["head"], wrap=True, cap_end=True)
        self.builder.recalculate(helm)
        self.builder.apply_modifier(helm, "SOLIDIFY", thickness=0.0035, offset=-1)
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 48, endpoint=False), np.linspace(0, 1, 5))
        band = self.builder.add_grid("NasalHelm.Band", self.shell(theta, 0.134 + 0.027 * rise, 0.0085 + 0.0015 * np.sin(np.pi * rise)), m["gilt"], ["head"], wrap=True)
        self.builder.recalculate(band)
        self.builder.apply_modifier(band, "SOLIDIFY", thickness=0.0060, offset=-1)
        heights = np.linspace(0.160, 0.3045, 14)
        for index, angle in enumerate((0.0, np.pi / 2, np.pi, -np.pi / 2)):
            rib = np.array([self.shell(np.array(angle), np.array(float(height)), 0.0065) for height in heights])
            self.builder.add_tube(f"NasalHelm.Rib.{index}", rib, [(0.0105, 0.0030)] * len(rib), m["gilt"], ["head"], 10, rows=24, reference=(np.sin(angle), -np.cos(angle), 0.001))
        top = self.shell(np.array(0.0), np.array(0.305), 0.0)
        self.builder.add_stud("NasalHelm.Finial", top, (0, 0, 1), 0.0130, m["gilt"], ["head"])
        for index, angle in enumerate(np.linspace(0, 2 * np.pi, 16, endpoint=False) + np.pi / 16):
            self.builder.add_stud(f"NasalHelm.Rivet.{index}", self.shell(np.array(angle), np.array(0.1475), 0.0100), (np.sin(angle), -np.cos(angle), 0), 0.0040, m["steel"], ["head"])
        self.build_nasal()

    def build_nasal(self):
        height = np.linspace(0.150, 0.074, 12)
        across = np.linspace(-1, 1, 7)
        forward = monotone_curve([0.074, 0.090, 0.110, 0.135, 0.150], [0.1400, 0.1385, 0.1345, 0.1295, 0.1275], height)
        half = monotone_curve([0.074, 0.084, 0.110, 0.150], [0.0120, 0.0135, 0.0105, 0.0125], height)
        points = np.stack([np.multiply.outer(half, across), np.add.outer(-forward, 0.0050 * across**2), np.broadcast_to((height * 1.03 + CHIN_HEIGHT)[:, None], (12, 7))], -1)
        nasal = self.builder.add_grid("NasalHelm.Nasal", points, self.builder.materials["steel"], ["head"])
        self.head.orient(nasal, (0, -1, 0))
        self.builder.apply_modifier(nasal, "SOLIDIFY", thickness=0.0045, offset=-1)


class SoldierOutfit(Outfit):
    def __init__(self, builder, weapon):
        super().__init__(builder, weapon)
        self.arm_shift = SHOULDER_SHIFT
        self.leg_bulk = 1.04
        self.hand_material = "leather"

    def torso_shape(self, theta, z, inflate=0.0):
        keys = [0.90, 0.98, 1.06, 1.14, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.560]
        width = monotone_curve(keys, [0.178, 0.182, 0.176, 0.172, 0.178, 0.194, 0.202, 0.196, 0.162, 0.108, 0.078], z) + inflate
        front = monotone_curve(keys, [0.118, 0.122, 0.124, 0.124, 0.130, 0.142, 0.144, 0.130, 0.102, 0.074, 0.062], z) + inflate
        back = monotone_curve(keys, [0.124, 0.128, 0.116, 0.110, 0.116, 0.130, 0.136, 0.132, 0.116, 0.098, 0.084], z) + inflate
        return superellipse(theta, width, front, back, 2.45)

    def torso_point(self, theta, z, lift=0.0):
        x, forward = self.torso_shape(theta, z, 0.004 + lift)
        facing = smoothstep(0.1, 0.5, np.cos(theta))
        folds = 0.0030 * np.sin(theta * 13 + 1.2 * np.sin(z * 19)) * smoothstep(1.36, 1.10, z)
        relief = 0.007 * bump(np.abs(x) - 0.070, z - 1.385, 0.046, 0.038) * facing
        return np.stack([x * (1 + folds), -(forward + relief) * (1 + folds), np.broadcast_to(z, x.shape)], -1)

    def build(self):
        self.build_hauberk()
        self.build_surcoat()
        self.build_badge()
        self.build_belt()
        self.build_pouch()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            self.build_shoulder(side, label)
            self.build_hand(side, label)
            self.build_leg(side, label)
            self.build_knee(side, label)
        self.build_hangers()

    def skirt_point(self, theta, fall, lift, pleat):
        spread = np.clip(fall / 0.30, 0, None) ** 0.8
        x, forward = superellipse(theta, 0.182 + lift + 0.050 * spread, 0.124 + lift + 0.052 * spread, 0.130 + lift + 0.048 * spread, 2.4)
        wave = 1 + pleat * np.minimum(spread, 1.3) * np.sin(theta * 11 + 0.6 * np.sin(theta * 3))
        return np.stack([x * wave, -forward * wave, 1.015 - fall], -1)

    def build_hauberk(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 65), np.linspace(1.40, 1.560, 12))
        self.builder.recalculate(self.builder.add_grid("Hauberk", self.torso_point(theta, z, -0.002), self.m["mail"], self.torso_bones, np.stack([theta / np.pi * 7, z * 13], -1)))
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 49), np.linspace(0, 1, 10))
        roll = 0.008 * np.sin(np.pi * rise) ** 0.6
        x, forward = superellipse(theta, 0.094 - 0.013 * rise + roll, 0.078 - 0.008 * rise + roll, 0.100 - 0.012 * rise + roll, 2.0)
        points = np.stack([x, -(forward - 0.010 * (1 - rise)), 1.520 + rise * (0.056 + 0.012 * (1 - np.cos(theta)))], -1)
        self.finish_cloth(self.builder.add_grid("MailCollar", points, self.m["mail"], ["chest", "neck"], np.stack([theta / np.pi * 3.5, rise * 0.9], -1)), 0.005)
        theta, part = np.meshgrid(np.linspace(-np.pi, np.pi, 81), np.linspace(0, 1, 12))
        points = self.skirt_point(theta, part * 0.400, 0.000, 0.012)
        self.finish_cloth(self.builder.add_grid("HauberkSkirt", points, self.m["mail"], self.skirt_weights, np.stack([theta / np.pi * 7, points[..., 2] * 13], -1)), 0.004)

    def surcoat_top(self, theta):
        return 1.500 - 0.052 * np.exp(-((theta / 0.44) ** 2)) - 0.022 * np.exp(-(((np.abs(theta) - np.pi) / 0.5) ** 2))

    def build_surcoat(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 97), np.linspace(0, 1, 40))
        z = 0.985 + (self.surcoat_top(theta) - 0.985) * rise
        self.finish_cloth(self.builder.add_grid("Surcoat", self.torso_point(theta, z, 0.005), self.m["surcoat"], self.torso_bones, np.stack([theta / np.pi * 7, z * 13], -1)), 0.0040)
        around = np.linspace(-np.pi, np.pi, 81)
        self.builder.add_tube("SurcoatRim", self.torso_point(around, self.surcoat_top(around), 0.0065), [0.0040] * 81, self.m["gilt"], self.torso_bones, 8, rows=130, reference=(0.01, 0.02, 1))
        for half in (1, -1):
            across, part = np.meshgrid(np.linspace(0, 1, 41), np.linspace(0, 1, 22))
            slit = 0.028 + 0.115 * smoothstep(0.30, 1.0, part)
            theta = half * (slit + (np.pi - 2 * slit) * across)
            points = self.skirt_point(theta, part * 0.500, 0.011, 0.026)
            self.finish_cloth(self.builder.add_grid(f"SurcoatSkirt.{half}", points, self.m["surcoat"], self.skirt_weights, np.stack([theta / np.pi * 7, points[..., 2] * 13], -1)), 0.0040)
            edge = np.concatenate([points[:, 0], points[-1, 1:-1], points[::-1, -1]])
            self.builder.add_tube(f"SurcoatHem.{half}", edge, [0.0036] * len(edge), self.m["gilt"], self.skirt_weights, 8, rows=150, reference=(0.03, 0.02, 1))

    def build_badge(self):
        u, v = np.meshgrid(np.linspace(0, 1, 15), np.linspace(0, 1, 15))
        points = self.torso_point((u - 0.5) * 1.24, 1.215 + 0.195 * v, 0.0075)
        obj = self.builder.add_grid("SurcoatBadge", points, self.m["crown_badge"], self.torso_bones, np.stack([u, v], -1))
        if sum((p.normal * p.area for p in obj.data.polygons), Vector()).y > 0:
            obj.data.flip_normals()

    def build_belt(self):
        self.add_belt("Belt", 1.030, 0.023, 0.013, 64)
        self.add_buckle("main", 0.0, 1.030, 0.014, 0.034)
        for angle in (-1.15, -0.85, -0.55, 0.55, 0.85):
            spot = self.torso_point(np.array(angle), np.array(1.030), 0.017)
            self.builder.add_stud(f"BeltStud.{angle}", spot, self.normal_at(self.torso_point, angle, 1.030), 0.0055, self.m["gilt"], self.torso_bones)

    def build_pouch(self):
        angle = -1.10
        normal = self.normal_at(self.torso_point, angle, 1.020)
        spot = self.torso_point(np.array(angle), np.array(0.962), 0.036)
        corners = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        bag = np.stack([0.042 * np.sign(np.cos(corners)) * np.abs(np.cos(corners)) ** 0.5, 0.046 * np.sign(np.sin(corners)) * np.abs(np.sin(corners)) ** 0.5], 1)
        self.builder.add_plate("Pouch", bag, 0.036, spot, normal, (0, 0, 1), self.m["leather"], ["hips"], bevel=0.008)
        flap = [(0.044, 0.048), (0.044, 0.008), (0.024, -0.012), (-0.024, -0.012), (-0.044, 0.008), (-0.044, 0.048)]
        self.builder.add_plate("PouchFlap", flap, 0.006, spot + normal * 0.020, normal, (0, 0, 1), self.m["strap"], ["hips"])
        self.builder.add_stud("PouchStud", spot + normal * 0.024, normal, 0.006, self.m["gilt"], ["hips"])

    def build_arm(self, side, label):
        bones = self.arm_sets[label]
        path = self.arm_path(side)
        joint = np.array([side * (0.19 + self.arm_shift), 0.010, 1.485])
        dome = [joint + np.array([side * lean, 0, rise]) for lean, rise in ((-0.010, 0.030), (-0.007, 0.025), (-0.003, 0.012))]

        def creases(t, angle):
            return 0.0026 * np.sin(t * 54 + 2.2 * np.sin(angle)) * np.exp(-0.5 * ((t - 0.60) / 0.12) ** 2)

        radii = [(0.0008, 0.0008), (0.030, 0.034), (0.050, 0.056), (0.066, 0.072), (0.065, 0.069), (0.056, 0.059), (0.051, 0.054), (0.044, 0.046)]
        self.builder.add_tube(f"Sleeve.{label}", np.concatenate([dome, path[1:]]), radii, self.m["gambeson"], bones, 36, creases, rows=64)
        mail = np.concatenate([dome, path[1:4], [path[3] + (path[4] - path[3]) * 0.16]])
        sizes = [(0.0010, 0.0010), (0.034, 0.038), (0.055, 0.061), (0.072, 0.078), (0.073, 0.077), (0.068, 0.071), (0.069, 0.072)]
        self.builder.add_tube(f"MailSleeve.{label}", mail, sizes, self.m["mail"], bones, 40, creases, rows=46)
        shift = np.array([side * self.arm_shift, 0, 0])
        cuff = np.array([(side * 0.293, 0.011, 1.145), (side * 0.311, -0.005, 1.065), (side * 0.332, -0.026, 0.975)]) + shift
        self.builder.add_tube(f"Bracer.{label}", cuff, [(0.0580, 0.0610), (0.0545, 0.0570), (0.0495, 0.0515)], self.m["leather"], bones, 36, rows=10)
        for index, t in enumerate((0.10, 0.50, 0.90)):
            centre, reach = cuff[0] + (cuff[2] - cuff[0]) * t, (cuff[2] - cuff[0]) * 0.045
            size = (0.0610 - 0.0090 * t, 0.0640 - 0.0100 * t)
            self.builder.add_tube(f"BracerBand.{label}.{index}", [centre - reach, centre + reach], [size] * 2, self.m["steel"], bones, 36, rows=4)

    def build_shoulder(self, side, label):
        bones = [f"clavicle.{label}", f"upper_arm.{label}"]
        for layer in range(2):
            spread, tilt = np.meshgrid(np.linspace(-1, 1, 19), np.linspace(0, 1, 8))
            centre = np.array([side * (0.192 + layer * 0.016), 0.012, 1.444 - layer * 0.036])
            radius = 0.091 - layer * 0.001
            start, end = 1.95 - layer * 0.40, 0.50 - layer * 0.28
            lift, phi = start + (end - start) * tilt, spread * (1.20 + 0.10 * layer)
            x = centre[0] + side * radius * np.cos(lift) * np.cos(phi)
            y = centre[1] + radius * 1.12 * np.sin(phi) * (0.75 + 0.25 * np.cos(lift))
            z = centre[2] + radius * np.sin(lift) * (0.72 + 0.28 * np.cos(phi)) - 0.006 * np.abs(spread) ** 3
            points = np.stack([x, y, z], -1)
            obj = self.builder.add_grid(f"ShoulderPlate.{label}.{layer}", points, self.m["steel"], bones)
            if sum(p.normal.dot(p.center - Vector(centre)) * p.area for p in obj.data.polygons) < 0:
                obj.data.flip_normals()
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=1)
            edge = points[-1][::2]
            self.builder.add_tube(f"ShoulderEdge.{label}.{layer}", edge, [0.0040] * len(edge), self.m["gilt"], bones, 8, rows=30, reference=(0, 0, 1))

    def build_knee(self, side, label):
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1)
        cap = np.array([side * 0.116, -0.078, 0.512])
        bones = [f"thigh.{label}", f"shin.{label}"]
        self.builder.add_plate(f"KneePlate.{label}", octagon * 0.052, 0.016, cap, (0, -1, 0.08), (0, 0, 1), self.m["steel"], bones, bevel=0.007)
        self.builder.add_stud(f"KneeBoss.{label}", cap + (0, -0.008, 0), (0, -1, 0.08), 0.0220, self.m["steel"], bones)


class CrownSoldierBuilder(SwordsmanBuilder):
    def __init__(self):
        super().__init__("CrownSoldier", Path(__file__).resolve().parent)
        self.mesh.detail = self.weapon_mesh.detail = 0.7
        self.faces = ("1", "2", "3", "4", "5")
        self.separate_groups = ("Scabbard", "Coif.4", "Coif.5", "Coif", "NasalHelm", *(f"{part}.{face}" for part in ("Head", "Hair") for face in self.faces))

    def create_materials(self):
        return SoldierMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=SHOULDER_SHIFT)
        skeleton.forearm_twist = 0.5
        return skeleton

    def create_weapon(self):
        return ArmingSword(mouth=(0.240, -0.105, 1.050), direction=(0.080, 0.600, -0.796), flat_hint=(1, 0, 0))

    def create_motions(self):
        return shield_motions(self.weapon.blade_length, self.girth)

    def create_falls(self):
        return fall_motions(self.fighting_guard(), self.held_length(), (ShieldedBackward(), ShieldedForward()))

    def sculpt(self):
        for head in (CorporalHead, ConscriptHead, OldHandHead, BreacherHead, LancerHead):
            head(self.mesh).build()
        SoldierHeadgear(self.mesh).build()
        SoldierOutfit(self.mesh, self.weapon).build()
        RoundShield(self.mesh, self.skeleton).build()

    def bake_passes(self):
        return self.swappable_passes(self.faces, ("Coif", "Coif.4", "Coif.5", "NasalHelm"))


if __name__ == "__main__":
    try:
        CrownSoldierBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
