import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_aldren import AldrenVeyBuilder
from build_axe import BattleAxe
from common.modelling.sculpting import MeshBuilder


class Pickaxe(BattleAxe):
    def __init__(self, sword):
        super().__init__(sword)
        self.name = "Pickaxe"
        self.half_length, self.droop = 0.31, 0.10

    def build_weapon(self, builder):
        wood, steel, leather = (builder.materials[key] for key in ("wood", "steel", "strap"))
        side = tuple(self.flat)
        builder.add_tube("PickHaft", [self.at(self.butt), self.at(0.2), self.at(self.top)], [0.0210, 0.0190, 0.0205], wood, None, 16, rows=24, reference=side)
        builder.add_tube("PickGrip", [self.at(-0.42), self.at(-0.25), self.at(-0.12)], [0.0225, 0.0220, 0.0220], leather, None, 16, rows=12, reference=side)
        builder.add_tube("PickSocket", [self.at(self.head - 0.045), self.at(self.head + 0.045)], [0.0360, 0.0360], steel, None, 16, rows=4, reference=side)
        shares = np.linspace(-1.0, 1.0, 13)
        path = [self.at(self.head - self.droop * share ** 2, self.half_length * share) for share in shares]
        radii = [0.004 + 0.024 * (1 - abs(share)) ** 0.7 for share in shares]
        builder.add_tube("PickHead", path, radii, steel, None, 12, rows=40, reference=side)


if __name__ == "__main__":
    try:
        builder = AldrenVeyBuilder()
        pickaxe = Pickaxe(builder.weapon)
        mesh = MeshBuilder(builder.materials)
        pickaxe.build_weapon(mesh)
        model = builder.assemble(mesh.parts, pickaxe.name, skinned=False)[0]
        builder.export_glb(pickaxe.name, [model], animated=False)
        print("PICKAXE built")
    except Exception:
        traceback.print_exc()
        sys.exit(1)
