import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.cape import Cape
from common.modelling.character import SwordsmanBuilder
from common.modelling.faces import EggHead, LongNose, Receding
from common.modelling.graftwork import graft_moves
from common.modelling.sculpting import MaterialLibrary, smoothstep
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.wardenplay import WardenDraw, WardenStance, warden_moves
from common.modelling.weapons import Longsword
from CrownSoldier.build_crown_soldier import SoldierHead
from LanternWarden.grafts import GraftLines
from LanternWarden.lantern import LanternHelm
from LanternWarden.warden_outfit import WardenOutfit
from MaraVenn.build_mara import MaraMaterials

SHOULDER_SHIFT = 0.014


class WardenMaterials(MaterialLibrary):
    make_mail_normal = MaraMaterials.make_mail_normal

    def define(self):
        return super().define() | {
            "plate": self.make("WardenPlate", (0.560, 0.580, 0.620), 0.28, metallic=1.0),
            "helm": self.make("HelmPlate", (0.640, 0.655, 0.690), 0.46, metallic=0.85),
            "brass": self.make("LanternBrass", (0.600, 0.400, 0.150), 0.32, metallic=0.95),
            "mail": self.make("WardenMail", (0.200, 0.205, 0.215), 0.44, metallic=0.80, normal=self.make_mail_normal()),
            "cape": self.make_cloth("WardenCape", (0.150, 0.195, 0.330), 27),
            "lining": self.make_cloth("WardenLining", (0.330, 0.360, 0.430), 31),
            "tabard": self.make_cloth("WardenTabard", (0.165, 0.215, 0.365), 17),
            "trousers": self.make_cloth("WardenHose", (0.120, 0.125, 0.150), 23),
            "boots": self.make("WardenBoots", (0.026, 0.024, 0.026), 0.44, normal=self.leather_normal),
            "gauntlet": self.make("GauntletLeather", (0.038, 0.034, 0.036), 0.46, normal=self.leather_normal),
            "hollow": self.make("HelmHollow", (0.004, 0.004, 0.005), 0.95),
            "wax": self.make("CandleWax", (0.620, 0.540, 0.380), 0.60),
            "flame": self.make("CandleFlame", (0.800, 0.400, 0.080), 0.80, emission=(1.000, 0.520, 0.120)),
            "wardlight": self.make("WardLight", (0.050, 0.200, 0.600), 0.40, emission=(0.060, 0.380, 1.000)),
        }


class SternHead(SoldierHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.cheekbone_form, self.cheek_span = (0.0100, 0.0490, 0.1015, 0.0080, 0.0060), 0.01
        self.skin_tone = np.array([0.700, 0.530, 0.450])
        self.ear_tone = np.array([0.64, 0.43, 0.36])
        self.hair_dark, self.hair_range = np.array([0.360, 0.350, 0.340]), np.array([0.260, 0.255, 0.250])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.480, 0.430, 0.400), (0.300, 0.280, 0.260), (0.430, 0.400, 0.380)
        self.stubble = (0.24, 0.30)
        self.iris_tone = np.array([0.24, 0.32, 0.38])
        self.size = np.array([0.985, 1.035, 1.050])
        self.jowls, self.cheekbones, self.hollows = 0.030, 0.0045, 0.0042
        self.eye_size, self.eye_gap = 0.88, -0.0004
        self.nose_width, self.nose_out, self.nose_drop = 0.05, 0.0060, 0.0045
        self.mouth_width, self.brow_drop = 0.04, 0.0046

    def relief(self, x, z):
        out = super().relief(x, z)
        for crease in (0.1540, 0.1640):
            out -= 0.0011 * np.exp(-0.5 * ((z - crease - 0.0020 * np.sin(x * 105)) / 0.0011) ** 2) * smoothstep(0.046, 0.030, np.abs(x))
        return out


class DevoutHead(SoldierHead):
    def __init__(self, builder):
        super().__init__(builder, "2")
        self.cheekbone_form, self.cheek_span = (0.0060, 0.0460, 0.0890, 0.0160, 0.0120), 0.0
        self.skin_tone = np.array([0.715, 0.545, 0.455])
        self.ear_tone = np.array([0.658, 0.436, 0.346])
        self.hair_dark, self.hair_range = np.array([0.045, 0.036, 0.032]), np.array([0.060, 0.050, 0.045])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.095, 0.070, 0.058), (0.060, 0.044, 0.038), (0.322, 0.244, 0.205)
        self.stubble = (0.30, 0.36)
        self.iris_tone = np.array([0.14, 0.085, 0.040])
        self.size = np.array([1.035, 1.000, 0.995])
        self.jowls, self.cheekbones = 0.070, 0.0020
        self.eye_size, self.eye_gap = 1.02, 0.0018
        self.nose_width, self.nose_out, self.nose_drop = 0.26, 0.0010, 0.0020
        self.beard_length = 0.0075
        self.beard_edge = (90, 74)


