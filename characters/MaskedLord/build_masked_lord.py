import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import HumanoidBuilder
from common.modelling.faces import LongNose, SquareHead
from common.modelling.head import CHIN_HEIGHT
from common.modelling.masks import Masked, MaskMaterials
from common.modelling.masqueplay import lord_motions
from common.modelling.outfit import Outfit
from common.modelling.sculpting import smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.townsfolk import DYE_READY
from DukeOfCorvain.build_duke import DukeOutfit
from Townsman.build_townsman import TownsmanHead


class LordMaterials(MaskMaterials):
    def define(self):
        return super().define() | {
            "gold": self.make("LordGold", (0.610, 0.400, 0.140), 0.30, metallic=0.95),
            "garnet": self.make("LordGarnet", (0.180, 0.010, 0.020), 0.12),
            "brocade": self.make("NobleBrocade", (0.6, 0.55, 0.45), 0.60, normal=self.cloth_normal, colour_map=self.make_vine_brocade()),
            "cape": self.make_cloth("NobleVelvet", DYE_READY, 17),
            "ruff": self.make("LordLinen", (0.760, 0.740, 0.690), 0.85),
            "trousers": self.make_cloth("NobleHose", DYE_READY, 23),
            "boots": self.make("LordBoots", (0.040, 0.028, 0.022), 0.30, normal=self.leather_normal),
            "gloves": self.make("LordKid", (0.420, 0.370, 0.300), 0.55, normal=self.leather_normal),
            "feather": self.make("LordPlume", (0.680, 0.650, 0.580), 0.90),
        }

    def make_vine_brocade(self):
        size = 512
        ys, xs = np.mgrid[0:size, 0:size] / size
        thread = np.zeros((size, size))
        for shift in (0.0, 0.5):
            x, y = (xs + shift) % 1 - 0.5, (ys + shift) % 1 - 0.5
            stem = np.abs(x - 0.10 * np.sin(y * 2 * np.pi))
            thread = np.maximum(thread, smoothstep(0.018, 0.008, stem))
            for side in (1, -1):
                leaf_x, leaf_y = x - 0.10 * np.sin(side * np.pi / 2) - side * 0.085, y - side * 0.25
                leaf = np.hypot((leaf_x + side * leaf_y * 0.6) / 0.050, leaf_y / 0.105)
                thread = np.maximum(thread, smoothstep(1.05, 0.90, leaf) * (1 - 0.8 * smoothstep(0.35, 0.20, leaf)))
        weave = 0.94 + 0.06 * np.sin(xs * 2 * np.pi * 64) * np.sin(ys * 2 * np.pi * 64)
        return self.save_image("vine_brocade_colour", ((0.860 - 0.360 * thread) * weave)[..., None] * np.array([1.0, 0.985, 0.950]))


