import sys
import traceback
from pathlib import Path

import bmesh
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import HumanoidBuilder
from common.modelling.churchplay import church_motions
from common.modelling.faces import LongFace, LongNose
from common.modelling.head import CHIN_HEIGHT
from common.modelling.sculpting import MaterialLibrary, smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.townsfolk import DYE_READY, FOLK_SKIN, DrapeBones
from SynodMember.build_synod import SynodOutfit
from Townsman.build_townsman import TownsmanHead


class ChurchMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "robe": self.make_cloth("ChurchRobe", (0.700, 0.665, 0.590), 11),
            "under_robe": self.make_cloth("ChurchLinen", (0.780, 0.755, 0.700), 15),
            "mozzetta": self.make_cloth("RankCape", DYE_READY, 21),
            "stole": self.make_cloth("RankStole", DYE_READY, 27),
            "silver": self.make("ChurchBrass", (0.520, 0.370, 0.150), 0.36, metallic=0.95),
            "boots": self.make("ChurchShoes", (0.060, 0.040, 0.028), 0.55, normal=self.leather_normal),
            "rope": self.make_cloth("ChurchCord", (0.600, 0.540, 0.420), 37),
            "body_skin": self.make("BodySkin", (0.4, 0.25, 0.18), 0.60, colour_map=self.make_cloth_colour("body_skin_colour", FOLK_SKIN, 0.07, 3)),
            "mercy": self.make("MercyElixir", (0.560, 0.700, 0.760), 0.08),
        }


class Tonsure:
    def build(self):
        first = len(self.builder.parts)
        super().build()
        skull = next(obj for obj, _ in self.builder.parts[first:] if obj.name == self.part_name("Head"))
        self.close_crown(skull)

    def close_crown(self, skull):
        edit = bmesh.new()
        edit.from_mesh(skull.data)
        top = max(vertex.co.z for vertex in edit.verts)
        bmesh.ops.remove_doubles(edit, verts=[vertex for vertex in edit.verts if vertex.co.z > top - 0.0015], dist=0.004)
        rim = [edge for edge in edit.edges if edge.is_boundary and min(vertex.co.z for vertex in edge.verts) > top - 0.020]
        bmesh.ops.holes_fill(edit, edges=rim, sides=0)
        edit.to_mesh(skull.data)
        edit.free()

    def hair_inside(self, azimuth, z):
        crown = 0.1960 + 0.0030 * value_noise(azimuth * 14, azimuth * 0 + 4, 31) - z
        return np.minimum(super().hair_inside(azimuth, z), crown)


class AsceticHead(Tonsure, LongFace, TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.colour((0.745, 0.580, 0.495), (0.360, 0.345, 0.330), (0.230, 0.300, 0.330))
        self.stubble = (0.12, 0.14)


class CellarerHead(Tonsure, TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "2")
        self.cheekbone_form, self.cheek_span = (0.0070, 0.0430, 0.0850, 0.0170, 0.0140), 0.0
        self.skin_tone = np.array([0.780, 0.560, 0.470])
        self.ear_tone = np.array([0.710, 0.450, 0.380])
        self.hair_dark, self.hair_range = np.array([0.250, 0.130, 0.065]), np.array([0.220, 0.130, 0.070])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.420, 0.270, 0.190), (0.300, 0.170, 0.100), (0.60, 0.40, 0.31)
        self.stubble = (0.08, 0.10)
        self.iris_tone = np.array([0.17, 0.10, 0.05])
        self.neck_size = (0.0620, 0.054, 0.076)
        self.size = np.array([1.065, 1.010, 0.965])
        self.jowls, self.double_chin, self.chin_spread = 0.150, 0.0180, 0.07
        self.eye_size, self.eye_gap = 0.90, 0.0010
        self.nose_width, self.nose_out, self.nose_drop = 0.46, -0.0010, -0.0015
        self.mouth_width = 0.10
        self.weathering = 0.34


class PreacherHead(Tonsure, LongNose, TownsmanHead):
    def __init__(self, builder):
        super().__init__(builder, "3")
        self.colour((0.715, 0.540, 0.445), (0.050, 0.042, 0.038), (0.130, 0.075, 0.036))
        self.stubble = (0.30, 0.25)
        self.beard_length = 0.0120
        self.beard_edge = (88, 72)


