import numpy as np

from common.modelling.sculpting import monotone_curve
from common.modelling.weapons import Longsword


class Rapier(Longsword):
    def __init__(self, mouth, direction, flat_hint):
        super().__init__(mouth, direction, flat_hint, 0.86)
        self.blade_length = 0.80
        self.grip_length = 0.130

    def build_blade(self, builder):
        length = self.blade_length
        along = np.r_[np.linspace(0, 0.90, 14, endpoint=False), np.linspace(0.90, 1.0, 7)] * length
        wide = monotone_curve([0, 0.5 * length, 0.92 * length, length], [0.0125, 0.0100, 0.0065, 0.0006], along)
        thick = monotone_curve([0, 0.5 * length, length], [0.0044, 0.0034, 0.0005], along)
        points = np.stack([
            self.mouth + self.axis * along[:, None] + self.edge * (wide * u)[:, None] + self.flat * (thick * v)[:, None]
            for u, v in ((1, 0), (0.35, 0.8), (0, 1), (-0.35, 0.8), (-1, 0), (-0.35, -0.8), (0, -1), (0.35, -0.8))
        ], axis=1)
        blade = builder.add_grid("SwordBlade", points, builder.materials["steel"], None, wrap=True, cap_start=True, cap_end=True)
        builder.recalculate(blade)
        for polygon in blade.data.polygons:
            polygon.use_smooth = False

    def build_hilt(self, builder):
        gold, leather, garnet = (builder.materials[key] for key in ("gold", "strap", "garnet"))
        up, flat = -self.axis, tuple(self.flat)
        quillons = [self.mouth + self.edge * s * 0.105 + up * (0.012 + 0.022 * s * abs(s)) for s in np.linspace(-1, 1, 9)]
        builder.add_tube("SwordGuard", quillons, [0.0085, 0.0060, 0.0050, 0.0055, 0.0085, 0.0055, 0.0050, 0.0060, 0.0085], gold, None, 12, rows=60, reference=flat)
        self.build_cup(builder, up)
        self.build_bow(builder, up)

        def wire(t, angle):
            return 0.0008 * np.sin(t * 2 * np.pi * 24 + angle)

        grip = [self.mouth + up * 0.014, self.mouth + up * 0.070, self.mouth + up * self.grip_length]
        builder.add_tube("SwordGrip", grip, [(0.0120, 0.0105), (0.0140, 0.0120), (0.0110, 0.0100)], leather, None, 18, wire, rows=110, reference=flat)
        heights = np.array([0.000, 0.006, 0.016, 0.030, 0.042, 0.050]) + self.grip_length
        builder.add_tube("SwordPommel", [self.mouth + up * height for height in heights], [0.0090, 0.0130, 0.0190, 0.0190, 0.0110, 0.0030], gold, None, 20, rows=30, reference=flat)
        for sign in (1, -1):
            builder.add_stud(f"PommelGem.{sign}", self.mouth + up * (self.grip_length + 0.023) + self.flat * sign * 0.017, self.flat * sign, 0.0085, garnet, None)

    def build_cup(self, builder, up):
        angle, reach = np.meshgrid(np.linspace(0, 2 * np.pi, 48, endpoint=False), np.linspace(0.0, 1.0, 10))
        radius = 0.012 + 0.034 * reach
        rise = 0.026 * reach**2 + 0.0016 * np.cos(angle * 12) * np.sin(np.pi * reach)
        points = self.mouth + radius[..., None] * (np.cos(angle)[..., None] * self.edge + np.sin(angle)[..., None] * self.flat) + rise[..., None] * up
        cup = builder.add_grid("SwordCup", points, builder.materials["gold"], None, wrap=True)
        builder.recalculate(cup)
        builder.apply_modifier(cup, "SOLIDIFY", thickness=0.0022, offset=0)
        rim = np.concatenate([points[-1], points[-1, :1]])
        builder.add_tube("SwordCupRim", rim, [0.0026] * len(rim), builder.materials["gold"], None, 8, rows=80, reference=tuple(up))

    def build_bow(self, builder, up):
        curve = ((0.040, 0.020), (0.054, 0.050), (0.052, 0.090), (0.036, 0.122), (0.014, 0.140))
        path = [self.mouth + self.edge * out + up * rise for out, rise in curve]
        builder.add_tube("SwordBow", path, [0.0040, 0.0046, 0.0052, 0.0044, 0.0036], builder.materials["gold"], None, 10, rows=40, reference=tuple(self.flat))

    def build_sheath(self, builder):
        gold, leather = builder.materials["gold"], builder.materials["scabbard"]
        bones, flat = ["scabbard"], tuple(self.flat)
        mouth, tip, up = self.mouth, self.tip, -self.axis
        builder.add_tube("Scabbard", [tip, tip + up * 0.05, tip + up * 0.45, mouth], [(0.007, 0.006), (0.0125, 0.0085), (0.0155, 0.0098), (0.0178, 0.0105)], leather, bones, 18, rows=40, reference=flat)
        builder.add_tube("ScabbardChape", [tip - up * 0.016, tip - up * 0.004, tip + up * 0.03, tip + up * 0.12], [(0.004, 0.004), (0.0095, 0.0085), (0.0135, 0.0100), (0.0155, 0.0112)], gold, bones, 18, reference=flat)
        for index, reach in enumerate(self.band_positions()):
            builder.add_tube(f"ScabbardBand.{index}", [mouth - up * (reach - 0.015), mouth - up * (reach + 0.015)], [(0.0208, 0.0132)] * 2, gold, bones, 18, rows=4, reference=flat)