class CountHead(Masked, SquareHead, TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.colour((0.730, 0.560, 0.470), (0.075, 0.055, 0.045), (0.180, 0.120, 0.060))
        self.stubble = (0.22, 0.20)
        self.moustache_length = 0.0070


class HeirHead(Masked, LongNose, TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "2")
        self.colour((0.780, 0.610, 0.520), (0.480, 0.330, 0.160), (0.220, 0.330, 0.400))
        self.stubble = (0.0, 0.0)


class PlumedHat:
    def __init__(self, builder):
        self.builder = builder
        self.centre = np.array([0.0, 0.008, CHIN_HEIGHT])
        self.angles = np.linspace(-np.pi, np.pi, 96, endpoint=False)

    def ring(self, grow, height, slouch):
        aside = slouch * (0.030 * np.maximum(np.sin(self.angles), 0) + 0.0040 * np.sin(self.angles * 11))
        x, forward = superellipse(self.angles, 0.0965 + grow + aside, 0.1145 + grow + aside, 0.1145 + grow + aside, 2.05)
        return np.stack([x, -forward, height - slouch * 0.018 * np.sin(self.angles)], -1) + self.centre

    def build(self):
        velvet, gold = self.builder.materials["cape"], self.builder.materials["gold"]
        profile = [(0.0000, 0.1680, 0.0), (0.0060, 0.1690, 0.0), (0.0070, 0.1820, 0.0), (0.0040, 0.1900, 0.1), (0.0260, 0.2000, 0.6), (0.0330, 0.2150, 1.0), (0.0200, 0.2360, 1.0), (-0.0080, 0.2510, 0.9), (-0.0420, 0.2590, 0.6), (-0.0720, 0.2610, 0.3), (-0.0900, 0.2610, 0.1)]
        hat = self.builder.add_grid("Hat", np.stack([self.ring(*level) for level in profile]), velvet, ["head"], wrap=True, cap_end=True)
        self.builder.recalculate(hat)
        self.builder.apply_modifier(hat, "SOLIDIFY", thickness=0.0035, offset=-1)
        band = self.ring(0.0085, 0.1755, 0.0)
        self.builder.add_tube("HatBand", np.concatenate([band, band[:1]]), [(0.0042, 0.0042)] * 97, gold, ["head"], 10, lambda t, a: 0.0009 * np.sin(t * 500 + a), rows=170, reference=(0, 0, 1))
        root = self.centre + np.array([-0.0960, -0.0450, 0.1800])
        self.builder.add_stud("HatBrooch", root, (-0.9, -0.5, 0), 0.0120, gold, ["head"])
        self.build_plume(root)

    def build_plume(self, root):
        along = np.linspace(0, 1, 34)
        spine = root + np.stack([-0.022 * np.sin(along * 2.6), 0.250 * along, 0.105 * np.sin(along * 2.5) - 0.030 * along**3], -1)
        rows = []
        for across in np.linspace(-1, 1, 13):
            width = 0.032 * np.sin(np.pi * np.clip(along * 0.93 + 0.05, 0, 1)) ** 0.6
            barbs = 1 + 0.16 * value_noise(along * 34, np.full(34, across * 2 + 5), 8)
            droop = -0.014 * across**2
            rows.append(spine + np.stack([-0.35 * width * np.abs(across), 0.25 * width * across, width * across * barbs + droop], -1))
        feather = self.builder.add_grid("HatPlume", np.stack(rows), self.builder.materials["feather"], ["head"])
        self.builder.apply_modifier(feather, "SOLIDIFY", thickness=0.0030, offset=0)
        self.builder.add_tube("HatQuill", spine, np.linspace(0.0034, 0.0008, 34), self.builder.materials["gold"], ["head"], 8, rows=40)


class LordOutfit(DukeOutfit):
    def __init__(self, builder):
        super().__init__(builder, None)

    def build(self):
        self.build_torso()
        self.build_belts()
        self.build_skirt()
        self.build_ruff()
        self.build_chain()
        self.build_wings()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            Outfit.build_hand(self, side, label)
            self.build_leg(side, label)

    def build_chain(self):
        angles = np.linspace(-0.80, 0.80, 25)
        heights = 1.375 + 0.105 * (np.abs(angles) / 0.80) ** 1.35
        path = self.torso_point(angles, heights, 0.0120)
        self.builder.add_tube("LordChain", path, [0.0028] * 25, self.m["gold"], ["chest"], 8, lambda t, a: 0.0011 * np.sin(t * 2 * np.pi * 46 + 2 * a), rows=240, reference=(0, 0, 1))
        spot = self.torso_point(np.array(0.0), np.array(1.352), 0.0130)
        self.builder.add_stud("LordPendant", spot, self.normal_at(self.torso_point, 0.0, 1.352), 0.0160, self.m["garnet"], ["chest"])

    def build_wings(self):
        for side, label in ((1, "L"), (-1, "R")):
            path = self.arm_path(side)
            start, along = path[0] + (path[1] - path[0]) * 0.10, path[1] - path[0]
            turn = np.linspace(0, 2 * np.pi, 49)
            along = along / np.linalg.norm(along)
            ahead = np.array([0.0, -1.0, 0.0])
            aside = np.cross(along, ahead)
            loop = start + 0.072 * np.cos(turn)[:, None] * ahead + 0.068 * np.sin(turn)[:, None] * aside
            self.builder.add_tube(f"ShoulderRoll.{label}", loop, [(0.0150, 0.0180)] * 49, self.m["cape"], self.arm_sets[label], 16, lambda t, a: 0.0035 * np.cos(t * 2 * np.pi * 14), rows=150, reference=tuple(along))


class MaskedLordBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("MaskedLord", Path(__file__).resolve().parent)
        self.mesh.detail = 0.7
        self.faces = ("1", "2")
        self.masks = tuple(f"Mask.{kind}.{face}" for kind in ("sun", "raven", "cat", "moon") for face in self.faces)
        self.separate_groups = ("Hat", *self.masks, *(f"{part}.{face}" for part in ("Head", "Hair") for face in self.faces))

    def create_materials(self):
        return LordMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name)
        skeleton.forearm_twist = 0.5
        return skeleton

    def bake_passes(self):
        companions = {"Hat": []}
        for face in self.faces:
            companions |= {f"Head.{face}": [], f"Hair.{face}": [f"Head.{face}"]}
        companions |= {mask: [f"Head.{mask[-1]}"] for mask in self.masks}
        return self.lone_passes(companions)

    def sculpt(self):
        for head in (CountHead, HeirHead):
            head(self.mesh).build()
        PlumedHat(self.mesh).build()
        LordOutfit(self.mesh).build()

    def create_motions(self):
        return lord_motions()


if __name__ == "__main__":
    try:
        MaskedLordBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