class ChurchHats:
    def __init__(self, builder):
        self.builder = builder
        self.centre = np.array([0.0, 0.008, CHIN_HEIGHT])
        self.angles = np.linspace(-np.pi, np.pi, 72, endpoint=False)

    def build(self):
        self.build_skullcap()
        self.build_mitre()

    def ring(self, grow, height):
        x, forward = superellipse(self.angles, 0.0935 + grow, 0.1115 + grow, 0.1115 + grow, 2.05)
        return np.stack([x, -forward, height + np.zeros_like(x)], -1) + self.centre

    def build_skullcap(self):
        profile = [(-0.0190, 0.1960), (-0.0150, 0.1990), (-0.0180, 0.2110), (-0.0260, 0.2240), (-0.0400, 0.2350), (-0.0600, 0.2420), (-0.0790, 0.2450), (-0.0900, 0.2455)]
        obj = self.builder.add_grid("Skullcap", np.stack([self.ring(grow, height) for grow, height in profile]), self.builder.materials["mozzetta"], ["head"], wrap=True, cap_end=True)
        self.builder.recalculate(obj)
        self.builder.add_stud("SkullcapButton", self.centre + (0, 0, 0.2470), (0, 0, 1), 0.0060, self.builder.materials["silver"], ["head"])

    def mitre_point(self, theta, rise):
        tall = 0.060 + 0.170 * smoothstep(1.0, 0.05, np.abs(np.sin(theta)))
        x, forward = superellipse(theta, 0.1000, 0.1180, 0.1180, 2.05)
        x = x * (1 + 0.10 * np.sin(np.pi * rise * 0.8))
        forward = forward * (1 - 0.62 * rise**1.7 * tall / 0.230)
        return np.stack([x, -forward, 0.168 + tall * rise], -1) + self.centre

    def build_mitre(self):
        cloth, brass = self.builder.materials["robe"], self.builder.materials["silver"]
        theta, rise = np.meshgrid(self.angles, np.linspace(0, 1, 26))
        obj = self.builder.add_grid("Mitre", self.mitre_point(theta, rise), cloth, ["head"], wrap=True)
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0040, offset=-1)
        loop = np.append(self.angles, self.angles[0])
        for name, level, size in (("Low", 0.02, 0.0050), ("High", 0.16, 0.0038), ("Peak", 1.0, 0.0040)):
            edge = self.mitre_point(loop, np.full(73, level) * (1 if level == 1.0 else 0.060 / (0.060 + 0.170 * smoothstep(1.0, 0.05, np.abs(np.sin(loop)))) * 2.4))
            self.builder.add_tube(f"MitreBraid{name}", edge, [size] * 73, brass, ["head"], 10, rows=170, reference=(0.01, 0.02, 1))
        for side in (0.0, np.pi):
            heights = np.linspace(0.14, 0.97, 12)
            self.builder.add_tube(f"MitreRib.{side > 0}", self.mitre_point(np.full(12, side), heights) + (0, 0.003 if side else -0.003, 0), [(0.0090, 0.0030)] * 12, brass, ["head"], 10, rows=40, reference=(0, 1, 0))
        for side in (1, -1):
            top = self.mitre_point(np.array([np.pi - side * 0.22]), np.array([0.06]))[0]
            fall = [top + (0, 0.004, 0), top + (side * 0.004, 0.022, -0.080), top + (side * 0.010, 0.034, -0.170), top + (side * 0.014, 0.052, -0.250)]
            self.builder.add_tube(f"MitreRibbon.{side}", fall, [(0.0160, 0.0022)] * 4, self.builder.materials["stole"], ["head", "neck", "chest"], 12, rows=26, reference=(0, 1, 0.2))


