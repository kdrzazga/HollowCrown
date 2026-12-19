import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import HumanoidBuilder
from common.modelling.head import CHIN_HEIGHT
from common.modelling.robes import RobedOutfit
from common.modelling.sculpting import MaterialLibrary, bump, monotone_curve, smoothstep, superellipse
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.synodplay import synod_motions
from common.modelling.townsfolk import DYE_READY


class SynodMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "robe": self.make_cloth("SynodRobe", (0.105, 0.095, 0.115), 11),
            "under_robe": self.make_cloth("SynodUnderRobe", (0.330, 0.315, 0.300), 15),
            "veil": self.make_cloth("DuskVeil", (0.200, 0.172, 0.228), 21),
            "stole": self.make_cloth("OfficeStole", DYE_READY, 27),
            "silver": self.make("TarnishedSilver", (0.560, 0.555, 0.530), 0.30, metallic=0.95),
            "gloves": self.make("SynodGloves", (0.030, 0.026, 0.030), 0.48, normal=self.leather_normal),
            "boots": self.make("SynodShoes", (0.030, 0.026, 0.026), 0.50, normal=self.leather_normal),
            "rope": self.make_cloth("SynodCord", (0.500, 0.480, 0.440), 37),
        }


class SynodVeil:
    def __init__(self, builder):
        self.builder = builder
        self.cloth = builder.materials["veil"]
        self.silver = builder.materials["silver"]
        self.heights = [-0.270, -0.180, -0.130, -0.090, -0.040, 0.020, 0.080, 0.130, 0.175, 0.200, 0.225, 0.246, 0.258]
        self.width = [0.190, 0.186, 0.172, 0.150, 0.118, 0.100, 0.096, 0.094, 0.0900, 0.0850, 0.0750, 0.0560, 0.0260]
        self.front = [0.172, 0.162, 0.154, 0.147, 0.139, 0.131, 0.126, 0.119, 0.1115, 0.1030, 0.0890, 0.0640, 0.0300]
        self.back = [0.174, 0.168, 0.162, 0.154, 0.138, 0.126, 0.121, 0.119, 0.1165, 0.1090, 0.0950, 0.0700, 0.0320]
        self.top = 0.258

    def build(self):
        self.build_cloth()
        self.build_circlet()

    def veil_point(self, theta, height, lift=0.0):
        width, front, back = (monotone_curve(self.heights, size, height) + lift for size in (self.width, self.front, self.back))
        x, forward = superellipse(theta, width, front, back, 2.1)
        facing = smoothstep(0.2, 0.8, np.cos(theta))
        face = 0.0075 * bump(x, height - 0.088, 0.0110, 0.0170) + 0.0035 * bump(np.abs(x) - 0.030, height - 0.136, 0.0200, 0.0080) - 0.0040 * bump(np.abs(x) - 0.031, height - 0.112, 0.0140, 0.0100) + 0.0035 * bump(x, height - 0.020, 0.018, 0.012)
        return np.stack([x, 0.004 - forward - face * facing, height + CHIN_HEIGHT], -1)

    def folds(self, theta, height):
        loose = smoothstep(0.150, -0.140, height)
        return 0.0085 * np.sin(theta * 11 + 1.3 * np.sin(theta * 2 + 0.4)) * loose * (1 - 0.75 * smoothstep(0.55, 0.95, np.cos(theta)) * smoothstep(-0.02, 0.04, height))

    def hem(self, theta):
        turn = np.abs(theta)
        return monotone_curve([0, 0.45, 0.95, 1.45, 1.75, 2.30, np.pi], [-0.265, -0.225, -0.125, -0.078, -0.078, -0.130, -0.235], turn)

    def weights(self, points):
        head = smoothstep(1.500, 1.620, points[:, 2])
        return {"head": head, "chest": 1 - head}

    def build_cloth(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 145), np.linspace(0, 1, 84))
        height = self.hem(theta) + (self.top - self.hem(theta)) * rise
        points = self.veil_point(theta, height, self.folds(theta, height))
        centre = np.array([0.0, 0.004, CHIN_HEIGHT + self.top + 0.004])
        crown = [points[-1] + (centre - points[-1]) * share + (0, 0, 0.001 * np.sin(share * np.pi)) for share in (0.15, 0.45, 0.8, 1.0)]
        points = np.concatenate([points, np.stack(crown)])
        rows = np.linspace(0, 8, len(points))[:, None] * np.ones(145)
        obj = self.builder.add_grid("Veil", points, self.cloth, self.weights, np.stack([np.tile(theta[0] / np.pi * 7, (len(points), 1)), rows], -1))
        self.builder.weld(obj)
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0026, offset=-1)
        turn = np.linspace(-np.pi, np.pi, 145)
        edge = self.hem(turn)
        self.builder.add_tube("VeilHem", self.veil_point(turn, edge, self.folds(turn, edge)), [0.0030] * 145, self.silver, self.weights, 8, rows=260, reference=(0.02, 0.01, 1))

    def build_circlet(self):
        theta = np.linspace(-np.pi, np.pi, 96, endpoint=False)
        band = np.stack([self.veil_point(theta, np.full(96, height), lift) for height, lift in ((0.158, 0.000), (0.158, 0.0055), (0.178, 0.0060), (0.178, 0.000))])
        self.builder.recalculate(self.builder.add_grid("Circlet", band, self.silver, ["head"], wrap=True))
        for index in range(9):
            turn = (index - 4) * 0.36
            foot = self.veil_point(np.array(turn), np.array(0.176), 0.0040)
            tall = 0.030 + 0.022 * np.cos(turn * 0.9) ** 2
            tip = foot + (0.010 * np.sin(turn), -0.010 * np.cos(turn), tall)
            self.builder.add_tube(f"CircletPoint.{index}", [foot, (foot + tip) / 2, tip], [(0.0065, 0.0030), (0.0042, 0.0026), (0.0008, 0.0008)], self.silver, ["head"], 10, rows=10, reference=(0, 1, 0.1))


