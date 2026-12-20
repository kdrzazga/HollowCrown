import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import HumanoidBuilder
from common.modelling.faces import BigEyes, Cropped, LongFace, LongLocks, LongNose, RoughFringe, SquareHead
from common.modelling.fallplay import unarmed_deaths
from common.modelling.head import CHIN_HEIGHT, EYE_X, EYE_Z
from common.modelling.sculpting import MaterialLibrary, fractal_noise, smoothstep
from common.modelling.sickplay import sick_motions
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.townsfolk import FOLK_SKIN
from CrucibleBrother.build_brother import BrotherOutfit
from GreyingSick.ash import AshPainter, CrustGrower, solid_noise
from Townsman.build_townsman import TownsmanHead
from Townswoman.build_townswoman import TownswomanHead

SHIFT_TONE = (0.520, 0.470, 0.385)


class SickMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "body_skin": self.make("BodySkin", (0.4, 0.25, 0.18), 0.66, colour_map=self.make_cloth_colour("body_skin_colour", FOLK_SKIN, 0.07, 3)),
            "linen": self.make_cloth("SickLinen", SHIFT_TONE, 13),
            "rope": self.make_cloth("SickCord", (0.380, 0.320, 0.230), 37),
            "ash": self.make("AshCrust", (0.4, 0.4, 0.4), 0.97, normal=self.leather_normal, colour_map=self.make_ash()),
        }

    def make_ash(self):
        ys, xs = np.mgrid[0:512, 0:512] / 512
        tone = 1 + 0.40 * fractal_noise(xs * 9, ys * 9, 5, 3) + 0.22 * fractal_noise(xs * 70, ys * 70, 2, 9)
        return self.save_image("ash_colour", np.array([0.560, 0.545, 0.520]) * tone[..., None])


class Sickly:
    def sicken(self):
        self.cheek_hollow += 0.0042
        self.eye_bags += 0.0022
        self.lid_opening *= 0.94
        self.hair_volume *= 0.75

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        super().paint_marks(tint, x, azimuth, z, front, scalp)
        ax = np.abs(x)
        tint(front * 0.50 * np.exp(-0.5 * (((ax - EYE_X) / 0.017) ** 2 + ((z - EYE_Z + 0.004) / 0.012) ** 2)), (0.400, 0.270, 0.290))
        tint(front * 0.35 * np.exp(-0.5 * (((ax - 0.046) / 0.012) ** 2 + ((z - 0.064) / 0.017) ** 2)), (0.440, 0.320, 0.290))


