from mathutils import Matrix, Quaternion, Vector

from common.modelling.fallplay import Course, Death, Knockdown


class HoundFallPose:
    def __init__(self, **changes):
        self.values = {
            "body": (0.0, 0.290, 0.640), "hips": (0.0, 0.0, 0.0), "spine": (0.0, 0.0, 0.0), "chest": (0.0, 0.0, 0.0), "neck": (0.0, 0.0, 0.0), "head": (0.0, 0.0, 0.0),
            "jaw": 4.0, "ears": 0.0, "tail": (0.0, 0.0),
            "front.L": (0.118, -0.262, 0.105), "front.R": (-0.118, -0.262, 0.105), "hind.L": (0.112, 0.390, 0.215), "hind.R": (-0.112, 0.390, 0.215),
            "front_bend": 0.0, "hind_bend": 0.0, "upright": 1.0,
        }
        unknown = set(changes) - set(self.values)
        if unknown:
            raise ValueError(f"Unknown hound fall pose fields: {sorted(unknown)}")
        self.values |= changes

    def vary(self, **changes):
        return type(self)(**{**self.values, **changes})

    def __getitem__(self, name):
        return self.values[name]

    def apply(self, pose):
        pitch, roll, yaw = self["hips"]
        pose.rotate("hips", pitch=pitch, roll=roll, yaw=yaw, shift=Vector(self["body"]) - pose.heads["hips"])
        for bone in ("spine", "chest", "neck", "head"):
            pose.rotate(bone, *self[bone])
        pose.rotate("jaw", pitch=self["jaw"])
        for label, sign in (("L", 1), ("R", -1)):
            pose.rotate(f"ear.{label}", pitch=-self["ears"], yaw=sign * self["ears"] * 0.5)
        lift, wag = self["tail"]
        for index in range(1, 4):
            pose.rotate(f"tail{index}", pitch=lift / 3, yaw=wag / 3)
        pose.solve()
        for limb in pose.skeleton.limbs():
            self.place_paw(pose, limb)
        pose.solve()

    def place_paw(self, pose, limb):
        pair, label = limb.end.replace("paw_front", "front").replace("hock", "hind").split(".")
        pole = pose.delta["hips"].to_3x3() @ Vector(limb.rest_pole)
        end = pose.reach(*limb.bones, Vector(self[f"{pair}.{label}"]), pole, limb.rest_pole)
        limp = pose.fixed[limb.lower].to_quaternion() @ Matrix.Rotation(self[f"{pair}_bend"], 3, "X").to_quaternion()
        turn = limp.slerp(Quaternion(), self["upright"])
        pose.fixed[limb.end] = Matrix.Translation(end) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-pose.heads[limb.end])


class Sideways(Course):
    def __init__(self):
        super().__init__("aside", (0.16, 0.0), 14)

    def falling(self):
        struck = HoundFallPose(
            body=(0.070, 0.300, 0.570), hips=(0, 14, -4), spine=(2, 4, -5), chest=(3, 4, -8), neck=(10, 0, -16), head=(6, 8, -14), jaw=24.0, ears=30.0, tail=(-10, 10),
            **{"front.L": (0.150, -0.270, 0.105), "front.R": (-0.120, -0.260, 0.120)},
        )
        buckling = struck.vary(
            body=(0.190, 0.310, 0.340), hips=(0, 48, -4), spine=(0, 6, -4), chest=(0, 6, -6), neck=(4, 0, -20), head=(0, 10, -16), upright=0.4,
            **{"front.L": (0.060, -0.330, 0.090), "front.R": (-0.200, -0.300, 0.170), "hind.L": (0.060, 0.400, 0.140), "hind.R": (-0.180, 0.350, 0.260)},
        )
        return [(5, struck, False), (10, buckling, False)]

    def flat(self):
        return HoundFallPose(
            body=(0.300, 0.300, 0.130), hips=(0, 90, 0), jaw=12.0, tail=(0, -10), upright=0.0,
            **{"front.L": (-0.130, -0.320, 0.050), "front.R": (-0.110, -0.200, 0.130), "hind.L": (-0.100, 0.420, 0.050), "hind.R": (-0.080, 0.330, 0.140)},
        )

    def winded(self):
        flat = self.flat()
        bounced = flat.vary(neck=(0, 0, -12), head=(0, 0, -10), **{"front.R": (-0.080, -0.240, 0.240), "hind.R": (-0.060, 0.350, 0.250)})
        stirring = flat.vary(neck=(16, -6, -20), head=(0, 0, -14), jaw=20.0, **{"front.R": (-0.080, -0.330, 0.160), "hind.R": (-0.040, 0.260, 0.160)})
        return [(self.lands, bounced, False), (20, flat, True), (30, stirring, False)]

    def lifeless(self):
        bounced = self.flat().vary(neck=(0, 0, -10), head=(0, 0, -8), **{"front.R": (-0.080, -0.240, 0.240), "hind.R": (-0.060, 0.350, 0.250)})
        limp = self.flat().vary(neck=(-14, 0, 0), head=(-6, 0, 0), jaw=20.0, **{"front.R": (-0.120, -0.230, 0.120), "hind.R": (-0.090, 0.380, 0.130)})
        return [(self.lands, bounced, False), (21, limp.vary(neck=(-8, 0, 0), jaw=12.0), True), (34, limp, True)]

    def rising(self):
        crouched = HoundFallPose(
            body=(0.210, 0.300, 0.260), hips=(0, 24, 0), spine=(0, -8, 0), chest=(-4, -10, 0), neck=(6, 0, 0), head=(-6, 0, 0), jaw=16.0, ears=20.0, tail=(0, 0), upright=1.0,
            **{"front.L": (0.270, -0.400, 0.105), "front.R": (0.030, -0.400, 0.105), "hind.L": (0.300, 0.350, 0.150), "hind.R": (0.020, 0.370, 0.170)},
        )
        heaving = crouched.vary(
            body=(0.170, 0.300, 0.420), hips=(-12, 4, 0), spine=(-2, 0, 0), chest=(0, 0, 0), neck=(10, 0, 0), head=(-4, 0, 0), ears=30.0,
            **{"front.L": (0.280, -0.320, 0.105), "front.R": (0.040, -0.290, 0.105), "hind.L": (0.275, 0.400, 0.200), "hind.R": (0.045, 0.380, 0.200)},
        )
        return [(40, crouched, False), (49, heaving, False)], 62


def hound_falls(guard):
    return [Knockdown(guard, Sideways()), Death(guard, Sideways())]