class SynodOutfit(RobedOutfit):
    def __init__(self, builder):
        super().__init__(builder)
        self.hand_material = "gloves"
        self.belt_height = 1.040
        self.coat_keys = [0.04, 0.30, 0.55, 0.80, 0.94, 1.04, 1.14, 1.24, 1.34, 1.42, 1.48, 1.53, 1.56]
        self.coat_width = [0.290, 0.268, 0.244, 0.214, 0.192, 0.172, 0.174, 0.180, 0.186, 0.182, 0.168, 0.114, 0.072]
        self.coat_front = [0.270, 0.240, 0.210, 0.172, 0.150, 0.132, 0.132, 0.135, 0.136, 0.124, 0.102, 0.074, 0.060]
        self.coat_back = [0.290, 0.258, 0.224, 0.184, 0.156, 0.130, 0.126, 0.128, 0.134, 0.132, 0.122, 0.104, 0.082]

    def coat_weights(self, points):
        weights = super().coat_weights(points)
        for label in "LR":
            spared = 0.5 * weights[f"shin.{label}"]
            weights[f"shin.{label}"] = weights[f"shin.{label}"] - spared
            weights[f"thigh.{label}"] = weights[f"thigh.{label}"] + spared
        return weights

    def build(self):
        self.build_robe(self.m["robe"], self.m["silver"], 0.065, lambda theta: np.full_like(theta, 1.556))
        self.build_stole()
        self.build_cord()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_sleeve(side, label)
            self.build_hand(side, label)
            self.build_shoe(side, label, 0.180, self.m["boots"])

    def build_sleeve(self, side, label):
        self.builder.add_tube(f"UnderSleeve.{label}", self.arm_path(side)[3:], [(0.0440, 0.0470), (0.0400, 0.0430), (0.0360, 0.0400)], self.m["under_robe"], [f"forearm.{label}"], 28, lambda t, a: 0.0018 * np.sin(t * 50), rows=30)
        radii = [(0.050, 0.055), (0.057, 0.062), (0.064, 0.070), (0.075, 0.086), (0.090, 0.112)]
        end, along = self.add_wide_sleeve(f"WideSleeve.{label}", side, label, [0.20, 0.40, 0.58, 0.76, 0.93], radii, self.m["robe"])
        self.add_sleeve_rim(f"SleeveRim.{label}", side, label, end, along, radii[-1], self.m["silver"])

    def stole_point(self, side, across, height):
        centre = 0.074 - 0.018 * smoothstep(1.30, 1.50, height)
        x = side * (centre + across * 0.032)
        theta = np.arcsin(np.clip(x / monotone_curve(self.coat_keys, self.coat_width, height), -1, 1))
        lift = 0.0130 + 0.0110 * smoothstep(1.00, 0.70, height) + 0.35 * self.robe_folds(theta, height)
        return self.torso_point(theta, height, lift)

    def build_stole(self):
        for side in (1, -1):
            across, rise = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 60))
            height = 0.420 + (1.500 - 0.420) * rise
            points = self.stole_point(side, across, height)
            obj = self.builder.add_grid(f"Stole.{side}", points, self.m["stole"], self.coat_weights, np.stack([across * 0.5, height * 13], -1))
            self.builder.recalculate(obj)
            self.face_outward(obj)
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0040, offset=-1)
            edge = np.concatenate([points[::-1, 0], points[0, 1:-1], points[:, -1]])
            self.builder.add_tube(f"StoleEdge.{side}", edge, [0.0030] * len(edge), self.m["silver"], self.coat_weights, 8, rows=220, reference=(0.3, 1, 0.1))
            for index, (height, size) in enumerate(((0.520, 0.020), (0.600, 0.013))):
                spot = self.stole_point(side, np.array(0.0), np.array(height))
                normal = self.normal_at(self.torso_point, side * 0.30, height)
                corners = np.array([(0, 1.5), (0.7, 0), (0, -1.5), (-0.7, 0)])
                self.builder.add_plate(f"StoleMark.{side}.{index}", corners * size, 0.004, spot + normal * 0.002, normal, (0, 0, 1), self.m["silver"], self.coat_weights)

    def build_cord(self):
        around = np.linspace(-np.pi, np.pi, 73)
        for index, offset in enumerate((-0.008, 0.008)):
            loop = self.torso_point(around, self.belt_height + offset + 0.003 * np.sin(around * 2 + index), 0.0190)
            self.builder.add_tube(f"Cord.{index}", loop, [0.0070] * 73, self.m["rope"], self.coat_weights, 12, lambda t, a: 0.0012 * np.cos(2 * a - t * 2 * np.pi * 60), rows=230, reference=(0.01, 0.02, 1))
        end = self.hang_from_belt("BellCord", 0.95, 0.170, 0.034, 0.0045, self.m["rope"])
        profile = [(0.000, 0.0040), (-0.006, 0.0120), (-0.016, 0.0170), (-0.036, 0.0200), (-0.052, 0.0250), (-0.060, 0.0310), (-0.063, 0.0300)]
        self.builder.add_tube("Bell", [end + (0, 0, drop) for drop, _ in profile], [radius for _, radius in profile], self.m["silver"], self.coat_weights, 26, rows=24)
        self.builder.add_tube("BellClapper", [end + (0, 0, -0.050), end + (0, 0, -0.064), end + (0, 0, -0.076)], [0.0030, 0.0035, 0.0070], self.m["silver"], self.coat_weights, 12, rows=10)


class SynodMemberBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("SynodMember", Path(__file__).resolve().parent)

    def create_materials(self):
        return SynodMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=0.006)
        skeleton.forearm_twist = 0.5
        return skeleton

    def sculpt(self):
        SynodVeil(self.mesh).build()
        SynodOutfit(self.mesh).build()

    def create_motions(self):
        return synod_motions()


if __name__ == "__main__":
    try:
        SynodMemberBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
