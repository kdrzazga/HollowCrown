import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_aldren import AldrenVeyBuilder
from common.modelling.sculpting import MeshBuilder


class BattleAxe:
    def __init__(self, sword):
        self.name = "Axe"
        self.mouth, self.axis, self.flat, self.edge = sword.mouth, sword.axis, sword.flat, sword.edge
        self.butt, self.top = -0.45, 0.97
        self.head = 0.84
        self.profile = [(1.0, 0), (0.5, 1), (-0.5, 1), (-1.0, 0), (-0.5, -1), (0.5, -1)]

    def at(self, along, out=0.0):
        return self.mouth + self.axis * along + self.edge * out

    def build_weapon(self, builder):
        wood, steel, leather, leyiron = (builder.materials[key] for key in ("wood", "steel", "strap", "leyiron"))
        builder.add_tube("AxeHaft", [self.at(self.butt), self.at(0.2), self.at(self.top)], [0.0195, 0.0185, 0.0180], wood, None, 16, rows=24, reference=tuple(self.flat))
        builder.add_tube("AxeGrip", [self.at(-0.42), self.at(-0.10), self.at(0.10)], [0.0215, 0.0210, 0.0210], leather, None, 16, rows=24, reference=tuple(self.flat))
        builder.add_tube("AxeButt", [self.at(self.butt - 0.025), self.at(self.butt + 0.01)], [0.0235, 0.0235], steel, None, 16, rows=3, reference=tuple(self.flat))
        builder.add_tube("AxeSocket", [self.at(self.head - 0.120), self.at(self.head + 0.120)], [0.0280, 0.0280], steel, None, 16, rows=4, reference=tuple(self.flat))
        builder.add_tube("AxeCap", [self.at(self.top - 0.005), self.at(self.top + 0.02)], [0.021, 0.011], steel, None, 12, rows=3, reference=tuple(self.flat))
        builder.recalculate(builder.add_grid("AxeBlade", self.blade(np.linspace(0.02, 0.30, 16), (0.075, 0.200), (0.016, 0.0018), 1), steel, None, wrap=True, cap_start=True, cap_end=True))
        builder.recalculate(builder.add_grid("AxeSpike", self.blade(np.linspace(0.02, 0.12, 8), (0.040, 0.008), (0.014, 0.002), -1), steel, None, wrap=True, cap_start=True, cap_end=True))
        builder.add_stud("AxeGem.1", self.at(self.head, 0.060) + self.flat * 0.012, self.flat, 0.013, leyiron, None)
        builder.add_stud("AxeGem.2", self.at(self.head, 0.060) - self.flat * 0.012, -self.flat, 0.013, leyiron, None)

    def blade(self, distances, heights, thicknesses, side):
        share = (distances - distances[0]) / (distances[-1] - distances[0])
        high = heights[0] + (heights[1] - heights[0]) * share ** 1.6
        thick = thicknesses[0] + (thicknesses[1] - thicknesses[0]) * share
        centre = self.head + 0.050 * share ** 2 * side
        return np.stack([
            self.at(0.0, 0.0) + self.axis * (centre + high * u)[:, None] * 1 + self.edge * (distances * side)[:, None] + self.flat * (thick * v)[:, None]
            for u, v in self.profile
        ], axis=1)


if __name__ == "__main__":
    try:
        builder = AldrenVeyBuilder()
        axe = BattleAxe(builder.weapon)
        mesh = MeshBuilder(builder.materials)
        axe.build_weapon(mesh)
        model = builder.assemble(mesh.parts, axe.name, skinned=False)[0]
        builder.export_glb(axe.name, [model], animated=False)
        print("AXE built")
    except Exception:
        traceback.print_exc()
        sys.exit(1)
