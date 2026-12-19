from mathutils import Vector

from common.modelling.motions import key
from common.modelling.swordplay import Dodge, DrawSword, FightMove, Stance, SwordHold, dodges


def knife_guard():
    return Stance(
        sword=(-0.217, -0.397, 1.162), blade=(0.247, -0.856, 0.454), edge=(-0.187, -0.502, -0.844), elbow=(-0.337, 0.361, -0.870), slant=41,
        hips=(0.0, -0.030, -0.100), hips_turn=(5, 0, 14), torso=(9, 0, 4), right_foot=(-0.120, -0.185), left_foot=(0.145, 0.215), heels=(0, 8), left_arm=(-34, 8, 88),
    )


class KnifeHold(SwordHold):
    def __init__(self):
        super().__init__()
        self.position = (-0.270, -0.290, 1.110)
        self.blade = (0.16, -0.84, 0.52)
        self.knuckles = (0.0, -0.52, -0.84)
        self.slant = 18.0


class DrawDagger(DrawSword):
    def __init__(self, blade_length, girth):
        super().__init__(blade_length, girth)
        self.guard = knife_guard()


class KnifeMove(FightMove):
    def create_guard(self):
        return knife_guard()


class KnifeCut(KnifeMove):
    def right_to_left(self, guard):
        raised = guard.vary(sword=(-0.425, -0.237, 1.324), blade=(-0.720, -0.253, 0.646), edge=(0.038, -0.944, -0.328), elbow=(-0.285, -0.145, -0.948), slant=46, hips=(0, 0.010, -0.085), hips_turn=(3, 0, 6), torso=(4, 1, -14), upper_torso=(-2, 3, -16), shoulder=-12, shoulder_lift=8)
        middle = guard.vary(sword=(-0.170, -0.540, 1.200), blade=(-0.047, -0.927, 0.372), edge=(0.513, -0.342, -0.787), elbow=(-0.413, 0.280, -0.866), slant=46, hips=(0, -0.070, -0.110), hips_turn=(6, 0, 18), torso=(10, 0, 8), upper_torso=(3, 0, 8), shoulder=8, right_foot=(-0.120, -0.290), left_arm=(-20, 14, 88))
        end = guard.vary(sword=(0.089, -0.467, 1.066), blade=(0.843, -0.538, 0.013), edge=(0.103, 0.138, -0.985), elbow=(-0.587, 0.172, -0.791), slant=46, hips=(0, -0.080, -0.120), hips_turn=(7, 0, 24), torso=(12, -1, 14), upper_torso=(5, -3, 18), shoulder=14, right_foot=(-0.120, -0.290), left_arm=(-8, 18, 84))
        return raised, middle, end


class Slash(KnifeCut):
    def __init__(self):
        guard = self.create_guard()
        raised, middle, end = self.right_to_left(guard)
        super().__init__("slash", [(5, raised), (8, middle), (10, end), (12, end), (21, guard)], {"hit": [6, 10]})


class Flurry(KnifeCut):
    def __init__(self):
        guard = self.create_guard()
        raised, middle, end = self.right_to_left(guard)
        back = middle.vary(sword=(-0.200, -0.570, 1.220), blade=(0.313, -0.924, 0.221), edge=(-0.031, -0.243, -0.970), elbow=(-0.789, 0.149, -0.596), slant=46, hips=(0, -0.120, -0.115), right_foot=(-0.120, -0.340))
        wide = guard.vary(sword=(-0.398, -0.352, 1.274), blade=(-0.624, -0.492, 0.607), edge=(0.001, -0.778, -0.629), elbow=(-0.246, 0.071, -0.967), slant=46, hips=(0, -0.110, -0.110), hips_turn=(5, 0, 8), torso=(7, 0, -10), upper_torso=(0, 2, -12), shoulder=-6, right_foot=(-0.120, -0.340))
        coil = guard.vary(sword=(-0.268, -0.400, 1.168), blade=(0.256, -0.902, 0.348), edge=(-0.348, -0.422, -0.837), elbow=(-0.426, 0.355, -0.832), slant=46, hips=(0, -0.100, -0.115), torso=(8, 0, -8), right_foot=(-0.120, -0.340))
        stab = guard.vary(sword=(-0.150, -1.014, 1.200), blade=(0.340, -0.874, 0.348), edge=(-0.808, -0.461, -0.367), elbow=(-0.491, 0.202, -0.847), slant=46, hips=(0, -0.250, -0.140), hips_turn=(8, 0, 22), torso=(13, 0, 22), shoulder=14, right_foot=(-0.120, -0.520), heels=(0, 18), left_arm=(-4, 20, 80))
        super().__init__("flurry", [(5, raised), (8, middle), (10, end), (14, back), (17, wide), (21, coil), (26, stab), (28, stab), (41, guard)], {"hit": [6, 10], "second_hit": [12, 17], "third_hit": [24, 28]})


