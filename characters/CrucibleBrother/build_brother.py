import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from AldrenVey.build_aldren import AldrenHead
from CaelanVey.build_caelan import CaelanOutfit
from common.modelling.character import HumanoidBuilder, OcclusionBaker
from common.modelling.outfit import Outfit
from common.modelling.sculpting import MaterialLibrary, MeshBuilder, bump, monotone_curve, smoothstep, value_noise
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.vatplay import vat_motions
from CrucibleBrother.vat import CrucibleVat
from Fisherwoman.build_fisherwoman import FisherOutfit

VAT_SKIN = np.array([0.735, 0.565, 0.470])


class BrotherMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "body_skin": self.make("BodySkin", (0.4, 0.25, 0.18), 0.52, colour_map=self.make_cloth_colour("body_skin_colour", VAT_SKIN, 0.05, 3)),
            "linen": self.make_cloth("VatLinen", (0.690, 0.670, 0.610), 13),
            "rope": self.make_cloth("VatCord", (0.480, 0.420, 0.320), 37),
            "brass": self.make("VatBrass", (0.400, 0.280, 0.120), 0.40, metallic=0.9),
            "iron": self.make("VatIron", (0.060, 0.058, 0.062), 0.52, metallic=0.8),
            "glass": self.make_glass(),
        }

    def make_glass(self):
        glass = self.make("VatGlass", (0.420, 0.620, 0.540), 0.06)
        shader = next(node for node in glass.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        shader.inputs["Alpha"].default_value = 0.22
        return glass


class BrotherHead(AldrenHead):
    def __init__(self, builder):
        super().__init__(builder)
        self.eye_glow = 0.0

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        tint(self.rune_lines(azimuth, z)[0] * 0.35 * (1 - scalp), (0.560, 0.420, 0.370))
        return None


class BrotherOutfit(CaelanOutfit):
    def __init__(self, builder):
        super().__init__(builder, None)
        self.hand_material = "body_skin"
        self.hem = 0.560

    def build(self):
        self.build_chest()
        self.build_shift()
        self.build_cord()
        self.build_tag()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            self.build_hand(side, label)
            self.join_hand(label)
            self.build_leg(side, label)

    def build_knuckles(self, side, bone, places):
        return

    def shift_weights(self, points):
        return FisherOutfit.coat_weights(self, points)

    def shift_lift(self, theta, z):
        skirt = 0.066 * smoothstep(1.02, 0.62, z)
        folds = 0.0120 * np.sin(theta * 9 + 1.2 * np.sin(theta * 2 + 0.6)) * smoothstep(1.00, 0.66, z)
        gathers = 0.0035 * np.sin(theta * 18 + 2.0 * np.sin(theta * 3)) * np.exp(-0.5 * ((z - 1.035) / 0.045) ** 2)
        loose = 0.0040 * np.sin(theta * 5 + z * 17 + 1.5 * np.sin(z * 11)) * smoothstep(1.47, 1.30, z) * smoothstep(1.05, 1.14, z)
        return 0.010 + skirt + folds + gathers + loose + 0.007 * bump(z - 1.085, 0 * z, 0.030, 1)

    def neckline(self, theta):
        return 1.520 - 0.075 * np.exp(-((theta / 0.55) ** 2))

    def build_shift(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 121), np.linspace(0, 1, 56))
        hem = self.hem + 0.008 * value_noise(np.cos(theta) * 3 + 5, np.sin(theta) * 3 + 5, 7)
        z = hem + (self.neckline(theta) - hem) * rise
        points = self.cloth_point(theta, z, self.shift_lift(theta, z))
        self.finish_cloth(self.builder.add_grid("Shift", points, self.m["linen"], self.shift_weights, np.stack([theta / np.pi * 7, z * 13], -1)), 0.0035)
        around = np.linspace(-np.pi, np.pi, 121)
        edge = self.neckline(around)
        self.builder.add_tube("ShiftNeck", self.cloth_point(around, edge, self.shift_lift(around, edge) - 0.001), [0.0042] * 121, self.m["linen"], self.shift_weights, 10, rows=170, reference=(0.01, 0.02, 1))

    def build_cord(self):
        around = np.linspace(-np.pi, np.pi, 73)
        twist = lambda t, a: 0.0011 * np.cos(2 * a - t * 2 * np.pi * 60)
        self.builder.add_tube("WaistCord", self.cloth_point(around, 1.035 + 0.004 * np.sin(around * 2), 0.021), [0.0062] * 73, self.m["rope"], ["hips", "spine"], 12, twist, rows=220, reference=(0.01, 0.02, 1))
        knot = self.cloth_point(np.array(0.12), np.array(1.035), 0.026)
        self.builder.add_tube("WaistKnot", [knot + (-0.013, 0, 0.003), knot, knot + (0.013, 0, -0.003)], [0.0080, 0.0125, 0.0080], self.m["rope"], ["hips"], 14, rows=10, reference=(0, 0, 1))
        for index, (angle, length) in enumerate(((0.08, 0.200), (0.17, 0.160))):
            heights = np.linspace(1.030, 1.030 - length, 8)
            turn = np.full(8, angle)
            self.builder.add_tube(f"WaistEnd.{index}", self.cloth_point(turn, heights, self.shift_lift(turn, heights) + 0.019), [0.0054] * 8, self.m["rope"], self.shift_weights, 12, lambda t, a: 0.0010 * np.cos(2 * a - t * 2 * np.pi * 12), rows=60, reference=(1, 0, 0))

    def build_tag(self):
        angles = np.linspace(-0.95, 0.95, 21)
        heights = 1.400 + 0.130 * (np.abs(angles) / 0.95) ** 1.2
        path = self.cloth_point(angles, heights, self.shift_lift(angles, heights) + 0.006 - 0.070 * smoothstep(0.81, 0.90, np.abs(angles)))
        self.builder.add_tube("TagCord", path, [0.0020] * 21, self.m["rope"], ["chest"], 8, rows=90, reference=(0, 0, 1))
        normal = self.normal_at(self.cloth_at_chest, 0.0, 1.375)
        spot = self.cloth_at_chest(np.array(0.0), np.array(1.375)) + normal * 0.008
        corner = [(-0.014, -0.022), (0.014, -0.022), (0.017, -0.018), (0.017, 0.018), (0.010, 0.026), (-0.010, 0.026), (-0.017, 0.018), (-0.017, -0.018)]
        self.builder.add_plate("VatTag", corner, 0.0035, spot, normal, (0, 0, 1), self.m["brass"], ["chest"])
        for index, (x, tall) in enumerate(((-0.008, 0.011), (-0.002, 0.011), (0.004, 0.011), (0.009, 0.006))):
            stroke = [(-0.0011, -tall), (0.0011, -tall), (0.0011, tall), (-0.0011, tall)]
            self.builder.add_plate(f"TagStroke.{index}", stroke, 0.0016, spot + normal * 0.0024 + (x, 0, 0), normal, (0, 0, 1), self.m["strap"], ["chest"], bevel=0.0003)

    def cloth_at_chest(self, theta, z):
        return self.cloth_point(theta, z, self.shift_lift(theta, z))

    def build_arm(self, side, label):
        bones = [f"upper_arm.{label}", f"forearm.{label}"]
        mirror = np.array([side, 1, 1])
        path = self.arm_path(1)
        path[0] += (0, 0, -0.009)
        radii = [(0.041, 0.046), (0.0500, 0.0535), (0.0430, 0.0470), (0.0370, 0.0395), (0.0390, 0.0405), (0.0265, 0.0315)]
        points = self.builder.tube_points(path, radii, 44, self.muscle_relief, 80) * mirror
        self.builder.recalculate(self.builder.add_grid(f"BareArm.{label}", points, self.m["body_skin"], bones, wrap=True, cap_start=True, cap_end=True))
        stump = np.array([*(path[0] - (reach, 0, 0.005) for reach in (0.046, 0.044, 0.034)), path[0], path[1], path[1] + (path[2] - path[1]) * 0.45, path[1] + (path[2] - path[1]) * 0.90])
        creases = lambda t, angle: 0.0040 * np.sin(angle * 5 + t * 6 + side) * smoothstep(0.2, 0.7, t)
        self.add_ragged_tube(f"ShortSleeve.{label}", stump * mirror, [(0.0008, 0.0008), (0.028, 0.034), (0.043, 0.051), (0.049, 0.056), (0.057, 0.062), (0.0610, 0.0670), (0.0660, 0.0730)], self.m["linen"], bones, 0.05, 21 + side, 44, 30, creases)

    def join_hand(self, label):
        pieces = [obj for obj, _ in self.builder.parts if obj.name in (f"BareArm.{label}", f"Glove.{label}")]
        bones = [f"{bone}.{label}" for bone in ("upper_arm", "forearm", "hand", "fingers", "fingertips", "thumb")]
        self.fuse(f"ArmAndHand.{label}", pieces, self.m["body_skin"], bones, 0.0027, 2)

    def build_leg(self, side, label):
        bones = ["hips", f"thigh.{label}", f"shin.{label}"]

        def muscle(t, angle):
            forward = np.sin(angle) * self.front_sign(side)
            knee = 0.0060 * np.exp(-0.5 * ((t - 0.475) / 0.030) ** 2) * smoothstep(0.3, 1.0, forward)
            calf = 0.0150 * np.exp(-0.5 * ((t - 0.640) / 0.080) ** 2) * smoothstep(0.0, 1.0, -forward)
            hollow = 0.0040 * np.exp(-0.5 * ((t - 0.500) / 0.035) ** 2) * smoothstep(0.2, 1.0, -forward)
            return knee + calf - hollow

        path = [(side * 0.080, 0.004, 0.960), (side * 0.096, 0.000, 0.860), (side * 0.104, -0.003, 0.700), (side * 0.114, -0.004, 0.530), (side * 0.118, 0.006, 0.400), (side * 0.124, 0.016, 0.260), (side * 0.130, 0.024, 0.120), (side * 0.131, 0.026, 0.060)]
        shin = self.builder.add_tube(f"BareLeg.{label}", path, [(0.082, 0.094), (0.082, 0.092), (0.068, 0.074), (0.053, 0.057), (0.050, 0.053), (0.043, 0.047), (0.033, 0.037), (0.034, 0.040)], self.m["body_skin"], bones, 40, muscle, rows=110)
        self.build_bare_foot(side, label, shin)

    def front_sign(self, side):
        points = self.builder.tube_points([(0, 0, 1), (0, 0, 0.5), (0, 0, 0)], [1, 1, 1], 4, None, 3)
        return -np.sign(points[1, 1, 1])

    def build_bare_foot(self, side, label, leg):
        bones = ["hips", f"thigh.{label}", f"shin.{label}", f"foot.{label}"]
        skin = self.m["body_skin"]
        ankle = self.builder.add_tube("ankle", [(side * 0.130, 0.024, 0.150), (side * 0.130, 0.025, 0.100), (side * 0.131, 0.022, 0.045)], [(0.034, 0.038), (0.034, 0.040), (0.032, 0.044)], skin, bones, 28)
        path = [(side * 0.130, 0.076, 0.032), (side * 0.130, 0.058, 0.034), (side * 0.131, 0.020, 0.040), (side * 0.133, -0.040, 0.040), (side * 0.138, -0.095, 0.030), (side * 0.142, -0.135, 0.022), (side * 0.143, -0.152, 0.019)]
        sole = self.builder.add_tube("foot", path, [(0.016, 0.018), (0.029, 0.030), (0.033, 0.038), (0.036, 0.037), (0.043, 0.026), (0.043, 0.018), (0.034, 0.012)], skin, bones, 28, reference=(0, 0, 1))
        toes = []
        for across, length, radius in ((-0.031, 0.206, 0.0125), (-0.0095, 0.203, 0.0090), (0.0070, 0.196, 0.0085), (0.0225, 0.186, 0.0080), (0.0360, 0.173, 0.0075)):
            x = side * (0.142 + across)
            toes.append(self.builder.add_tube("toe", [(x, -0.125, 0.020), (x, -0.150, 0.019), (x, 0.012 - length, 0.016), (x, -length, 0.013)], [radius, radius, radius, radius * 0.55], skin, bones, 14))
        self.fuse(f"LegAndFoot.{label}", [leg, ankle, sole, *toes], skin, bones, 0.0034, 4)


class CrucibleBrotherBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("CrucibleBrother", Path(__file__).resolve().parent)
        self.vat_mesh = MeshBuilder(self.materials)
        self.vat = CrucibleVat(self.vat_mesh)

    def create_materials(self):
        return BrotherMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name)
        skeleton.forearm_twist = 0.5
        return skeleton

    def sculpt(self):
        BrotherHead(self.mesh).build()
        BrotherOutfit(self.mesh).build()

    def create_motions(self):
        return vat_motions()

    def save(self):
        self.vat.build()
        vat = self.assemble(self.vat_mesh.parts, self.vat.name, skinned=False)[0]
        OcclusionBaker().bake([vat], hidden=self.meshes)
        self.export_glb(self.vat.name, [vat], animated=False)
        vat.hide_render = True
        super().save()


if __name__ == "__main__":
    try:
        CrucibleBrotherBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
