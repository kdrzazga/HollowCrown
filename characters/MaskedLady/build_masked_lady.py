import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import HumanoidBuilder
from common.modelling.faces import BigEyes, LongFace
from common.modelling.head import CHIN_HEIGHT
from common.modelling.masks import Masked, MaskMaterials
from common.modelling.masqueplay import lady_motions
from common.modelling.sculpting import smoothstep
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.townsfolk import DYE_READY
from GildedHandEnvoy.build_envoy import EnvoyOutfit
from Townswoman.build_townswoman import TownswomanHead


class LadyMaterials(MaskMaterials):
    def define(self):
        return super().define() | {
            "steel": self.make("LadyGold", (0.620, 0.420, 0.160), 0.28, metallic=0.95),
            "dyed": self.make("NobleDamask", (0.5, 0.5, 0.5), 0.58, normal=self.cloth_normal, colour_map=self.make_rose_damask()),
            "second": self.make("LadyBraid", (0.560, 0.390, 0.160), 0.38, metallic=0.80),
            "lining": self.make("LadyLining", (0.520, 0.430, 0.290), 0.50, normal=self.cloth_normal),
            "linen": self.make_cloth("NobleSilk", DYE_READY, 17),
            "trousers": self.make_cloth("LadyStockings", (0.300, 0.280, 0.260), 23),
            "boots": self.make("LadyShoes", (0.060, 0.035, 0.030), 0.34, normal=self.leather_normal),
            "gloves": self.make("LadyKid", (0.640, 0.600, 0.530), 0.55, normal=self.leather_normal),
            "kerchief": self.make("LadyRibbon", (0.330, 0.020, 0.026), 0.60),
        }

    def make_rose_damask(self):
        size = 512
        ys, xs = np.mgrid[0:size, 0:size] / size
        thread = np.zeros((size, size))
        for shift in (0.0, 0.5):
            x, y = (xs + shift) % 1 - 0.5, (ys + shift) % 1 - 0.5
            radius, angle = np.hypot(x, y), np.arctan2(y, x)
            for size_of_ring, petals, turn in ((0.170, 5, 0.0), (0.115, 5, 0.6), (0.062, 3, 0.2)):
                edge = size_of_ring * (1 + 0.14 * np.cos((angle + turn) * petals))
                thread = np.maximum(thread, smoothstep(0.016, 0.006, np.abs(radius - edge)))
            thread = np.maximum(thread, smoothstep(0.026, 0.016, radius))
        weave = 0.93 + 0.07 * np.sin(xs * 2 * np.pi * 64) * np.sin(ys * 2 * np.pi * 64)
        return self.save_image("rose_damask_colour", ((0.850 - 0.400 * thread) * weave)[..., None] * np.array([1.0, 0.985, 0.960]))


class CountessHead(Masked, BigEyes, TownswomanHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.colour((0.800, 0.640, 0.560), (0.400, 0.170, 0.070), (0.180, 0.360, 0.260))
        self.beard_tone = tuple(self.skin_tone)
        self.lip_colour, self.lip_strength = (0.620, 0.120, 0.130), 0.80

    def build_updo(self):
        self.build_crown_braid()
        self.build_bun(np.array([0.0, 0.094, CHIN_HEIGHT + 0.130]), 1.25)


class DowagerHead(Masked, LongFace, TownswomanHead):
    def __init__(self, builder):
        super().__init__(builder, "2")
        self.colour((0.770, 0.605, 0.520), (0.050, 0.042, 0.040), (0.200, 0.110, 0.045))
        self.beard_tone = tuple(self.skin_tone)
        self.lip_colour, self.lip_strength = (0.560, 0.130, 0.140), 0.80

    def build_updo(self):
        for side in (1, -1):
            self.build_bun(np.array([side * 0.052, 0.070, CHIN_HEIGHT + 0.165]), 0.95)

    def build_bun(self, centre, size):
        first = len(self.builder.parts)
        super().build_bun(centre, size)
        for obj, _ in self.builder.parts[first:]:
            obj.name = f"Updo.{self.variant}.Bun{'L' if centre[0] > 0 else 'R'}"


class LadyOutfit(EnvoyOutfit):
    def __init__(self, builder):
        super().__init__(builder)
        self.hand_material = "gloves"
        self.coat_width = [0.385, 0.360, 0.330, 0.302, 0.268, 0.232, 0.198, *self.coat_width[7:]]
        self.coat_front = [0.310, 0.286, 0.256, 0.228, 0.196, 0.166, 0.142, *self.coat_front[7:]]
        self.coat_back = [0.350, 0.324, 0.292, 0.262, 0.226, 0.190, 0.158, *self.coat_back[7:]]

    def build(self):
        self.build_chemise()
        self.build_dress()
        self.build_front_braid()
        self.build_collar()
        self.girdle("Belt", self.belt_height, 0.0130, 0.0090)
        self.build_necklace()
        self.build_stockings()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_sleeve(side, label)
            self.build_hand(side, label)
            self.build_shoe(side, label, 0.200, self.m["boots"])

    def build_necklace(self):
        angles = np.linspace(-0.72, 0.72, 17)
        heights = 1.440 + 0.070 * (np.abs(angles) / 0.72) ** 1.3
        for index, spot in enumerate(self.torso_point(angles, heights, 0.0090)):
            middle = abs(index - 8) < 1
            self.builder.add_stud(f"Necklace.{index}", spot, self.normal_at(self.torso_point, float(angles[index]), float(heights[index])), 0.0120 if middle else 0.0062, self.m["mask_red" if middle else "steel"], ["chest"])


class MaskedLadyBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("MaskedLady", Path(__file__).resolve().parent)
        self.mesh.detail = 0.7
        self.faces = ("1", "2")
        self.masks = tuple(f"Mask.{kind}.{face}" for kind in ("sun", "raven", "cat", "moon") for face in self.faces)
        self.separate_groups = (*self.masks, *(f"{part}.{face}" for part in ("Head", "Hair", "Updo") for face in self.faces))

    def create_materials(self):
        return LadyMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=-0.004)
        skeleton.forearm_twist = 0.5
        return skeleton

    def bake_passes(self):
        companions = {}
        for face in self.faces:
            companions |= {f"Head.{face}": [], f"Hair.{face}": [f"Head.{face}"], f"Updo.{face}": [f"Head.{face}", f"Hair.{face}"]}
        companions |= {mask: [f"Head.{mask[-1]}"] for mask in self.masks}
        return self.lone_passes(companions)

    def sculpt(self):
        for head in (CountessHead, DowagerHead):
            head(self.mesh).build()
        LadyOutfit(self.mesh).build()

    def create_motions(self):
        return lady_motions()


if __name__ == "__main__":
    try:
        MaskedLadyBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
