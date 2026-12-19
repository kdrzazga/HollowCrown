from common.modelling.swordplay import Dodge, FightMove, Stance, SwordHold, dodges


def club_guard():
    return Stance(
        sword=(-0.281, -0.276, 1.291), blade=(0.182, 0.248, 0.952), edge=(-0.162, -0.947, 0.278), elbow=(-0.554, 0.281, -0.784), slant=-25,
        hips=(0.0, -0.020, -0.085), hips_turn=(6, 0, 14), torso=(13, 0, 2), right_foot=(-0.125, -0.190), left_foot=(0.145, 0.240), left_arm=(-30, 16, 74),
    )


class ClubRaised(SwordHold):
    def __init__(self):
        super().__init__()
        guard = club_guard()
        self.position = (-0.315, -0.095, 1.389)
        self.blade = guard["blade"]
        self.knuckles = guard["edge"]
        self.pole = guard["elbow"]
        self.slant = guard["slant"][0]


class ClubInFist:
    def apply(self, pose):
        pose.curl("R", 74, 88, 34)
        pose.solve()


class ClubMove(FightMove):
    def create_guard(self):
        return club_guard()


class Swing(ClubMove):
    def __init__(self):
        guard = self.create_guard()
        raised = guard.vary(sword=(-0.500, -0.080, 1.419), blade=(-0.457, 0.745, 0.486), edge=(-0.518, -0.667, 0.536), elbow=(-0.551, -0.214, -0.806), slant=-25, hips=(0, 0.050, -0.070), hips_turn=(3, 0, -2), torso=(2, 2, -18), upper_torso=(-4, 5, -28), shoulder=-18, shoulder_lift=10, left_arm=(-42, 24, 40))
        start = guard.vary(sword=(-0.489, -0.356, 1.310), blade=(-0.724, -0.370, 0.582), edge=(0.117, -0.897, -0.426), elbow=(-0.370, 0.024, -0.929), slant=38, hips=(0, -0.030, -0.085), hips_turn=(5, 0, 12), torso=(7, 1, -5), upper_torso=(0, 3, -12), shoulder=-6, shoulder_lift=8, right_foot=(-0.125, -0.310), left_arm=(-16, 26, 45))
        middle = guard.vary(sword=(-0.160, -0.628, 1.200), blade=(0.179, -0.942, 0.284), edge=(0.257, -0.234, -0.938), elbow=(-0.809, 0.119, -0.576), slant=42, hips=(0, -0.120, -0.115), hips_turn=(8, 0, 24), torso=(12, 0, 9), upper_torso=(5, 0, 12), shoulder=10, shoulder_lift=2, right_foot=(-0.125, -0.400), left_arm=(16, 30, 45))
        end = guard.vary(sword=(0.158, -0.576, 1.112), blade=(0.972, -0.228, -0.049), edge=(-0.191, -0.659, -0.727), elbow=(-0.865, -0.372, -0.337), slant=42, hips=(0, -0.130, -0.130), hips_turn=(9, 0, 32), torso=(14, -2, 18), upper_torso=(8, -5, 26), shoulder=18, shoulder_lift=-4, right_foot=(-0.125, -0.400), left_arm=(34, 36, 35))
        rest = end.vary(sword=(0.203, -0.454, 1.068), blade=(0.999, 0.035, -0.018), edge=(-0.002, -0.406, -0.914), elbow=(-0.736, -0.148, -0.661), slant=42, upper_torso=(9, -6, 30))
        carried = guard.vary(sword=(-0.109, -0.524, 1.218), blade=(0.253, -0.688, 0.680), edge=(0.159, -0.664, -0.730), elbow=(-0.320, 0.352, -0.879), slant=42, hips=(0, -0.070, -0.100), torso=(13, 0, 8), right_foot=(-0.125, -0.300), left_arm=(0, 24, 60))
        super().__init__("swing", [(10, raised), (13, start), (15, middle), (17, end), (21, rest), (30, carried), (40, guard)], {"hit": [13, 17]})