class MillerHead(Sickly, LongNose, RoughFringe, TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.colour((0.690, 0.540, 0.460), (0.200, 0.135, 0.085), (0.170, 0.220, 0.250))
        self.sicken()
        self.stubble = (0.40, 0.30)


class LaundressHead(Sickly, BigEyes, LongLocks, TownswomanHead):
    def __init__(self, builder):
        super().__init__(builder, "2")
        self.colour((0.720, 0.570, 0.495), (0.340, 0.180, 0.085), (0.170, 0.290, 0.210))
        self.sicken()
        self.beard_tone = tuple(self.skin_tone)
        self.blush, self.lip_strength = 0.03, 0.15

    def build_updo(self):
        return


class OldSoldierHead(Sickly, SquareHead, Cropped, TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "3")
        self.colour((0.675, 0.525, 0.445), (0.330, 0.320, 0.310), (0.130, 0.080, 0.040))
        self.sicken()
        self.beard_length, self.beard_edge = 0.0150, (90, 74)


class WeaverHead(Sickly, LongFace, LongLocks, TownswomanHead):
    def __init__(self, builder):
        super().__init__(builder, "4")
        self.colour((0.700, 0.555, 0.475), (0.055, 0.045, 0.042), (0.200, 0.120, 0.050))
        self.size = self.size * (0.985, 0.965, 0.960)
        self.sicken()
        self.beard_tone = tuple(self.skin_tone)
        self.blush, self.lip_strength = 0.0, 0.15

    def build_updo(self):
        return


class SickOutfit(BrotherOutfit):
    def __init__(self, builder):
        super().__init__(builder)
        self.hem = 0.500

    def muscle_relief(self, t, angle):
        return 0.40 * super().muscle_relief(t, angle)

    def build(self):
        self.build_chest()
        self.build_shift()
        self.build_cord()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            self.build_hand(side, label)
            self.join_hand(label)
            self.build_leg(side, label)


class GreyingSickBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("GreyingSick", Path(__file__).resolve().parent)
        self.mesh.detail = 0.7
        self.heads = []
        self.faces = ("1", "2", "3", "4")
        self.separate_groups = ("Crust", *(f"{part}.{face}" for part in ("HeadCrust", "Head", "Hair") for face in self.faces))

    def create_materials(self):
        return SickMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name)
        skeleton.forearm_twist = 0.5
        return skeleton

    def create_motions(self):
        return sick_motions()

    def create_falls(self):
        return unarmed_deaths(self.motions[0])

    def sculpt(self):
        self.heads = [head(self.mesh) for head in (MillerHead, LaundressHead, OldSoldierHead, WeaverHead)]
        for head in self.heads:
            head.build()
        SickOutfit(self.mesh).build()
        self.grow_crust()

    def source(self, name):
        return next(part for part in self.mesh.parts if part[0].name == name)

    def grow_crust(self):
        grower = CrustGrower(self.mesh)
        regions = {
            "ArmAndHand.L": lambda p: solid_noise(p, 9, 3) + 0.26 * smoothstep(1.45, 1.20, p[:, 2]) - 0.35 * smoothstep(1.00, 0.93, p[:, 2]),
            "ArmAndHand.R": lambda p: solid_noise(p, 9, 5) - 0.02 - 0.5 * smoothstep(1.00, 0.93, p[:, 2]),
            "LegAndFoot.L": lambda p: solid_noise(p, 8, 8) + 0.20 * smoothstep(0.50, 0.20, p[:, 2]) - 0.4 * smoothstep(0.09, 0.03, p[:, 2]),
            "LegAndFoot.R": lambda p: solid_noise(p, 8, 12) - 0.4 * smoothstep(0.09, 0.03, p[:, 2]) + 0.04,
            "Chest": lambda p: solid_noise(p, 9, 14) + 0.16 * smoothstep(0.0, 0.10, p[:, 0]),
            "ShortSleeve.L": lambda p: solid_noise(p, 8, 19) + 0.14,
        }
        for name, region in regions.items():
            source, bones = self.source(name)
            grower.grow(f"Crust.{name}", source, bones, region, 1)
        for head in self.heads:
            for part in ("Head", "Hair"):
                source, bones = self.source(head.part_name(part))
                obj = grower.grow(f"HeadCrust.{head.variant}.{part}", source, bones, lambda points: self.face_region(points, head))
                self.mesh.simplify(obj, 2600)

    def face_region(self, points, head):
        x, y, z = points[:, 0] / head.size[0], points[:, 1], (points[:, 2] - CHIN_HEIGHT) / head.size[2]
        side = 0.34 * smoothstep(0.012, 0.055, x) - 0.40 * smoothstep(0.015, -0.020, x)
        eyes = np.exp(-0.5 * (((np.abs(x) - EYE_X) / 0.013) ** 2 + ((z - EYE_Z) / 0.010) ** 2))
        mouth = np.exp(-0.5 * ((x / 0.024) ** 2 + ((z - 0.048) / 0.012) ** 2))
        in_front = y < 0
        return solid_noise(points, 12, 20 + int(head.variant) * 9) + side + 0.02 - in_front * (1.6 * eyes + 1.1 * mouth)

    def bake_passes(self):
        companions = {"Crust": []}
        for face in self.faces:
            companions |= {f"Head.{face}": [], f"Hair.{face}": [f"Head.{face}"], f"HeadCrust.{face}": [f"Head.{face}", f"Hair.{face}"]}
        return self.lone_passes(companions)

    def weather(self):
        painter = AshPainter()
        tones = {"BodySkin": FOLK_SKIN, "SickLinen": SHIFT_TONE, "SickCord": (0.380, 0.320, 0.230)}
        tones |= {name: head.skin_tone for head in self.heads for name in (f"Skin{head.variant}", f"EarSkin{head.variant}")}
        for mesh in self.meshes:
            if "Crust" not in mesh.name:
                painter.paint(mesh, tones)


if __name__ == "__main__":
    try:
        GreyingSickBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
