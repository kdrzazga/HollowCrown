import bpy
import numpy as np
from mathutils import Vector

from common.modelling.sculpting import bump, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise

CHIN_HEIGHT = 1.625
EYE_X, EYE_Z, EYE_RADIUS = 0.0320, 0.1175, 0.0122


class HeadSculpt:
    def __init__(self, builder):
        self.builder = builder
        self.variant = ""
        self.texture_size = 2048
        self.skin_tone = np.array([0.735, 0.555, 0.455])
        self.reference_tone = np.array([0.735, 0.555, 0.455])
        self.ear_tone = np.array([0.66, 0.44, 0.36])
        self.hair_dark, self.hair_range = np.array([0.050, 0.045, 0.048]), np.array([0.070, 0.066, 0.072])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.095, 0.085, 0.085), (0.075, 0.060, 0.058), (0.17, 0.14, 0.14)
        self.beard_edge = (92, 82)
        self.stubble = (0.26, 0.34)
        self.hair_volume, self.hair_shag, self.hair_floor = 1.0, 0.0, 0.025
        self.bald = False
        self.iris_tone = np.array([0.07, 0.20, 0.42])
        self.eye_glow = 0.0
        self.neck_size = (0.0545, 0.045, 0.072)
        self.cheekbone_form = (0.0068, 0.0500, 0.0970, 0.0130, 0.0090)
        self.columns = 180
        raw = np.linspace(-1, 1, self.columns + 1)
        self.theta = np.pi * (0.42 * raw + 0.58 * raw**3)
        self.levels = self.make_levels()
        self.skull_param = np.linspace(0, 1, 13)
        self.skull_z = [0, 0.015, 0.030, 0.050, 0.080, 0.110, 0.140, 0.165, 0.190, 0.210, 0.2235, 0.2320, 0.235]
        self.skull_width = [0.0510, 0.0575, 0.0625, 0.0665, 0.0700, 0.0725, 0.0755, 0.0755, 0.0690, 0.0560, 0.0405, 0.0210, 0]
        self.skull_front = [0.083, 0.0895, 0.0865, 0.0875, 0.0880, 0.0860, 0.0915, 0.0910, 0.0800, 0.0630, 0.0440, 0.0220, 0]
        self.skull_back = [0.060, 0.066, 0.072, 0.0800, 0.0920, 0.1000, 0.1030, 0.1000, 0.0890, 0.0700, 0.0500, 0.0260, 0]
        self.eye_forward = None

    def make_levels(self):
        bands = [(-0.105, -0.012, 12), (-0.012, 0.030, 24), (0.030, 0.064, 34), (0.064, 0.104, 30), (0.104, 0.132, 40), (0.132, 0.190, 24)]
        lower = np.concatenate([np.linspace(a, b, n, endpoint=False) for a, b, n in bands])
        arc = np.linspace(0, np.pi / 2, 22)
        return np.r_[lower, 0.190 + 0.045 * np.sin(arc)]

    def skull_outline(self, z):
        clamped = np.clip(z, 0, 0.235)
        low = np.clip(clamped, 0, 0.190)
        width = monotone_curve(self.skull_z, self.skull_width, low)
        front = monotone_curve(self.skull_z, self.skull_front, low)
        back = monotone_curve(self.skull_z, self.skull_back, low)
        dome = np.sqrt(np.clip(1 - (np.clip(z - 0.190, 0, 0.045) / 0.045) ** 2, 0, 1))
        return width * dome, front * dome, back * dome

    def surface(self, theta, z):
        width, front, back = self.skull_outline(z)
        x, forward = superellipse(theta, width, front, back, 2.25)
        turn = np.abs(theta) / np.pi
        neck_x, neck_forward = superellipse(theta, self.neck_size[0] + 0.10 * np.clip(-z - 0.05, 0, 1) ** 1.2, *self.neck_size[1:], 2.0)
        neck_forward = neck_forward - 0.10 * np.clip(-z, 0, 1) + 0.004 * bump(x, z + 0.035, 0.009, 0.011) * (np.cos(theta) > 0)
        jaw_line = 0.050 * smoothstep(0.12, 0.55, turn) + 0.012 * smoothstep(0.55, 1.0, turn)
        blend = smoothstep(-0.013, 0.013, z - jaw_line)
        x = neck_x + (x - neck_x) * blend
        forward = neck_forward + (forward - neck_forward) * blend
        facing = smoothstep(0.05, 0.45, np.cos(theta)) * blend
        forward = forward + self.relief(x, z) * facing
        return x, forward

    def cheek_shift(self):
        return self.cheekbone_form[1] - 0.0500, self.cheekbone_form[2] - 0.0970

    def relief(self, x, z):
        ax = np.abs(x)
        nose_keys = [0.066, 0.0715, 0.0755, 0.082, 0.090, 0.104, 0.118, 0.130, 0.140]
        nose_height = monotone_curve(nose_keys, [0, 0.006, 0.0195, 0.0245, 0.0215, 0.0150, 0.0085, 0.003, 0], z)
        nose_height = np.where((z < 0.066) | (z > 0.140), 0, nose_height)
        nose_width = monotone_curve(nose_keys, [0.009, 0.0090, 0.0088, 0.0084, 0.0072, 0.0068, 0.0064, 0.0085, 0.012], z)
        out = nose_height * np.exp(-((ax / nose_width) ** 2.4) * 0.55)
        out += 0.0095 * bump(ax - 0.0135, z - 0.0775, 0.0042, 0.0048)
        out -= 0.0060 * bump(ax - 0.0068, z - 0.0712, 0.0030, 0.0020)
        out -= 0.0120 * bump(ax - 0.0310, z - 0.1185, 0.0150, 0.0095)
        out += 0.0055 * bump(ax - 0.0270, z - 0.1365, 0.0200, 0.0058) + 0.0015 * bump(ax, z - 0.138, 0.010, 0.006)
        reach, across, height, width, depth = self.cheekbone_form
        out += reach * bump(ax - across, z - height, width, depth)
        out -= 0.0070 * bump(ax - 0.0440, z - 0.0650, 0.0120, 0.0150)
        lip_span = np.clip(1 - (ax / 0.0250) ** 2, 0, 1)
        out += 0.0048 * lip_span * np.exp(-0.5 * ((z - 0.0530 + 0.0012 * np.exp(-((ax / 0.004) ** 2))) / 0.0032) ** 2)
        out += 0.0062 * np.clip(1 - (ax / 0.0215) ** 2, 0, 1) * np.exp(-0.5 * ((z - 0.0420) / 0.0040) ** 2)
        mouth_z = 0.0480 - 0.0012 * (ax / 0.026) ** 2
        out -= 0.0050 * smoothstep(0.0270, 0.0215, ax) * np.exp(-0.5 * ((z - mouth_z) / 0.0011) ** 2)
        out -= 0.0025 * bump(ax - 0.0265, z - 0.0465, 0.0040, 0.0045)
        out -= 0.0014 * bump(ax, z - 0.0620, 0.0028, 0.0050)
        out -= 0.0042 * bump(ax, z - 0.0310, 0.0150, 0.0042)
        out += 0.0040 * bump(ax, z - 0.0150, 0.0150, 0.0090) - 0.0012 * bump(ax, z - 0.013, 0.0022, 0.007)
        fold_x = 0.0175 + (0.078 - z) * 0.48
        out -= 0.0020 * np.exp(-0.5 * ((ax - fold_x) / 0.0030) ** 2) * smoothstep(0.044, 0.054, z) * smoothstep(0.082, 0.074, z)
        out -= 0.0008 * np.exp(-0.5 * ((ax - 0.005) / 0.0012) ** 2) * smoothstep(0.130, 0.135, z) * smoothstep(0.150, 0.144, z)
        return out

    def eyelid_edges(self, x):
        along = (np.abs(x) - EYE_X) / 0.0150
        arch = np.clip(1 - along**2, 0, 1)
        tilt = 0.0012 * along
        return tilt + 0.0041 * arch**0.75, tilt - 0.0040 * arch**0.85, np.abs(along) < 1

    def add_eyelids(self, x, forward, z, theta):
        dx, dz = np.abs(x) - EYE_X, z - EYE_Z
        shell = (EYE_RADIUS + 0.0014) ** 2 - dx**2 - dz**2
        in_front = np.cos(theta) > 0.3
        lid = self.eye_forward + np.sqrt(np.clip(shell, 0, None))
        sharp = 900.0
        bulge = np.logaddexp(forward * sharp, lid * sharp) / sharp
        forward = np.where(in_front & (shell > 0), bulge, forward)
        upper, lower, inside = self.eyelid_edges(x)
        depth = np.minimum(upper - dz, dz - lower)
        opening = smoothstep(-0.0001, 0.0009, depth) * inside * in_front
        crease = np.exp(-0.5 * ((dz - upper - 0.0036) / 0.0008) ** 2) * smoothstep(1.15, 0.8, np.abs(dx) / 0.015)
        return forward - 0.0065 * opening - 0.0012 * crease * in_front

    def locate_eye(self):
        theta = np.linspace(0, 1.2, 400)
        x, forward = self.surface(theta, np.full(400, EYE_Z))
        self.eye_forward = float(np.interp(EYE_X, x, forward)) - EYE_RADIUS + 0.0035

    def hairline(self, azimuth):
        angles = [0, 7, 16, 28, 40, 51, 60, 69, 77, 86, 93, 99, 112, 125, 150, 180]
        heights = [0.1760, 0.1790, 0.1860, 0.1900, 0.1830, 0.1640, 0.1430, 0.1180, 0.0960, 0.0930, 0.1080, 0.1230, 0.1130, 0.0780, 0.0420, 0.0360]
        return monotone_curve(angles, heights, np.degrees(np.abs(azimuth)))

    def hair_inside(self, azimuth, z):
        return z - self.hairline(azimuth)

    def to_world(self, x, forward, z):
        return np.stack([x, -forward, np.broadcast_to(z, x.shape) + CHIN_HEIGHT], -1)

    def part_name(self, part):
        return part

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        return None

    def build(self):
        self.locate_eye()
        theta, z = np.meshgrid(self.theta, self.levels)
        x, forward = self.surface(theta, z)
        skin_forward = self.add_eyelids(x, forward, z, theta)
        rows, columns = theta.shape
        uv = np.stack(np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows)), -1)
        self.paint_skin(x, skin_forward, z)
        self.builder.add_grid(self.part_name("Head"), self.to_world(x, skin_forward, z), self.skin, self.skin_weights, uv)
        self.build_hair(x, forward, z, uv)
        self.build_eyes()
        for side in (1, -1):
            self.build_ear(side)

    def skin_weights(self, points):
        head = smoothstep(1.565, 1.635, points[:, 2] + 0.5 * np.clip(-points[:, 1] - 0.03, 0, 0.1))
        return {"head": head, "neck": 1 - head}

    def build_hair(self, x, forward, z, uv):
        azimuth = np.arctan2(x, forward)
        inside = self.hair_inside(azimuth, z)
        top = smoothstep(0.13, 0.20, z)
        sweep = np.arctan2(x, np.maximum(z - 0.10, 0.004))
        strands = value_noise(sweep * 26, forward * 14, 3) + 0.6 * value_noise(sweep * 60, forward * 20, 9)
        cover = smoothstep(-0.004, 0.013, inside)
        thickness = 0.0035 + 0.0085 * top + 0.0012 * strands * (0.35 + top)
        clumps = np.clip(value_noise(azimuth * 9, z * 34 + azimuth * 3, 41), 0, 1) * smoothstep(180, 158, np.degrees(np.abs(azimuth))) + 0.5 * np.clip(value_noise(sweep * 11, forward * 60, 43), 0, 1)
        thickness = thickness * self.hair_volume + self.hair_shag * clumps
        offset = -0.004 + (thickness + 0.004) * cover
        radial = np.stack([x, forward, np.maximum(z - 0.11, 0) * 1.0], -1)
        radial /= np.linalg.norm(radial, axis=-1, keepdims=True) + 1e-9
        points = self.to_world(x + radial[..., 0] * offset, forward + radial[..., 1] * offset, z + radial[..., 2] * offset)
        first = int(np.searchsorted(self.levels, self.hair_floor))
        size_x = size_y = self.texture_size // 2
        sample = self.sampler(size_y, size_x, x.shape)
        tx, tf, tz = sample(x), sample(forward), sample(np.broadcast_to(z, x.shape))
        tone_sweep = np.arctan2(tx, np.maximum(tz - 0.10, 0.004))
        tone = 0.5 + 0.35 * value_noise(tone_sweep * 130, tf * 22, 5) + 0.25 * value_noise(tone_sweep * 60, tf * 14, 2)
        colour = self.hair_dark + tone[..., None] * self.hair_range
        image = self.builder.materials.save_image(f"hair_colour{self.variant}", colour)
        self.hair = self.builder.materials.make(f"Hair{self.variant}", (0.02, 0.02, 0.02), 0.56, colour_map=image)
        if self.bald:
            return
        obj = self.builder.add_grid(self.part_name("Hair"), points[first:, ::2], self.hair, ["head"], uv[first:, ::2])
        if self.hair_shag:
            self.builder.keep_vertices(obj, (inside > -0.012)[first:, ::2].ravel())

    def add_shell(self, name, vertices, keep, material, bones, uv):
        obj = self.builder.add_grid(name, vertices, material, bones, uv)
        self.builder.keep_vertices(obj, keep.ravel())
        return obj

    def beard_cover(self, azimuth, ax, z):
        jaw = 0.050 * smoothstep(22, 99, np.degrees(np.abs(azimuth)))
        cheeks = smoothstep(0.064, 0.052, z - 0.40 * np.clip(ax - 0.030, 0, 1)) * smoothstep(jaw - 0.034, jaw - 0.012, z)
        moustache = smoothstep(0.35, 0.75, bump(ax, z - 0.0625, 0.022, 0.0050))
        mouth = smoothstep(1.25, 0.95, np.hypot(ax / 0.023, (z - 0.0475) / 0.0105))
        return np.maximum(cheeks * (1 - mouth), moustache) * smoothstep(*self.beard_edge, np.degrees(np.abs(azimuth)))

    def build_beard(self, x, forward, z, uv, length):
        azimuth = np.arctan2(x, forward)
        cover = self.beard_cover(azimuth, np.abs(x), z)
        strands = value_noise(azimuth * 34, z * 60, 8) + 0.6 * value_noise(azimuth * 80, z * 110, 17)
        chin = smoothstep(62, 12, np.degrees(np.abs(azimuth)))
        depth = length * (0.30 + (0.15 + 0.55 * chin) * smoothstep(0.050, 0.005, z)) + 0.0014 * strands
        return self.add_facial_hair("Beard", x, forward, z, uv, cover, depth, (0.10 + 0.90 * chin) * smoothstep(0.050, 0.0, z))

    def add_facial_hair(self, part, x, forward, z, uv, cover, depth, droop):
        offset = -0.004 + (depth + 0.004) * cover
        reach = np.hypot(x, forward)
        points = self.to_world(x * (1 + offset / reach), forward * (1 + offset / reach), z - droop * np.clip(offset, 0, None))
        return self.add_shell(self.part_name(part), points, cover > 0.02, self.hair, ["head"], uv)

    def sampler(self, height, width, shape):
        rows = np.linspace(0, shape[0] - 1, height)
        columns = np.linspace(0, shape[1] - 1, width)
        r0 = np.minimum(rows.astype(int), shape[0] - 2)
        c0 = np.minimum(columns.astype(int), shape[1] - 2)
        fr, fc = (rows - r0)[:, None], (columns - c0)[None, :]

        def sample(field):
            a, b = field[np.ix_(r0, c0)], field[np.ix_(r0, c0 + 1)]
            c, d = field[np.ix_(r0 + 1, c0)], field[np.ix_(r0 + 1, c0 + 1)]
            return (a * (1 - fc) + b * fc) * (1 - fr) + (c * (1 - fc) + d * fc) * fr

        return sample

    def paint_skin(self, vx, vf, vz):
        size = self.texture_size
        sample = self.sampler(size, size, vx.shape)
        x, forward, z = sample(vx), sample(vf), sample(np.broadcast_to(vz, vx.shape))
        ax, front = np.abs(x), smoothstep(0.0, 0.03, forward)
        azimuth = np.arctan2(x, forward)
        rng = np.random.default_rng(3)
        grain = rng.random((size, size)) - 0.5
        colour = np.broadcast_to(self.skin_tone, (size, size, 3)).copy()

        relative = self.skin_tone / self.reference_tone

        def tint(mask, target):
            colour[:] += (np.asarray(target) * relative - colour) * np.clip(mask, 0, 1)[..., None]

        colour *= (1 + 0.07 * fractal_noise(azimuth * 25, z * 320, 4, 1) + 0.035 * grain)[..., None]
        shift_x, shift_z = self.cheek_shift()
        tint(front * 0.32 * bump(ax - 0.044 - shift_x, z - 0.088 - shift_z, 0.016, 0.014), (0.70, 0.40, 0.33))
        tint(front * 0.35 * bump(ax, z - 0.081, 0.014, 0.009), (0.70, 0.41, 0.34))
        tint(front * 0.50 * bump(ax - 0.031, z - 0.1120, 0.015, 0.0060), (0.47, 0.31, 0.29))
        tint(front * 0.35 * bump(ax - 0.030, z - 0.1250, 0.014, 0.0050), (0.48, 0.31, 0.27))
        tint(front * 0.75 * bump(ax - 0.0068, z - 0.0712, 0.0032, 0.0018), (0.22, 0.11, 0.09))

        beard = smoothstep(0.066, 0.050, z - 0.36 * np.clip(ax - 0.030, 0, 1)) * smoothstep(-0.032, -0.008, z)
        moustache = bump(ax, z - 0.0620, 0.022, 0.0050)
        beard = np.maximum(beard, moustache) * smoothstep(94, 80, np.degrees(np.abs(azimuth)))
        follicles = smoothstep(0.10, 0.34, value_noise(azimuth * 250, z * 2600, 12))
        tint(beard * (self.stubble[0] + self.stubble[1] * follicles), self.beard_tone)

        lip_top = 0.0590 - 0.0070 * (ax / 0.0242) ** 1.6 - 0.0014 * np.exp(-((ax / 0.0035) ** 2))
        lip_low = 0.0362 + 0.0100 * (ax / 0.0242) ** 2.2
        lips = smoothstep(0, 0.0016, np.minimum(lip_top - z, z - lip_low)) * (ax < 0.0250) * front
        tint(lips * 0.62, (0.560, 0.365, 0.325))
        mouth_z = 0.0480 - 0.0012 * (ax / 0.026) ** 2
        tint(front * 0.85 * smoothstep(0.0265, 0.0220, ax) * np.exp(-0.5 * ((z - mouth_z) / 0.0008) ** 2), (0.20, 0.09, 0.085))

        dz = z - EYE_Z
        upper, lower, inside = self.eyelid_edges(x)
        edge = np.minimum(upper - dz, dz - lower)
        tint(front * inside * smoothstep(-0.0003, 0.0006, edge), (0.16, 0.07, 0.06))
        tint(front * inside * 0.85 * np.exp(-0.5 * ((dz - upper - 0.0002) / 0.0006) ** 2), (0.07, 0.05, 0.05))
        tint(front * inside * 0.40 * np.exp(-0.5 * ((dz - lower) / 0.0007) ** 2), (0.25, 0.14, 0.13))

        along = np.clip((ax - 0.0125) / 0.0410, 0, 1)
        brow_z = 0.1295 + 0.0078 * np.sin(along * 2.0) + 0.0010 * along
        brow_height = 0.0046 * (1 - 0.72 * along**1.6)
        hairs = 0.72 + 0.55 * value_noise((ax * 1.0 + z * 1.4) * 1500, (z - ax * 0.5) * 260, 21)
        brow = smoothstep(1.25, 0.55, np.abs(z - brow_z) / brow_height) * smoothstep(0.0105, 0.0150, ax) * smoothstep(0.0550, 0.0480, ax)
        tint(front * brow * np.clip(hairs, 0.25, 1), self.brow_tone)

        scalp = smoothstep(-0.0050, 0.0060, self.hair_inside(azimuth, z) + 0.0022 * value_noise(azimuth * 160, z * 60, 33))
        tint(scalp * 0.92, self.scalp_tone)
        glow = self.paint_marks(tint, x, azimuth, z, front, scalp)
        library = self.builder.materials
        emission = None if glow is None else library.save_image(f"skin_glow{self.variant}", glow)
        self.skin = library.make(f"Skin{self.variant}", (0.5, 0.3, 0.25), 0.52, colour_map=library.save_image(f"skin_colour{self.variant}", colour), emission_map=emission)

    def build_eyes(self):
        size = 512
        ys, xs = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
        radius, angle = np.hypot(xs, ys), np.arctan2(ys, xs)
        fibres = 0.5 + 0.5 * value_noise(angle * 22, radius * 8, 4)
        white = np.array([0.74, 0.71, 0.68]) * (1 - 0.35 * smoothstep(0.55, 1.0, radius))[..., None]
        iris = self.iris_tone * (0.45 + 0.9 * fibres)[..., None]
        ring = smoothstep(0.470, 0.440, radius)[..., None]
        colour = white * (1 - ring) + iris * ring
        colour *= (1 - 0.75 * np.exp(-0.5 * ((radius - 0.450) / 0.028) ** 2))[..., None]
        pupil = smoothstep(0.175, 0.150, radius)[..., None]
        colour = colour * (1 - pupil) + 0.01 * pupil
        glow_mask = smoothstep(0.150, 0.200, radius) * smoothstep(0.460, 0.330, radius) * (0.35 + 0.65 * fibres)
        library = self.builder.materials
        glow = library.save_image(f"eye_glow{self.variant}", glow_mask[..., None] * np.array([0.08, 0.36, 0.90]) * self.eye_glow) if self.eye_glow else None
        material = library.make(f"Eyes{self.variant}", (1, 1, 1), 0.08, colour_map=library.save_image(f"eye_colour{self.variant}", colour), emission_map=glow)
        polar = np.linspace(0.001, np.pi / 2, 20)
        around = np.linspace(0, 2 * np.pi, 33)
        p, a = np.meshgrid(polar, around, indexing="ij")
        flat = p / (np.pi / 2)
        uv = np.stack([0.5 + 0.5 * flat * np.cos(a), 0.5 + 0.5 * flat * np.sin(a)], -1)
        for side, label in ((1, "L"), (-1, "R")):
            x = side * EYE_X + EYE_RADIUS * np.sin(p) * np.cos(a)
            z = EYE_Z + EYE_RADIUS * np.sin(p) * np.sin(a)
            obj = self.builder.add_grid(self.part_name(f"Eye.{label}"), self.to_world(x, self.eye_forward + EYE_RADIUS * np.cos(p), z), material, ["head"], uv)
            self.orient(obj, (0, -1, 0))

    def orient(self, obj, direction):
        if sum((p.normal * p.area for p in obj.data.polygons), Vector()).dot(Vector(direction)) < 0:
            obj.data.flip_normals()

    def build_ear(self, side):
        radial = np.linspace(0, 1, 18)
        around = np.linspace(0, 2 * np.pi, 41)
        r, a = np.meshgrid(radial, around, indexing="ij")
        top_heavy = 1 + 0.20 * np.sin(a)
        along = r * np.cos(a) * 0.0160 * top_heavy
        up = r * np.sin(a) * 0.0295
        rim = np.exp(-0.5 * ((r - 0.86) / 0.085) ** 2) * smoothstep(-0.95, -0.35, np.sin(a) + 0.35 * np.cos(a))
        inner_fold = np.exp(-0.5 * ((r - 0.52) / 0.10) ** 2) * smoothstep(-0.3, 0.5, np.cos(a) + 0.3)
        bowl = np.exp(-0.5 * (np.hypot(along + 0.003, up + 0.002) / 0.0070) ** 2)
        lobe = bump(along, up + 0.026, 0.007, 0.006)
        lift = 0.0060 + 0.0045 * rim + 0.0028 * inner_fold - 0.0030 * bowl + 0.002 * lobe
        lift *= 1 - smoothstep(0.93, 1.0, r) * 1.3
        flare = 0.20 * (along + 0.0175)
        x = side * (0.0705 + lift + flare)
        forward = -0.010 - along - 0.16 * up
        z = 0.1060 + up
        colour = np.broadcast_to(self.ear_tone, (32, 32, 3))
        skin_name = f"EarSkin{self.variant}"
        if skin_name not in bpy.data.materials:
            library = self.builder.materials
            library.make(skin_name, (0.5, 0.3, 0.25), 0.55, colour_map=library.save_image(f"ear_colour{self.variant}", colour))
        uv = np.stack([0.5 + 0.4 * r * np.cos(a), 0.5 + 0.4 * r * np.sin(a)], -1)
        obj = self.builder.add_grid(self.part_name(f"Ear.{'L' if side > 0 else 'R'}"), self.to_world(x, forward, z), bpy.data.materials[skin_name], ["head"], uv)
        self.orient(obj, (side, 0, 0))


