import numpy as np

from common.modelling.sculpting import monotone_curve, value_noise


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
    def __init__(self, mouth, direction, flat_hint, sheath_length=0.84):
        super().__init__("Sword", mouth, direction, sheath_length, flat_hint)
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
        self.build_inlay(builder)

    def build_inlay(self, builder):
        length = self.blade_length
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


class ArmingSword(Longsword):
    def __init__(self, mouth, direction, flat_hint):
        super().__init__(mouth, direction, flat_hint, 0.82)
        self.blade_length = 0.73
        self.grip_length = 0.135

    def build_inlay(self, builder):
        return

    def build_hilt(self, builder):
        steel, leather = builder.materials["steel"], builder.materials["strap"]
        up, flat = -self.axis, tuple(self.flat)
        guard = [self.mouth + self.edge * s * 0.085 + up * 0.010 for s in (-1, 0, 1)]
        builder.add_tube("SwordGuard", guard, [(0.0105, 0.0070), (0.0080, 0.0075), (0.0105, 0.0070)], steel, None, 12, reference=flat)
        grip = [self.mouth + up * 0.014, self.mouth + up * 0.08, self.mouth + up * self.grip_length]
        builder.add_tube("SwordGrip", grip, [(0.0140, 0.0120), (0.0150, 0.0125), (0.0125, 0.0110)], leather, None, 16, reference=flat)
        corners = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        disc = np.stack([np.cos(corners), np.sin(corners)], 1) * 0.024
        builder.add_plate("SwordPommel", disc, 0.019, self.mouth + up * (self.grip_length + 0.016), self.flat, up, steel, None, bevel=0.005)


class Dagger(Longsword):
    def __init__(self, mouth, direction, flat_hint):
        super().__init__(mouth, direction, flat_hint, 0.325)
        self.name = "Dagger"
        self.blade_length = 0.300
        self.grip_length = 0.125

    def build_inlay(self, builder):
        return

    def build_hilt(self, builder):
        steel, leather = builder.materials["steel"], builder.materials["strap"]
        up, flat = -self.axis, tuple(self.flat)
        guard = [self.mouth + self.edge * s * 0.048 + up * (0.010 - 0.016 * abs(s) ** 2) for s in np.linspace(-1, 1, 5)]
        builder.add_tube("DaggerGuard", guard, [0.0085, 0.0070, 0.0100, 0.0070, 0.0085], steel, None, 12, reference=flat)

        def wrap(t, angle):
            return 0.0011 * np.sin(t * 2 * np.pi * 11 + angle)

        grip = [self.mouth + up * 0.014, self.mouth + up * 0.070, self.mouth + up * self.grip_length]
        builder.add_tube("DaggerGrip", grip, [(0.0130, 0.0110), (0.0150, 0.0125), (0.0120, 0.0105)], leather, None, 18, wrap, rows=70, reference=flat)
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1) * 0.019
        builder.add_plate("DaggerPommel", octagon, 0.017, self.mouth + up * (self.grip_length + 0.012), self.flat, up, steel, None, bevel=0.004)

    def build_sheath(self, builder):
        steel, leather = builder.materials["steel"], builder.materials["strap"]
        bones, flat = ["scabbard"], tuple(self.flat)
        mouth, tip, up = self.mouth, self.tip, -self.axis
        builder.add_tube("Scabbard", [tip, tip + up * 0.035, tip + up * 0.170, mouth], [(0.008, 0.006), (0.0195, 0.0095), (0.0250, 0.0115), (0.0275, 0.0125)], leather, bones, 20, rows=24, reference=flat)
        builder.add_tube("ScabbardChape", [tip - up * 0.005, tip + up * 0.022, tip + up * 0.055], [(0.009, 0.008), (0.0190, 0.0112), (0.0230, 0.0125)], steel, bones, 20, reference=flat)
        for index, reach in enumerate(self.band_positions()):
            builder.add_tube(f"ScabbardBand.{index}", [mouth - up * (reach - 0.011), mouth - up * (reach + 0.011)], [(0.0305, 0.0155)] * 2, steel, bones, 20, rows=4, reference=flat)

    def band_positions(self):
        return 0.022, 0.120