class ChurchOutfit(SynodOutfit):
    def __init__(self, builder):
        super().__init__(builder)
        self.hand_material = "body_skin"
        self.mantle_keys = [1.180, 1.270, 1.320, 1.400, 1.470, 1.505, 1.530, 1.556]
        self.mantle_width = [0.360, 0.350, 0.342, 0.322, 0.286, 0.244, 0.172, 0.082]
        self.mantle_front = [0.204, 0.196, 0.190, 0.174, 0.148, 0.122, 0.094, 0.070]
        self.mantle_back = [0.196, 0.190, 0.184, 0.170, 0.150, 0.134, 0.112, 0.084]

    def build(self):
        super().build()
        self.build_cape()
        self.build_pendant()

    def cape_edge(self, theta):
        return 1.235 + 0.018 * np.cos(theta * 2)

    def build_cape(self):
        cloth = self.m["mozzetta"]
        self.add_shoulder_cloth("RankCape", cloth, self.cape_edge, (0.012, 0.030))
        turns = np.linspace(0.045, 2 * np.pi - 0.045, 90)
        hem = self.mantle_point(turns, self.cape_edge(turns), 0.0060 * np.sin(turns * 8 + 1.4 * np.sin(turns * 2)))
        self.builder.add_tube("RankCapeBraid", hem, [0.0046] * 90, self.m["silver"], self.arm_cover_weights, 10, rows=240, reference=(0.01, 0.02, 1))
        around = np.linspace(-np.pi, np.pi, 61)
        x, forward = superellipse(around, 0.080, 0.070, 0.092, 2.1)
        collar = np.stack([x, 0.008 - forward, 1.556 - 0.016 * np.cos(around)], -1)
        self.builder.add_tube("RankCollar", collar, [(0.0150, 0.0105)] * 61, cloth, ["chest", "neck"], 18, lambda t, a: 0.0020 * np.sin(a * 3 + 2 * np.sin(t * 12)), rows=110, reference=(0, 0, 1))
        for index, height in enumerate(np.linspace(1.270, 1.500, 7)):
            spot = self.mantle_point(np.array(0.0), np.array(float(height)), 0.004)
            self.builder.add_stud(f"CapeButton.{index}", spot, (0, -1, 0.2), 0.0062, self.m["silver"], ["chest"])

    def build_pendant(self):
        spread = np.linspace(-0.62, 0.62, 21)
        heights = 1.330 + 0.170 * (np.abs(spread) / 0.62) ** 1.2
        path = self.mantle_point(spread, heights, 0.0100)
        self.builder.add_tube("PendantChain", path, [0.0026] * 21, self.m["silver"], ["chest"], 8, lambda t, a: 0.0010 * np.sin(t * 2 * np.pi * 50 + 2 * a), rows=240, reference=(0, 0, 1))
        spot = self.mantle_point(np.array(0.0), np.array(1.300), 0.0120)
        turn = np.linspace(0, 2 * np.pi, 28, endpoint=False)
        eye = np.stack([np.cos(turn) * 0.036, np.sin(turn) * 0.036 * np.abs(np.sin(turn)) ** 0.5], -1)
        self.builder.add_plate("VeiledEye", eye, 0.0055, spot, (0, -1, 0.15), (0, 0, 1), self.m["silver"], ["chest"], bevel=0.002)
        lid = np.linspace(-0.030, 0.030, 9)
        self.builder.add_tube("VeiledEyeLid", np.stack([lid, np.full(9, spot[1] - 0.0045), spot[2] - 0.010 * (1 - (lid / 0.030) ** 2)], -1), [0.0016] * 9, self.m["boots"], ["chest"], 8, rows=22, reference=(0, 1, 0))

    def build_cord(self):
        around = np.linspace(-np.pi, np.pi, 73)
        for index, offset in enumerate((-0.008, 0.008)):
            loop = self.torso_point(around, self.belt_height + offset + 0.003 * np.sin(around * 2 + index), 0.0190)
            self.builder.add_tube(f"Cord.{index}", loop, [0.0070] * 73, self.m["rope"], self.coat_weights, 12, lambda t, a: 0.0012 * np.cos(2 * a - t * 2 * np.pi * 60), rows=230, reference=(0.01, 0.02, 1))
        end = self.hang_from_belt("VialCord", -0.85, 0.120, 0.036, 0.0040, self.m["rope"])
        glass = [(0.000, 0.0070), (-0.014, 0.0070), (-0.020, 0.0150), (-0.032, 0.0205), (-0.056, 0.0215), (-0.068, 0.0150), (-0.072, 0.0020)]
        self.builder.add_tube("MercyVial", [end + (0, 0, drop) for drop, _ in glass], [size for _, size in glass], self.m["mercy"], self.coat_weights, 22, rows=26)
        for drop, size in ((0.002, 0.0090), (-0.017, 0.0115), (-0.066, 0.0180)):
            self.builder.add_tube(f"VialMount.{drop}", [end + (0, 0, drop + 0.0035), end + (0, 0, drop - 0.0035)], [size] * 2, self.m["silver"], self.coat_weights, 18, rows=3)


class ChurchmanBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("Churchman", Path(__file__).resolve().parent)
        self.mesh.detail = 0.6
        self.followers = [DrapeBones(self.skeleton)]
        self.faces = ("1", "2", "3")
        self.headgear = ("Skullcap", "Mitre")
        self.separate_groups = (*self.headgear, *(f"{part}.{face}" for part in ("Head", "Hair") for face in self.faces))

    def create_materials(self):
        return ChurchMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=0.006)
        skeleton.forearm_twist = 0.5
        return skeleton

    def bake_passes(self):
        hair = {f"Hair.{face}": [f"Head.{face}"] for face in self.faces}
        return self.lone_passes({name: [] for name in self.headgear} | {f"Head.{face}": [] for face in self.faces} | hair)

    def sculpt(self):
        for head in (AsceticHead, CellarerHead, PreacherHead):
            head(self.mesh).build()
        ChurchHats(self.mesh).build()
        ChurchOutfit(self.mesh).build()

    def create_motions(self):
        return church_motions()


if __name__ == "__main__":
    try:
        ChurchmanBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