class VariedHead(HeadSculpt):
    def __init__(self, builder, variant):
        super().__init__(builder)
        self.variant = variant
        self.texture_size = 1024
        self.size = np.array([1.0, 1.0, 1.0])
        self.jowls, self.cheeks, self.cheek_span = 0.0, 0.0, 0.0
        self.double_chin, self.chin_spread = 0.0, 0.0
        self.eye_size, self.eye_gap = 1.0, 0.0
        self.nose_width, self.nose_out, self.nose_drop = 0.0, 0.0, 0.0
        self.mouth_width, self.mouth_drop = 0.0, 0.0
        self.brow_drop = 0.0
        self.beard_length = 0.0
        self.moustache_length = 0.0
        self.coif_opening, self.coif_lift, self.coif_inset = (60, 0.080, 0.086), 0.0165, 0.006
        self.budgets = {"Head": 6200, "Hair": 1500, "Beard": 1000, "Moustache": 700, "Ear": 320, "Eye": 260}

    def part_name(self, part):
        group = "Hair" if part.startswith(("Hair", "Ear")) else "Head"
        return f"{group}.{self.variant}.{part}"

    def surface(self, theta, z):
        x, forward = super().surface(theta, z)
        under = np.exp(-0.5 * ((z + 0.014) / 0.020) ** 2) * smoothstep(-0.2, 0.7, np.cos(theta))
        return x * (1 + self.chin_spread * under), forward + self.double_chin * under

    def to_world(self, x, forward, z):
        z = np.broadcast_to(z, x.shape)
        ax, side, front = np.abs(x), np.tanh(x / 0.008), smoothstep(0.0, 0.04, forward)
        eye = bump(ax - EYE_X, z - EYE_Z, 0.0170, 0.0130) * front
        nose = bump(ax, z - 0.0800, 0.0160, 0.0150) * front
        mouth = bump(ax, z - 0.0480, 0.0280, 0.0130) * front
        brow = bump(ax - 0.0440, z - 0.1330, 0.0170, 0.0100) * front
        jowl = smoothstep(0.118, 0.045, z) * smoothstep(-0.060, -0.005, z)
        shrink = 1 - self.eye_size
        moved_x = x - side * ((ax - EYE_X) * shrink - self.eye_gap) * eye + x * (self.nose_width * nose + self.mouth_width * mouth)
        moved_z = z - (z - EYE_Z) * shrink * eye - self.nose_drop * nose - self.mouth_drop * mouth - self.brow_drop * brow
        moved_forward = (forward + self.nose_out * nose) * (1 + 0.25 * self.jowls * jowl)
        cheek = 1 + self.cheek_span * bump(z - self.cheekbone_form[2], 0, 0.0170, 1)
        return super().to_world(moved_x * cheek * (1 + self.jowls * jowl) * self.size[0], moved_forward * self.size[1], moved_z * self.size[2])

    def build(self):
        first = len(self.builder.parts)
        super().build()
        theta, z = np.meshgrid(self.theta, self.levels)
        x, forward = self.surface(theta, z)
        rows, columns = theta.shape
        uv = np.stack(np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows)), -1)
        if self.beard_length:
            self.build_beard(x, forward, z, uv, self.beard_length)
        if self.moustache_length:
            self.build_moustache(x, forward, z, uv)
        for obj, _ in self.builder.parts[first:]:
            if self.hair_shag and ".Hair" in obj.name:
                self.builder.weld(obj)
            self.builder.simplify(obj, self.budgets[obj.name.split(".")[2]])

    def build_moustache(self, x, forward, z, uv):
        ax = np.abs(x)
        middle = 0.0625 - 11.0 * ax**2
        thickness = 0.0085 - 0.0030 * smoothstep(0.018, 0.040, ax)
        cover = smoothstep(1.25, 0.60, np.hypot((z - middle) / thickness, (ax / 0.0410) ** 4)) * smoothstep(0.0, 0.02, forward)
        strands = value_noise(x * 900, z * 130, 14)
        depth = self.moustache_length * (1 - 0.22 * np.exp(-((ax / 0.0025) ** 2))) + 0.0012 * strands
        self.add_facial_hair("Moustache", x, forward, z, uv, cover, depth, 0.45)

    def drape_coif(self, points):
        return points

    def build_coif(self, name, material, triangles):
        theta, z = np.meshgrid(self.theta, self.levels)
        x, forward = self.surface(theta, z)
        turn = np.degrees(np.abs(np.arctan2(x, forward)))
        wide, above, below = self.coif_opening
        edge = np.hypot(turn / wide, (z - 0.084) / np.where(z > 0.084, above, below)) - 1
        cover = smoothstep(-0.03, 0.05, edge)
        side_padding = 0.008 * bump(turn - 92, z - 0.105, 16, 0.030)
        offset = -self.coif_inset + (self.coif_lift + side_padding) * cover
        radial = np.stack([x, forward, np.maximum(z - 0.11, 0)], -1)
        radial /= np.linalg.norm(radial, axis=-1, keepdims=True) + 1e-9
        points = self.to_world(x + radial[..., 0] * offset, forward + radial[..., 1] * offset, z + radial[..., 2] * offset)
        uv = np.stack([theta * 1.15, z * 13], -1)
        obj = self.add_shell(name, self.drape_coif(points), edge > -0.13, material, self.skin_weights, uv)
        self.builder.simplify(obj, triangles)
