from common.modelling.wardenplay import WardenMove


class Salute(WardenMove):
    def __init__(self):
        guard = self.create_guard()
        present = guard.vary(
            sword=(-0.097, -0.269, 1.365), blade=(0.017, -0.279, 0.960), edge=(0.649, -0.727, -0.223), elbow=(-0.367, 0.326, -0.871), slant=15,
            torso=(0, 0, 0), hips=(0, 0.010, -0.030), gaze=(-3, 0), support=0, left_arm=(22, 14, 40),
        )
        bow = present.vary(torso=(13, 0, 4), hips=(0, 0.045, -0.060), gaze=(10, 0))
        sweep = guard.vary(
            sword=(-0.318, -0.332, 0.955), blade=(-0.328, -0.878, -0.348), edge=(0.815, -0.077, -0.575), elbow=(-0.246, 0.353, -0.903), slant=46,
            torso=(3, 0, 10), hips=(0, 0.010, -0.045), support=0, left_arm=(30, 26, 30),
        )
        super().__init__("salute", [(10, present), (18, present), (27, bow), (34, present), (44, sweep), (50, sweep), (62, guard)], {"salute": [10, 50]})
