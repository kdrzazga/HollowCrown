import numpy as np

from common.modelling.sculpting import bump, monotone_curve, smoothstep, value_noise


class DistinctFace:
    def __init__(self, builder, variant):
        super().__init__(builder, variant)
        self.nose_reach, self.nose_hook, self.nose_bend = 0.0, 0.0, 0.0
        self.brow_ridge, self.lip_fullness = 0.0, 0.0
        self.chin_forward, self.chin_cleft = 0.0, 0.0
        self.cheek_hollow, self.cheek_fullness, self.eye_bags = 0.0, 0.0, 0.0
        self.face_length, self.forehead_height = 0.0, 0.0
        self.jaw_width, self.chin_width, self.temple_width = 0.0, 0.0, 0.0
        self.boxiness, self.crown_height = 0.0, 0.0
        self.lid_opening, self.brow_lift = 1.0, 0.0
        self.ear_size = 1.0
        self.placing_ear = False
        self.shape()

    def shape(self):
        raise NotImplementedError

    def colour(self, skin, hair, iris):
        skin, hair = np.array(skin), np.array(hair)
        self.skin_tone = skin
        self.ear_tone = skin * (0.92, 0.80, 0.76)
        self.hair_dark, self.hair_range = hair, hair * 0.75 + 0.020
        self.scalp_tone = tuple(skin * 0.25 + hair * 0.85)
        self.brow_tone = tuple(hair * 1.05)
        self.beard_tone = tuple(skin * 0.40 + hair * 0.60)
        self.iris_tone = np.array(iris)

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        along = monotone_curve([0.068, 0.0755, 0.083, 0.105, 0.124, 0.136], [0, 0.85, 1.0, 0.72, 0.22, 0], np.clip(z, 0.068, 0.136))
        out += self.nose_reach * along * np.exp(-0.55 * (ax / 0.0085) ** 2.4)
        out += self.nose_hook * bump(ax, z - 0.1030, 0.0062, 0.0095)
        out += self.brow_ridge * (bump(ax - 0.0270, z - 0.1370, 0.0230, 0.0062) + 0.7 * bump(ax, z - 0.1380, 0.0120, 0.0060))
        lip_span = np.clip(1 - (ax / 0.0245) ** 2, 0, 1)
        out += self.lip_fullness * lip_span * (np.exp(-0.5 * ((z - 0.0540) / 0.0036) ** 2) + 1.15 * np.exp(-0.5 * ((z - 0.0412) / 0.0044) ** 2))
        out += self.chin_forward * bump(ax, z - 0.0140, 0.0190, 0.0120)
        out -= self.chin_cleft * bump(ax, z - 0.0130, 0.0022, 0.0075)
        out -= self.cheek_hollow * bump(ax - 0.0430, z - 0.0630, 0.0120, 0.0170)
        out += self.cheek_fullness * bump(ax - 0.0400, z - 0.0720, 0.0170, 0.0170)
        return out + self.eye_bags * bump(ax - 0.0300, z - 0.1000, 0.0120, 0.0035)

    def eyelid_edges(self, x):
        upper, lower, inside = super().eyelid_edges(x)
        return upper * self.lid_opening, lower * self.lid_opening, inside

    def build_ear(self, side):
        self.placing_ear = True
        super().build_ear(side)
        self.placing_ear = False

    def to_world(self, x, forward, z):
        z = np.broadcast_to(z, x.shape)
        if self.placing_ear:
            x = np.sign(x) * (0.0705 + (np.abs(x) - 0.0705) * self.ear_size)
            forward, z = -0.010 + (forward + 0.010) * self.ear_size, 0.106 + (z - 0.106) * self.ear_size
        ax, front = np.abs(x), smoothstep(0.0, 0.04, forward)
        corner = np.sin(2 * np.arctan2(ax, forward)) ** 2 * smoothstep(-0.010, 0.030, z)
        spread = 1 + self.boxiness * corner + self.temple_width * smoothstep(0.110, 0.165, z)
        wide = spread + self.jaw_width * bump(z - 0.032, 0, 0.026, 1) + self.chin_width * bump(z - 0.012, 0, 0.014, 1) * front
        bend = self.nose_bend * bump(ax, z - 0.0930, 0.0130, 0.0120) * front
        lengthened = z - self.face_length * smoothstep(0.1150, 0.0, z) * smoothstep(-0.075, -0.004, z)
        raised = lengthened + self.forehead_height * smoothstep(0.1200, 0.1900, z)
        arched = raised + self.brow_lift * bump(ax - 0.0190, z - 0.1340, 0.0200, 0.0085) * front
        return super().to_world(x * wide + bend, forward * spread, arched)


class LongNose(DistinctFace):
    def shape(self):
        self.cheekbone_form, self.cheek_span = (0.0040, 0.0455, 0.0880, 0.0110, 0.0100), -0.02
        self.size = self.size * (0.965, 1.0, 1.0)
        self.nose_reach, self.nose_hook = 0.0170, 0.0060
        self.nose_width, self.nose_out, self.nose_drop = 0.02, 0.0, 0.0085
        self.eye_size, self.eye_gap = 0.88, -0.0016
        self.lid_opening = 0.88
        self.brow_ridge, self.brow_drop = 0.0022, 0.0020
        self.chin_forward, self.chin_width = -0.0070, -0.08
        self.mouth_width = -0.10
        self.cheek_hollow = 0.0020


