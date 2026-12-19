from common.modelling.wardenplay import WardenMove, WardenStance


class GraftStance(WardenStance):
    def extra_values(self):
        return {"palm": (0.150, -0.480, 1.330), "palm_elbow": (0.55, 0.15, -0.85), "palm_turn": (0.0,), "palm_flex": (0.0,), "palm_share": (0.0,), "palm_curl": (0.0,)}

    def pose_support(self, pose, grip):
        share = self["palm_share"][0]
        curl = self["palm_curl"][0] * share
        pose.curl("L", 26 + curl, 32 + curl * 1.2, 10 + curl * 0.4)
        if share < 0.01:
            return
        pose.solve()
        hips = self["hips"]
        shoulder, elbow, start = (pose.point(f"{bone}.L") for bone in ("upper_arm", "forearm", "hand"))
        along = (start - shoulder).normalized()
        resting = (elbow - shoulder) - along * (elbow - shoulder).dot(along)
        goal = type(start)((self["palm"][0] + hips[0], self["palm"][1] + hips[1], self["palm"][2]))
        pole = resting.normalized().lerp(type(start)(self["palm_elbow"]).normalized(), share)
        pose.place_wrist("L", start.lerp(goal, share), pole, self["palm_turn"][0] * share, self["palm_flex"][0] * share)


class GraftMove(WardenMove):
    def __init__(self, name, keys, windows, travel=(0.0, 0.0), travel_frames=(0, 1)):
        super().__init__(name, [(frame, GraftStance(**stance.values)) for frame, stance in keys], windows, travel, travel_frames)

    def create_guard(self):
        return GraftStance()


class Ironhand(GraftMove):
    def __init__(self):
        guard = self.create_guard()
        fist = {"palm_turn": -55, "palm_curl": 48, "palm_share": 1}
        coiled = guard.vary(**fist, blade=(0.010, -0.790, 0.610), edge=(-0.110, -0.600, -0.790), palm=(0.260, -0.120, 1.180), palm_elbow=(0.60, 0.80, -0.30), sword=(-0.260, -0.360, 1.110), hips=(0, 0.050, -0.100), hips_turn=(4, 0, 26), torso=(4, 0, 20))
        struck = guard.vary(**fist, palm=(0.020, -0.755, 1.340), blade=(-0.260, -0.750, 0.610), edge=(-0.310, -0.530, -0.790), sword=(-0.380, -0.420, 1.080), hips=(0, -0.340, -0.140), hips_turn=(8, 0, -16), torso=(14, 0, -28), shoulder=-8, left_foot=(0.135, -0.520), foot_yaw=(-16, 2), heels=(24, 0))
        back = guard.vary(hips=(0, -0.140, -0.100), left_foot=(0.135, -0.520), foot_yaw=(-10, 14), sword=(-0.270, -0.470, 1.130))
        super().__init__("ironhand", [(10, coiled), (14, coiled), (19, struck), (23, struck), (31, back), (43, guard)], {"shove": [17, 23]})


class Wardweave(GraftMove):
    def __init__(self):
        guard = self.create_guard()
        palm = {"palm_turn": -90, "palm_flex": -38, "palm_curl": -22, "palm_share": 1, "palm_elbow": (0.45, 0.05, -0.90)}
        raised = guard.vary(**palm, palm=(0.110, -0.470, 1.350), hips=(0, -0.020, -0.100), hips_turn=(3, 0, -2), torso=(5, 0, -14), sword=(-0.330, -0.300, 1.090), gaze=(2, 0))
        pressed = raised.vary(palm=(0.110, -0.430, 1.340), hips=(0, 0.030, -0.125), torso=(2, 0, -15))
        super().__init__("wardweave", [(9, raised), (22, raised), (26, pressed), (34, raised), (44, raised), (56, guard)], {"ward": [8, 45]})


class Stormstride(GraftMove):
    def __init__(self):
        guard = self.create_guard()
        travel = (0.0, -2.40)
        coiled = guard.vary(hips=(0, 0.060, -0.190), torso=(16, 0, -10), blade=(0.010, -0.790, 0.610), edge=(-0.110, -0.600, -0.790), sword=(-0.270, -0.250, 1.020), heels=(0, 20), left_arm=(30, 20, 60))
        first = coiled.vary(hips=(0, -0.560, -0.150), torso=(24, 0, -8), sword=(-0.270, -0.900, 1.060), left_foot=(0.120, -0.850), heels=(40, 0))
        second = coiled.vary(hips=(0, -1.340, -0.140), torso=(24, 0, -4), sword=(-0.270, -1.700, 1.080), left_foot=(0.120, -0.850), right_foot=(-0.110, -1.640), heels=(0, 44), left_arm=(-20, 18, 70))
        third = coiled.vary(hips=(0, -2.060, -0.150), torso=(20, 0, -6), sword=(-0.260, -2.380, 1.130), left_foot=(0.130, -2.130), right_foot=(-0.110, -1.640), heels=(44, 0), left_arm=(10, 24, 60))
        hit = guard.moved(travel).vary(
            sword=(-0.149, -3.420, 1.180), blade=(0.340, -0.884, 0.322), edge=(-0.328, -0.432, -0.840), elbow=(-0.472, 0.201, -0.858), slant=46,
            hips=(0, -2.560, -0.150), hips_turn=(6, 0, 22), torso=(12, 0, 22), shoulder=12, right_foot=(-0.105, -2.860), left_foot=(0.135, -2.130), heels=(0, 14), left_arm=(30, 34, 25),
        )
        settling = guard.moved(travel).vary(hips=(0, -2.460, -0.090), left_foot=(0.135, -2.130))
        super().__init__("stormstride", [(10, coiled), (14, first), (18, second), (22, third), (26, hit), (30, hit), (38, settling), (46, guard)], {"dash": [11, 23], "hit": [24, 30]}, travel, (10, 26))
        self.step_height = 0.12


def graft_moves():
    return [Ironhand(), Wardweave(), Stormstride()]
