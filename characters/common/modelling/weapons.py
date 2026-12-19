import numpy as np

from common.modelling.sculpting import monotone_curve


class SheathedWeapon:
    def __init__(self, name, mouth, direction, sheath_length, flat_hint):
        self.name = name
        self.mouth = np.asarray(mouth, float)
        self.axis = np.asarray(direction, float) / np.linalg.norm(direction)
        self.tip = self.mouth + self.axis * sheath_length
        flat = np.asarray(flat_hint, float)
        flat = flat - self.axis * (flat @ self.axis)
        self.flat = flat / np.linalg.norm(flat)
        self.edge = np.cross(self.flat, self.axis)

    def add_bones(self, skeleton):
        skeleton.add_bone("sheath", self.mouth, self.tip, "hips")
        skeleton.add_bone("scabbard", self.mouth, self.mouth + self.axis * 0.3, "sheath", self.edge)

    def build_weapon(self, builder):
        raise NotImplementedError

    def build_sheath(self, builder):
        raise NotImplementedError


class Longsword(SheathedWeapon):
    def __init__(self, mouth, direction, flat_hint):
        super().__init__("Sword", mouth, direction, 0.84, flat_hint)
        self.blade_length = 0.74
        self.grip_length = 0.205

    def build_weapon(self, builder):
        self.build_blade(builder)
        self.build_hilt(builder)

    def build_blade(self, builder):
        length = self.blade_length
        along = np.r_[np.linspace(0, 0.86, 16, endpoint=False), np.linspace(0.86, 1.0, 9)] * length
        wide = monotone_curve([0, 0.6 * length, 0.86 * length, 0.95 * length, length], [0.0225, 0.0185, 0.0155, 0.0090, 0.0008], along)
        thick = monotone_curve([0, 0.8 * length, length], [0.0036, 0.0024, 0.0006], along)
        fuller = 1 - 0.45 * (along < 0.62 * length)
        profile = [(1.0, 0, 0), (0.46, 1, 0), (0.20, 1, 1), (-0.20, 1, 1), (-0.46, 1, 0), (-1.0, 0, 0), (-0.46, -1, 0), (-0.20, -1, 1), (0.20, -1, 1), (0.46, -1, 0)]
        points = np.stack([
            self.mouth + self.axis * along[:, None] + self.edge * (wide * u)[:, None] + self.flat * (thick * v * np.where(inner, fuller, 1))[:, None]
            for u, v, inner in profile
        ], axis=1)
        blade = builder.add_grid("SwordBlade", points, builder.materials["steel"], None, wrap=True, cap_start=True, cap_end=True)
        builder.recalculate(blade)
        for polygon in blade.data.polygons:
            polygon.use_smooth = False
        for sign in (1, -1):
            run = np.linspace(0.02, 0.56, 14) * length
            taper = np.minimum(1, (0.56 * length - run) / 0.06) * 0.0020 + 0.0002
            lift = monotone_curve([0, 0.8 * length, length], [0.0036, 0.0024, 0.0006], run) * 0.55 + 0.0004
            strip = np.stack([self.mouth + self.axis * run[:, None] + self.edge * (taper * side)[:, None] + self.flat * (lift * sign)[:, None] for side in (-1, 1)], axis=1)
            inlay = builder.add_grid(f"SwordInlay.{sign}", strip, builder.materials["leyiron"], None)
            if inlay.data.polygons[0].normal.dot(tuple(self.flat * sign)) < 0:
                inlay.data.flip_normals()

    def build_hilt(self, builder):
        steel, leather, leyiron = (builder.materials[key] for key in ("steel", "strap", "leyiron"))
        up, flat = -self.axis, tuple(self.flat)
        guard = [self.mouth + self.edge * s * 0.092 + up * (0.012 - 0.018 * abs(s) ** 2) for s in np.linspace(-1, 1, 7)]
        builder.add_tube("SwordGuard", guard, [0.0095, 0.0080, 0.0085, 0.0120, 0.0085, 0.0080, 0.0095], steel, None, 12, reference=flat)

        def wrap(t, angle):
            return 0.0011 * np.sin(t * 2 * np.pi * 15 + angle)

        path = [self.mouth + up * 0.015, self.mouth + up * 0.11, self.mouth + up * self.grip_length]
        builder.add_tube("SwordGrip", path, [(0.0135, 0.0115), (0.0150, 0.0125), (0.0120, 0.0105)], leather, None, 18, wrap, rows=90, reference=flat)
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1) * 0.025
        pommel = self.mouth + up * (self.grip_length + 0.017)
        builder.add_plate("SwordPommel", octagon, 0.020, pommel, self.flat, up, steel, None, bevel=0.004)
        for sign in (1, -1):
            builder.add_stud(f"PommelGem.{sign}", pommel + self.flat * sign * 0.010, self.flat * sign, 0.011, leyiron, None)

    def build_sheath(self, builder):
        steel, leather = builder.materials["steel"], builder.materials["strap"]
        bones, flat = ["scabbard"], tuple(self.flat)
        mouth, tip, up = self.mouth, self.tip, -self.axis
        builder.add_tube("Scabbard", [tip, tip + up * 0.05, tip + up * 0.45, mouth], [(0.010, 0.006), (0.022, 0.010), (0.026, 0.012), (0.028, 0.013)], leather, bones, 20, rows=40, reference=flat)
        builder.add_tube("ScabbardChape", [tip - up * 0.006, tip + up * 0.03, tip + up * 0.10], [(0.010, 0.008), (0.022, 0.012), (0.026, 0.0135)], steel, bones, 20, reference=flat)
        builder.add_tube("ScabbardThroat", [mouth - up * 0.002, mouth + up * 0.0012], [(0.0235, 0.0060)] * 2, builder.materials["cloth"], bones, 16, rows=2, reference=flat)
        for index, reach in enumerate(self.band_positions()):
            builder.add_tube(f"ScabbardBand.{index}", [mouth - up * (reach - 0.0175), mouth - up * (reach + 0.0175)], [(0.031, 0.016)] * 2, steel, bones, 20, rows=4, reference=flat)

    def band_positions(self):
        return 0.0475, 0.2375