class Smash(ClubMove):
    def __init__(self):
        guard = self.create_guard()
        raised = guard.vary(sword=(-0.235, -0.078, 1.735), blade=(0.070, 0.692, 0.718), edge=(0.078, -0.722, 0.688), elbow=(-0.405, -0.913, 0.052), slant=32, hips=(0, 0.030, -0.030), hips_turn=(0, 0, 4), torso=(-6, 0, -6), upper_torso=(-10, 3, -10), shoulder=-6, shoulder_lift=22, heels=(0, 10), left_arm=(-58, 20, 40))
        start = guard.vary(sword=(-0.225, -0.336, 1.615), blade=(0.167, 0.009, 0.986), edge=(0.005, -1.000, 0.008), elbow=(-0.660, -0.362, -0.658), slant=42, hips=(0, -0.040, -0.050), hips_turn=(4, 0, 12), torso=(4, 0, 2), upper_torso=(0, 0, 0), shoulder_lift=18, right_foot=(-0.125, -0.320), left_arm=(-30, 24, 40))
        middle = guard.vary(sword=(-0.160, -0.653, 1.262), blade=(0.230, -0.828, 0.512), edge=(-0.247, -0.558, -0.792), elbow=(-0.937, -0.046, -0.347), slant=42, hips=(0, -0.130, -0.130), hips_turn=(10, 0, 20), torso=(16, 0, 8), upper_torso=(12, 0, 8), shoulder=8, shoulder_lift=4, right_foot=(-0.125, -0.420), left_arm=(16, 28, 40))
        end = guard.vary(sword=(-0.117, -0.644, 0.920), blade=(0.348, -0.876, -0.335), edge=(-0.470, 0.146, -0.870), elbow=(-0.870, -0.098, -0.483), slant=42, hips=(0, -0.140, -0.180), hips_turn=(14, 0, 24), torso=(22, 0, 10), upper_torso=(18, 0, 12), shoulder=10, shoulder_lift=-6, right_foot=(-0.125, -0.420), gaze=(-14, 0), left_arm=(38, 30, 30))
        rest = end.vary(sword=(-0.130, -0.676, 0.850), blade=(0.338, -0.876, -0.345), edge=(0.084, 0.393, -0.916), elbow=(-0.870, -0.111, -0.481), slant=39)
        super().__init__("smash", [(12, raised), (15, start), (17, middle), (19, end), (25, rest), (43, guard)], {"hit": [15, 19]})


class Jab(ClubMove):
    def __init__(self):
        guard = self.create_guard()
        coil = guard.vary(sword=(-0.296, -0.277, 1.186), blade=(0.295, -0.867, 0.401), edge=(-0.291, -0.482, -0.827), elbow=(-0.537, 0.284, -0.795), slant=40, hips=(0, 0.030, -0.090), torso=(8, 0, -12))
        hit = guard.vary(sword=(-0.160, -0.889, 1.230), blade=(0.349, -0.867, 0.357), edge=(0.209, -0.299, -0.931), elbow=(-0.785, 0.132, -0.605), slant=42, hips=(0, -0.110, -0.100), torso=(16, 0, 22), shoulder=14, right_foot=(-0.125, -0.330), left_arm=(10, 26, 50))
        super().__init__("jab", [(7, coil), (12, hit), (14, hit), (26, guard)], {"hit": [10, 14]})


class ClubBlock(ClubMove):
    def __init__(self):
        guard = self.create_guard()
        raised = guard.vary(sword=(-0.284, -0.416, 1.486), blade=(0.985, -0.050, 0.165), edge=(-0.113, -0.912, 0.395), elbow=(-0.885, 0.184, -0.427), slant=12, hips=(0, -0.010, -0.130), hips_turn=(4, 0, 4), torso=(6, 0, 0), gaze=(4, 0), left_arm=(-60, 12, 60), support=1)
        struck = raised.vary(sword=(-0.275, -0.360, 1.430), blade=(0.996, -0.045, 0.076), edge=(-0.063, -0.964, 0.259), elbow=(-0.933, 0.167, -0.319), slant=9, hips=(0, 0.060, -0.190), torso=(-1, 0, 0))
        rising = guard.vary(sword=(-0.319, -0.416, 1.390), blade=(0.469, -0.449, 0.760), edge=(-0.552, -0.821, -0.145), elbow=(-0.671, 0.305, -0.676), slant=33, left_arm=(-45, 14, 68), support=0.3)
        super().__init__("block", [(3, rising), (7, raised), (9, raised), (11, struck), (16, raised), (19, raised), (25, rising), (31, guard)], {"block": [6, 19]})


class ClubDodge(Dodge):
    def create_guard(self):
        return club_guard()

    def hand_pull(self):
        return -0.01


def club_moves():
    return [Swing(), Smash(), Jab(), ClubBlock(), *dodges(ClubDodge)]