class BigEyes(DistinctFace):
    def shape(self):
        self.cheekbone_form, self.cheek_span = (0.0085, 0.0400, 0.0840, 0.0130, 0.0110), 0.0
        self.size = self.size * (1.0, 0.985, 0.965)
        self.eye_size, self.eye_gap = 1.54, 0.0046
        self.lid_opening = 1.16
        self.brow_drop, self.brow_lift = -0.0040, 0.0080
        self.nose_width, self.nose_out, self.nose_drop = -0.10, -0.0060, -0.0050
        self.mouth_width, self.mouth_drop = -0.16, 0.0005
        self.lip_fullness = 0.0020
        self.chin_width, self.jaw_width = -0.10, -0.07
        self.cheek_fullness = 0.0040


class LongFace(DistinctFace):
    def shape(self):
        self.cheekbone_form, self.cheek_span = (0.0130, 0.0530, 0.1015, 0.0085, 0.0055), 0.045
        self.size = self.size * (0.915, 0.985, 1.0)
        self.face_length, self.forehead_height = 0.0310, 0.0070
        self.eye_size, self.eye_gap = 0.92, 0.0004
        self.lid_opening = 0.86
        self.eye_bags = 0.0026
        self.nose_width, self.nose_out, self.nose_drop = 0.04, 0.0010, 0.0040
        self.mouth_width, self.mouth_drop = -0.02, 0.0030
        self.chin_forward, self.chin_width = 0.0050, 0.05
        self.cheek_hollow = 0.0052
        self.brow_drop = -0.0010


class SquareHead(DistinctFace):
    def shape(self):
        self.cheekbone_form, self.cheek_span = (0.0030, 0.0570, 0.0930, 0.0180, 0.0120), 0.015
        self.size = self.size * (1.025, 1.0, 0.965)
        self.jowls, self.double_chin, self.chin_spread = self.jowls * 0.2, self.double_chin * 0.3, 0.0
        self.boxiness, self.jaw_width, self.chin_width = 0.095, 0.115, 0.30
        self.temple_width, self.forehead_height = 0.035, -0.0090
        self.brow_ridge, self.brow_drop = 0.0050, 0.0045
        self.eye_size, self.eye_gap = 0.80, 0.0014
        self.lid_opening = 0.85
        self.nose_width, self.nose_out, self.nose_drop = 0.46, -0.0015, -0.0005
        self.nose_bend = 0.0038
        self.mouth_width = 0.18
        self.chin_forward, self.chin_cleft = 0.0055, 0.0030
        self.ear_size = 1.06


class EggHead(DistinctFace):
    def shape(self):
        self.cheekbone_form, self.cheek_span = (0.0005, 0.0480, 0.0930, 0.0130, 0.0090), -0.04
        self.size = self.size * (0.985, 1.0, 1.0)
        self.bald = True
        self.crown_height = 0.0440
        self.neck_size = tuple(size * 0.88 for size in self.neck_size)
        self.budgets |= {"Hair": 3000}
        self.temple_width = 0.045
        self.jaw_width, self.chin_width = -0.160, -0.16
        self.jowls, self.double_chin = self.jowls * 0.4, self.double_chin * 0.5
        self.eye_size, self.eye_gap = 0.98, -0.0002
        self.brow_drop = -0.0040
        self.nose_width, self.nose_out, self.nose_drop = 0.18, -0.0015, 0.0010
        self.mouth_width, self.lip_fullness = -0.08, 0.0012
        self.chin_forward = -0.0020
        self.ear_size = 1.16

    def colour(self, skin, hair, iris):
        super().colour(skin, hair, iris)
        self.scalp_tone = tuple(self.reference_tone * (0.97, 0.95, 0.94))

    def build_hair(self, x, forward, z, uv):
        super().build_hair(x, forward, z, uv)
        first = int(np.searchsorted(self.levels, 0.150))
        rise = np.clip((z - 0.150) / 0.085, 0, 1)
        swell = 1.0018 + 0.050 * np.sin(np.pi * rise) ** 1.6
        points = self.to_world(x * swell, forward * swell, z + self.crown_height * rise**1.5)
        self.builder.add_grid(self.part_name("Hair"), points[first:, ::2], self.skin, ["head"], uv[first:, ::2])


class Receding:
    def hairline(self, azimuth):
        turn = np.degrees(np.abs(azimuth))
        return super().hairline(azimuth) + 0.030 * bump(turn - 34, 0, 17, 1)


class RoughFringe:
    def hairline(self, azimuth):
        turn = np.degrees(np.abs(azimuth))
        angles = [0, 25, 45, 58, 70, 80, 88, 98, 112, 130, 180]
        heights = [0.1560, 0.1580, 0.1540, 0.1300, 0.1000, 0.0820, 0.0780, 0.0880, 0.0760, 0.0440, 0.0160]
        return monotone_curve(angles, heights, turn) + 0.008 * value_noise(azimuth * 11, azimuth * 0 + 3, 23) * smoothstep(180, 158, turn)


class Cropped:
    def hairline(self, azimuth):
        angles = [0, 30, 46, 54, 62, 70, 77, 86, 93, 99, 112, 125, 150, 180]
        heights = [0.1740, 0.1740, 0.1730, 0.1620, 0.1380, 0.1140, 0.0960, 0.0930, 0.1080, 0.1230, 0.1130, 0.0780, 0.0480, 0.0440]
        return monotone_curve(angles, heights, np.degrees(np.abs(azimuth)))


class LongLocks:
    def hairline(self, azimuth):
        turn = np.degrees(np.abs(azimuth))
        angles = [0, 20, 40, 52, 62, 72, 84, 96, 110, 130, 180]
        heights = [0.1880, 0.1840, 0.1740, 0.1480, 0.1150, 0.0800, 0.0420, 0.0150, -0.0150, -0.0350, -0.0400]
        return monotone_curve(angles, heights, turn) + 0.007 * value_noise(azimuth * 9, azimuth * 0 + 2, 5) * smoothstep(180, 158, turn)