class Stab(KnifeMove):
    def __init__(self):
        guard = self.create_guard()
        coil = guard.vary(sword=(-0.263, -0.292, 1.153), blade=(0.262, -0.903, 0.339), edge=(-0.185, -0.392, -0.901), elbow=(-0.425, 0.352, -0.834), slant=46, hips=(0, 0.015, -0.110), torso=(6, 0, -12))
        hit = guard.vary(sword=(-0.155, -0.897, 1.190), blade=(0.340, -0.877, 0.339), edge=(-0.757, -0.469, -0.455), elbow=(-0.435, 0.212, -0.875), slant=46, hips=(0, -0.140, -0.125), hips_turn=(7, 0, 20), torso=(12, 0, 24), shoulder=14, right_foot=(-0.120, -0.350), left_arm=(-10, 18, 84))
        super().__init__("stab", [(4, coil), (8, hit), (10, hit), (19, guard)], {"hit": [6, 10]})


class LeftHandMove(KnifeMove):
    def __init__(self, name, keys, windows, hand_keys):
        super().__init__(name, keys, windows)
        self.marks = [0, *(frame for frame, *_ in hand_keys), keys[-1][0]]
        self.wrist, self.elbow, self.turn, self.flex, self.grasp = ([resting, *values, resting] for values, resting in zip(list(zip(*hand_keys))[1:], (None, None, 0, 0, 0)))

    def blend(self, values, frame, resting):
        filled = [resting if value is None else value for value in values]
        return Vector([key(self.marks, [value[axis] for value in filled], frame) for axis in range(3)])

    def apply(self, pose, frame):
        super().apply(pose, frame)
        chest = pose.delta["chest"]
        shoulder, elbow, wrist = (chest.inverted() @ pose.point(f"{bone}.L") for bone in ("upper_arm", "forearm", "hand"))
        along = (wrist - shoulder).normalized()
        bend = (elbow - shoulder) - along * (elbow - shoulder).dot(along)
        target = chest @ self.blend(self.wrist, frame, wrist)
        pole = chest.to_3x3() @ self.blend(self.elbow, frame, bend.normalized())
        turn, flex, grasp = (key(self.marks, values, frame) for values in (self.turn, self.flex, self.grasp))
        pose.place_wrist("L", target, pole, turn, flex)
        pose.curl("L", 26 + 40 * grasp, 32 + 48 * grasp, 10 + 22 * grasp)
        pose.solve()


class Disarm(LeftHandMove):
    def __init__(self):
        guard = self.create_guard()
        catch = guard.vary(sword=(-0.021, -0.450, 1.283), blade=(0.308, -0.444, 0.842), edge=(0.387, -0.750, -0.537), elbow=(-0.177, 0.358, -0.917), slant=43, hips=(0, -0.010, -0.115), torso=(6, 0, 16))
        turn = guard.vary(sword=(-0.262, -0.417, 1.080), blade=(-0.055, -0.794, 0.605), edge=(-0.147, -0.593, -0.792), elbow=(-0.163, 0.365, -0.917), slant=26, hips=(0, -0.060, -0.125), torso=(10, 0, 2), right_foot=(-0.120, -0.270))
        shove = turn.vary(sword=(-0.313, -0.316, 1.067), blade=(-0.089, -0.743, 0.664), edge=(-0.377, -0.592, -0.713), elbow=(-0.123, 0.341, -0.932), slant=5, hips=(0, -0.150, -0.120), hips_turn=(7, 0, 2), torso=(14, 0, -18), right_foot=(-0.120, -0.300))
        ready, pushed = (0.230, -0.240, 1.350), (0.300, -0.465, 1.420)
        hand_keys = [(7, ready, (0.80, 0.30, -0.55), -20, -15, 0.0), (11, ready, (0.80, 0.30, -0.55), -45, -35, -0.5), (16, pushed, (0.80, 0.05, -0.60), -60, -42, -0.6), (19, pushed, (0.80, 0.05, -0.60), -60, -42, -0.6)]
        super().__init__("disarm", [(4, catch), (7, catch), (11, turn), (16, shove), (19, shove), (31, guard)], {"parry": [2, 8], "disarm": [13, 19]}, hand_keys)