class ThrowingKnife:
    def __init__(self, hand, forward):
        self.name = "ThrowingKnife"
        self.hand = np.asarray(hand, float)
        self.axis = np.asarray(forward, float) - self.hand
        self.axis /= np.linalg.norm(self.axis)

    def build_weapon(self, builder):
        self.build_at(builder, "ThrowingKnife", self.hand - self.axis * 0.030, self.axis, np.array([1.0, 0, 0]), None)

    def build_at(self, builder, name, centre, axis, flat, bones):
        edge = np.cross(flat, axis)
        shape = [(-0.095, 0.0060, 0.0022), (-0.085, 0.0085, 0.0024), (-0.030, 0.0060, 0.0024), (0.000, 0.0070, 0.0026), (0.012, 0.0125, 0.0026), (0.065, 0.0105, 0.0022), (0.125, 0.0005, 0.0004)]
        profile = [(1, 0), (0.35, 1), (-0.35, 1), (-1, 0), (-0.35, -1), (0.35, -1)]
        points = np.stack([[centre + axis * along + edge * wide * u + flat * thick * v for u, v in profile] for along, wide, thick in shape])
        knife = builder.add_grid(name, points, builder.materials["steel"], bones, wrap=True, cap_start=True, cap_end=True)
        builder.recalculate(knife)
        for polygon in knife.data.polygons:
            polygon.use_smooth = False


class Club:
    def __init__(self, hand, forward):
        self.name = "Club"
        self.hand = np.asarray(hand, float)
        self.axis = np.asarray(forward, float) - self.hand
        self.axis /= np.linalg.norm(self.axis)
        self.handle = 0.165
        self.reach = 0.56

    def at(self, distance, aside=0.0, up=0.0):
        return self.hand + self.axis * distance + np.array([aside, 0, up])

    def build_weapon(self, builder):
        wood, iron = builder.materials["wood"], builder.materials["iron"]
        shape = [(-self.handle, 0.0215), (-0.145, 0.0185), (-0.03, 0.0165), (0.12, 0.0215), (0.28, 0.0320), (0.42, 0.0430), (0.51, 0.0460), (self.reach, 0.0330)]
        bends = [(0, 0), (0, 0), (0, 0), (0.004, 0.003), (0.011, -0.004), (0.006, 0.004), (0.001, 0.006), (0, 0.006)]
        path = [self.at(distance, *bend) for (distance, _), bend in zip(shape, bends)]
        knots = [(0.50, 1.1), (0.64, 4.0), (0.78, 2.4), (0.88, 5.3), (0.93, 0.6)]

        def bark(t, angle):
            grown = 0.0022 * value_noise(np.cos(angle) * 4 + 8, t * 9 + np.sin(angle) * 4, 6) * (t > 0.24)
            facets = 0.0016 * np.abs(np.sin(angle * 3.5 + t * 4)) * (t > 0.24)
            for place, around in knots:
                swing = np.angle(np.exp(1j * (angle - around)))
                grown = grown + 0.0085 * np.exp(-0.5 * (((t - place) / 0.028) ** 2 + (swing / 0.42) ** 2))
            return grown - facets

        builder.add_tube("Club", path, [radius for _, radius in shape], wood, None, 36, bark, rows=96, reference=(0, 0, 1))

        def wound(t, angle):
            return 0.0016 * np.sin(t * 2 * np.pi * 11 + angle)

        builder.add_tube("ClubGrip", [self.at(-0.135), self.at(-0.06), self.at(0.005)], [0.0200, 0.0185, 0.0190], builder.materials["wraps"], None, 24, wound, rows=110, reference=(0, 0, 1))
        builder.add_tube("ClubBand", [self.at(0.372, 0.007, 0.002), self.at(0.402, 0.007, 0.004)], [0.0425, 0.0445], iron, None, 32, rows=4, reference=(0, 0, 1))
        for index, (distance, around, length) in enumerate(((0.445, 0.4, 0.034), (0.470, 2.5, 0.028), (0.485, 4.4, 0.036), (0.515, 1.5, 0.030), (0.525, 3.5, 0.026), (0.450, 5.5, 0.030))):
            outward = np.array([np.cos(around), 0, np.sin(around)])
            start = self.at(distance, 0.003, 0.005) + outward * 0.036
            tip = start + outward * length + self.axis * 0.004 * (-1) ** index
            builder.add_tube(f"ClubNail.{index}", [start, (start + tip) / 2, tip], [0.0042, 0.0034, 0.0012], iron, None, 12, rows=6, reference=tuple(self.axis))