class ZealotHead(SoldierHead):
    def __init__(self, builder):
        super().__init__(builder, "3")
        self.cheekbone_form, self.cheek_span = (0.0115, 0.0535, 0.0950, 0.0095, 0.0060), 0.035
        self.skin_tone = np.array([0.790, 0.620, 0.540])
        self.ear_tone = np.array([0.74, 0.52, 0.45])
        self.hair_dark, self.hair_range = np.array([0.300, 0.110, 0.045]), np.array([0.230, 0.100, 0.045])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.480, 0.270, 0.180), (0.340, 0.150, 0.080), (0.62, 0.40, 0.31)
        self.stubble = (0.08, 0.14)
        self.iris_tone = np.array([0.20, 0.34, 0.24])
        self.size = np.array([0.950, 0.965, 1.000])
        self.jowls, self.cheekbones, self.hollows = -0.050, 0.0030, 0.0030
        self.eye_size, self.eye_gap = 1.08, -0.0006
        self.nose_width, self.nose_out, self.nose_drop = -0.10, -0.0010, -0.0010
        self.mouth_width, self.brow_drop = 0.08, 0.0010
        self.scar_at = (0.036, -0.30)


class ScholarHead(EggHead, SoldierHead):
    def __init__(self, builder):
        super().__init__(builder, "4")
        self.colour((0.765, 0.595, 0.510), (0.110, 0.100, 0.095), (0.120, 0.070, 0.035))
        self.stubble = (0.10, 0.16)
        self.beard_length, self.beard_edge = 0.0130, (48, 34)


class InquisitorHead(LongNose, Receding, SoldierHead):
    def __init__(self, builder):
        super().__init__(builder, "5")
        self.colour((0.750, 0.580, 0.500), (0.060, 0.050, 0.050), (0.260, 0.300, 0.320))
        self.stubble = (0.16, 0.22)
        self.hair_volume = 0.80


class LanternWardenBuilder(SwordsmanBuilder):
    def __init__(self):
        super().__init__("LanternWarden", Path(__file__).resolve().parent)
        self.mesh.detail = self.weapon_mesh.detail = 0.75
        self.faces = ("1", "2", "3", "4", "5")
        self.grafts = ("Ironhand", "Wardweave", "Stormstride")
        self.separate_groups = (
            "Scabbard", "Coif", "Helm", "WardLight", *(f"Graft.{graft}" for graft in self.grafts),
            *(f"{part}.{face}" for part in ("Head", "Hair") for face in self.faces),
        )

    def create_materials(self):
        return WardenMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=SHOULDER_SHIFT)
        skeleton.forearm_twist = 0.5
        return skeleton

    def create_weapon(self):
        return Longsword(mouth=(0.244, -0.105, 1.050), direction=(0.080, 0.600, -0.796), flat_hint=(1, 0, 0))

    def create_draw(self):
        return WardenDraw(self.weapon.blade_length, self.girth)

    def create_stance(self):
        return WardenStance()

    def create_fight_moves(self):
        return [*warden_moves(), *graft_moves()]

    def sculpt(self):
        for head in (SternHead, DevoutHead, ZealotHead, ScholarHead, InquisitorHead):
            head(self.mesh).build()
        SoldierHead(self.mesh, "0").build_coif("Coif", self.materials["mail"], 2400)
        LanternHelm(self.mesh).build()
        outfit = WardenOutfit(self.mesh, self.weapon, SHOULDER_SHIFT)
        self.cape = Cape(outfit.cape_point, self.skeleton, outfit.sheath_contact)
        outfit.cape_bones = self.cape.weights
        outfit.build()
        GraftLines(self.mesh, outfit).build(outfit.vambraces, outfit.greaves, outfit.cuisses)

    def bake_passes(self):
        unshaded = [self.part(name) for name in ("WardLight", *(f"Graft.{graft}" for graft in self.grafts))]
        passes = self.swappable_passes(self.faces, ("Coif", "Helm"))
        return [([mesh for mesh in meshes if mesh not in unshaded], [*hidden, *unshaded]) for meshes, hidden in passes]


if __name__ == "__main__":
    try:
        LanternWardenBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