class Refuse(LeftHandMove):
    def __init__(self):
        guard = self.create_guard()
        lowered = guard.vary(sword=(-0.342, -0.182, 0.935), blade=(0.098, -0.926, -0.364), edge=(-0.240, 0.333, -0.912), elbow=(-0.346, 0.649, -0.678), slant=46, hips=(0, 0.015, -0.030), hips_turn=(1, 0, 8), torso=(2, 0, -6), heels=(0, 0))
        offered = lowered.vary(gaze=(3, 0), torso=(5, 0, -10))
        hand_keys = [(14, (0.270, -0.330, 1.300), (0.65, 0.30, -0.70), -50, -34, -0.5), (24, (0.280, -0.375, 1.330), (0.65, 0.30, -0.70), -56, -38, -0.6), (46, (0.280, -0.375, 1.320), (0.65, 0.30, -0.70), -56, -38, -0.6)]
        super().__init__("refuse", [(14, lowered), (24, offered), (46, offered), (64, guard)], {"refuse": [10, 50]}, hand_keys)


class ThrowKnife(LeftHandMove):
    def __init__(self):
        guard = self.create_guard()
        grab = guard.vary(sword=(-0.231, -0.359, 1.127), blade=(0.259, -0.836, 0.483), edge=(-0.172, -0.532, -0.829), elbow=(-0.329, 0.362, -0.872), slant=32, torso=(10, 0, -2), gaze=(4, 0))
        cocked = guard.vary(sword=(-0.209, -0.412, 1.170), blade=(0.289, -0.776, 0.561), edge=(-0.081, -0.603, -0.793), elbow=(-0.206, 0.373, -0.905), slant=46, hips=(0, 0.020, -0.090), hips_turn=(2, 0, 12), torso=(1, 0, 4), upper_torso=(-4, -3, 2))
        release = guard.vary(sword=(-0.291, -0.238, 1.103), blade=(0.232, -0.845, 0.481), edge=(-0.241, -0.529, -0.814), elbow=(-0.417, 0.353, -0.837), slant=16, hips=(0, -0.070, -0.105), hips_turn=(6, 0, 4), torso=(12, 0, -14), upper_torso=(5, 2, -12), right_foot=(-0.120, -0.215))
        follow = release.vary(sword=(-0.300, -0.220, 1.100), torso=(15, 0, -18), hips=(0, -0.080, -0.115))
        reach, forward = (0.55, 0.15, -0.85), (0.75, 0.05, -0.65)
        hand_keys = [(7, (0.195, -0.235, 1.285), reach, 10, 28, 1.0), (9, (0.195, -0.235, 1.285), reach, 10, 28, 1.0), (16, (0.285, -0.115, 1.640), (0.70, -0.70, -0.10), 0, -12, 1.0), (20, (0.235, -0.475, 1.480), forward, 10, 10, 0.5), (24, (0.140, -0.440, 1.230), forward, 15, 18, 0.0)]
        super().__init__("throw", [(8, grab), (16, cocked), (20, release), (24, follow), (38, guard)], {"throw": [18, 21]}, hand_keys)
        self.events = {"knife_to_hand": 8, "knife_released": 20}


class KnifeDodge(Dodge):
    def create_guard(self):
        return knife_guard()


def knife_moves():
    return [Slash(), Stab(), Flurry(), ThrowKnife(), Disarm(), Refuse(), *dodges(KnifeDodge)]
