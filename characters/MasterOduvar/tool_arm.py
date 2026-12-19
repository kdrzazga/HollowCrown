import numpy as np

from common.modelling.graftplay import ToolHead
from common.modelling.pistons import Piston


def unit(vector):
    return np.asarray(vector, float) / np.linalg.norm(vector)


class ToolArm:
    def __init__(self, builder, skeleton, shoulder_shift, lens_hinge):
        self.builder = builder
        self.m = builder.materials
        shift = np.array([shoulder_shift, 0, 0])
        self.shoulder = np.array([0.19, 0.010, 1.485]) + shift
        self.elbow = np.array([0.272, 0.022, 1.215]) + shift
        self.wrist = np.array([0.335, -0.030, 0.965]) + shift
        self.down = unit(self.elbow - self.shoulder)
        self.along = unit(self.wrist - self.elbow)
        self.outward = unit(np.array([1.0, 0, 0]) - self.along * self.along[0])
        self.front = np.cross(self.outward, self.along)
        self.front *= 1 if self.front[1] < 0 else -1
        self.hinge = unit([1.0, -0.12, 0.27])
        self.base = self.wrist + self.along * 0.034
        self.spokes = [self.spoke(turn) for turn in (0.35, 0.35 + 2 * np.pi / 3, 0.35 + 4 * np.pi / 3)]
        jaws = [(self.base + spoke * 0.026, self.opening_axis(spoke)) for spoke in self.spokes]
        self.saw_centre = self.base + self.outward * 0.064 + self.along * 0.034
        self.needle_root = self.base + self.front * 0.050
        self.head = ToolHead(skeleton, jaws, (self.saw_centre, self.outward), (self.needle_root, self.along), lens_hinge)
        self.piston = Piston(skeleton, "graft", "upper_arm.L", "forearm.L", self.shoulder + self.down * 0.168 + np.array([0.018, 0.068, 0]), self.elbow + self.along * 0.070 + np.array([0.006, 0.066, 0]))
        self.followers = [self.piston, self.head]

    def spoke(self, turn):
        return self.outward * np.cos(turn) + self.front * np.sin(turn)

    def opening_axis(self, spoke):
        axis = np.cross(self.along, spoke)
        return axis if np.cross(axis, self.along) @ spoke > 0 else -axis

    def at(self, distance):
        return self.elbow + self.along * distance

    def build(self):
        self.build_stump()
        self.build_elbow()
        self.build_forearm()
        self.build_wrist()
        self.build_jaws()
        self.build_saw()
        self.build_needle()
        self.piston.build(self.builder, 0.0115, 0.078, 0.086, self.m["brass_dark"], self.m["steel"])

    def build_stump(self):
        bones = ["upper_arm.L"]
        start, finish = self.shoulder + self.down * 0.080, self.shoulder + self.down * 0.262

        def flesh(t, angle):
            swollen = 0.0040 * np.exp(-0.5 * ((t - 0.80) / 0.07) ** 2)
            return swollen + 0.0014 * np.sin(angle * 5 + t * 12) * t - 0.0030 * np.exp(-0.5 * ((t - 0.66) / 0.012) ** 2)

        self.builder.add_tube("GraftStump", [start, start * 0.5 + finish * 0.5, finish], [(0.0545, 0.0590), (0.0510, 0.0555), (0.0470, 0.0500)], self.m["scarred_skin"], bones, 40, flesh, rows=60)
        seam = start + (finish - start) * 0.66
        for index, turn in enumerate(np.linspace(0, 2 * np.pi, 15, endpoint=False)):
            away = self.spoke(turn)
            lean = 0.0035 * np.sin(index * 2.3)
            reach = 0.0515 + 0.004 * abs(away @ self.front)
            side = np.cross(away, self.down) * lean
            stitch = [seam + away * (reach - 0.004) - self.down * 0.0105 - side, seam + away * (reach + 0.0022) - self.down * 0.006 - side, seam + away * (reach + 0.0022) + self.down * 0.006 + side, seam + away * (reach - 0.004) + self.down * 0.0105 + side]
            self.builder.add_tube(f"GraftStitch.{index}", stitch, [0.0013] * 4, self.m["strap"], bones, 8, rows=12, reference=tuple(np.cross(away, self.down)))
        for index, (reach, size) in enumerate(((0.214, 0.0555), (0.246, 0.0570))):
            centre = self.shoulder + self.down * reach
            self.builder.add_tube(f"GraftCollar.{index}", [centre - self.down * 0.010, centre - self.down * 0.007, centre + self.down * 0.007, centre + self.down * 0.010], [size - 0.003, size, size, size - 0.003], self.m["iron" if index else "brass_dark"], bones, 32, rows=8)
        for index, turn in enumerate((0.4, 1.5, 2.5, 3.7, 4.6, 5.6)):
            away = self.spoke(turn)
            place = self.shoulder + self.down * (0.246 + 0.002 * (index % 3)) + away * 0.0570
            self.builder.add_stud(f"GraftCollarBolt.{index}", place, away, 0.0058, self.m["steel"], bones)
        for index, turn in enumerate((0.9, 2.1)):
            away = self.spoke(turn)
            strut = [self.shoulder + self.down * 0.110 + away * 0.0610, self.shoulder + self.down * 0.180 + away * 0.0630, self.shoulder + self.down * 0.240 + away * 0.0610]
            self.builder.add_tube(f"GraftStrut.{index}", strut, [(0.0085, 0.0035)] * 3, self.m["iron"], bones, 10, rows=14, reference=tuple(away))
            for end in (strut[0], strut[1]):
                self.builder.add_stud(f"GraftStrutScrew.{index}.{end[2]:.3f}", end + away * 0.0030, away, 0.0044, self.m["steel"], bones)

    def build_elbow(self):
        bones = ["forearm.L"]
        for name, reach, size, material in (("GraftElbowDrum", 0.046, 0.040, "iron"), ("GraftElbowCap", 0.053, 0.029, "brass")):
            ends = [self.elbow - self.hinge * reach, self.elbow - self.hinge * (reach - 0.006), self.elbow + self.hinge * (reach - 0.006), self.elbow + self.hinge * reach]
            self.builder.add_tube(name, ends, [size - 0.004, size, size, size - 0.004], self.m[material], bones, 28, rows=10, reference=(0, 1, 0))
        face = self.elbow + self.hinge * 0.0530
        self.builder.add_stud("GraftElbowCore", face, self.hinge, 0.0130, self.m["leyiron"], bones)
        first = unit(np.cross(self.hinge, (0, 0, 1)))
        second = np.cross(self.hinge, first)
        for index, turn in enumerate(np.linspace(0, 2 * np.pi, 5, endpoint=False)):
            self.builder.add_stud(f"GraftElbowBolt.{index}", self.elbow + self.hinge * 0.0465 + (first * np.cos(turn) + second * np.sin(turn)) * 0.0345, self.hinge, 0.0046, self.m["steel"], bones)

    def build_forearm(self):
        bones, reference = ["forearm.L"], tuple(self.outward)
        rods = ((self.front * 0.027 + self.outward * 0.012, 0.0095, "iron"), (-self.front * 0.026 + self.outward * 0.010, 0.0075, "steel"), (-self.outward * 0.026, 0.0065, "steel"))
        for index, (aside, size, material) in enumerate(rods):
            self.builder.add_tube(f"GraftRod.{index}", [self.at(0.020) + aside * 0.9, self.at(0.120) + aside * 1.06, self.at(0.262) + aside * 0.92], [size] * 3, self.m[material], bones, 14, rows=16, reference=(0.3, 1, 0.1))
        self.builder.add_tube("GraftCylinder", [self.at(0.046), self.at(0.052), self.at(0.150), self.at(0.158), self.at(0.172)], [0.0150, 0.0205, 0.0205, 0.0150, 0.0100], self.m["brass"], bones, 24, rows=20, reference=reference)
        self.builder.add_tube("GraftRam", [self.at(0.165), self.at(0.255)], [0.0085, 0.0085], self.m["steel"], bones, 14, rows=4, reference=reference)
        for index, (distance, size, material) in enumerate(((0.050, 0.0440, "iron"), (0.146, 0.0425, "brass_dark"), (0.226, 0.0390, "iron"))):
            self.builder.add_tube(f"GraftHoop.{index}", [self.at(distance - 0.008), self.at(distance - 0.005), self.at(distance + 0.005), self.at(distance + 0.008)], [size - 0.003, size, size, size - 0.003], self.m[material], bones, 30, rows=8, reference=reference)
            for number, turn in enumerate(np.linspace(0.3, 2 * np.pi + 0.3, 6, endpoint=False)):
                self.builder.add_stud(f"GraftHoopRivet.{index}.{number}", self.at(distance) + self.spoke(turn) * (size - 0.0005), self.spoke(turn), 0.0042, self.m["steel"], bones)
        turns = np.linspace(0, 1, 60)
        spin = turns * 2 * np.pi * 5.2
        hose = np.array([self.at(0.060 + 0.160 * t) + self.spoke(s) * 0.0315 for t, s in zip(turns, spin)])
        self.builder.add_tube("GraftCopperCoil", hose, [0.0036] * 60, self.m["copper"], bones, 10, rows=260, reference=tuple(self.along))
        patch = [(-0.020, -0.040), (0.014, -0.043), (0.021, -0.020), (0.018, 0.036), (-0.016, 0.041), (-0.022, 0.010)]
        away = unit(self.outward * 0.85 + self.front * 0.52)
        self.builder.add_plate("GraftPatch", patch, 0.0045, self.at(0.098) + away * 0.0455, away, tuple(-self.along), self.m["rust"], bones)
        right = np.cross(-self.along, away)
        for index, (aside, rise) in enumerate(((-0.014, -0.034), (0.012, -0.035), (0.013, 0.029), (-0.011, 0.034))):
            self.builder.add_stud(f"GraftPatchRivet.{index}", self.at(0.098) + away * 0.0480 + right * aside - self.along * rise, away, 0.0040, self.m["steel"], bones)
        self.builder.add_tube("GraftWrap", [self.at(0.182), self.at(0.186), self.at(0.210), self.at(0.214)], [0.0370, 0.0400, 0.0400, 0.0370], self.m["strap"], bones, 30, lambda t, a: 0.0012 * np.sin(t * 2 * np.pi * 4 + a), rows=26, reference=reference)

    def build_wrist(self):
        reference = tuple(self.outward)
        self.builder.add_tube("GraftWristBall", [self.wrist - self.along * 0.020, self.wrist - self.along * 0.012, self.wrist, self.wrist + self.along * 0.010], [0.0180, 0.0260, 0.0280, 0.0240], self.m["steel"], ["hand.L"], 24, rows=14, reference=reference)
        drum = [self.base - self.along * 0.028, self.base - self.along * 0.024, self.base - self.along * 0.002, self.base + self.along * 0.002]
        self.builder.add_tube("GraftToolDrum", drum, [0.0360, 0.0400, 0.0400, 0.0360], self.m["brass_dark"], ["hand.L"], 32, lambda t, a: 0.0012 * np.sin(a * 24), rows=14, reference=reference)
        for index, turn in enumerate(np.linspace(0.8, 2 * np.pi + 0.8, 5, endpoint=False)):
            self.builder.add_stud(f"GraftDrumBolt.{index}", self.base - self.along * 0.013 + self.spoke(turn) * 0.0400, self.spoke(turn), 0.0052, self.m["steel"], ["hand.L"])

    def build_jaws(self):
        for index, spoke in enumerate(self.spokes):
            bone, side = [f"tool.jaw.{index}"], np.cross(self.along, spoke)
            root = self.base + spoke * 0.026
            length = (1.0, 1.0, 0.86)[index]

            def place(out, ahead):
                return self.base + spoke * out + self.along * ahead * length

            claw = [place(0.026, -0.002), place(0.037, 0.018), place(0.041, 0.044), place(0.031, 0.072), place(0.014, 0.096), place(0.0045, 0.104)]
            self.builder.add_tube(f"GraftClaw.{index}", claw, [(0.0080, 0.0062), (0.0088, 0.0064), (0.0084, 0.0058), (0.0072, 0.0050), (0.0050, 0.0036), (0.0022, 0.0020)], self.m["steel"], bone, 12, rows=30, reference=tuple(side))
            self.builder.add_tube(f"GraftClawPin.{index}", [root - side * 0.0125, root + side * 0.0125], [0.0062] * 2, self.m["brass"], bone, 12, rows=4, reference=tuple(self.along))

    def build_saw(self):
        bracket = [self.base - self.along * 0.014 + self.outward * 0.034, self.base - self.along * 0.010 + self.outward * 0.052, self.saw_centre - self.outward * 0.005]
        self.builder.add_tube("GraftSawBracket", bracket, [(0.0100, 0.0060)] * 3, self.m["iron"], ["hand.L"], 12, rows=16, reference=tuple(self.front))
        self.builder.add_tube("GraftSawMotor", [self.saw_centre - self.outward * 0.012, self.saw_centre - self.outward * 0.003], [0.0150, 0.0165], self.m["brass"], ["hand.L"], 18, rows=4, reference=tuple(self.along))
        teeth = 26
        turn = np.linspace(0, 2 * np.pi, teeth * 2, endpoint=False)
        turn[1::2] += 2 * np.pi / teeth * 0.28
        reach = np.where(np.arange(teeth * 2) % 2, 0.0445, 0.0385)
        self.builder.add_plate("GraftSawBlade", np.stack([np.cos(turn), np.sin(turn)], 1) * reach[:, None], 0.0020, self.saw_centre + self.outward * 0.001, self.outward, tuple(self.along), self.m["steel"], ["tool.saw"], bevel=0.0006)
        self.builder.add_stud("GraftSawHub", self.saw_centre + self.outward * 0.002, self.outward, 0.0090, self.m["brass_dark"], ["tool.saw"])
        for index, angle in enumerate(np.linspace(0, 2 * np.pi, 3, endpoint=False)):
            spot = self.saw_centre + self.outward * 0.002 + (self.along * np.cos(angle) + self.front * np.sin(angle)) * 0.0230
            self.builder.add_stud(f"GraftSawRivet.{index}", spot, self.outward, 0.0036, self.m["strap"], ["tool.saw"])

    def build_needle(self):
        reference = tuple(self.outward)

        def place(ahead):
            return self.needle_root + self.along * ahead

        self.builder.add_tube("GraftNeedleBarrel", [place(-0.046), place(-0.042), place(0.020), place(0.026), place(0.032)], [0.0080, 0.0110, 0.0110, 0.0080, 0.0050], self.m["brass"], ["hand.L"], 18, rows=18, reference=reference)
        self.builder.add_tube("GraftNeedleClamp", [self.base + self.front * 0.034 - self.along * 0.016, self.base + self.front * 0.048 - self.along * 0.016], [0.0090, 0.0090], self.m["iron"], ["hand.L"], 12, rows=4, reference=reference)
        self.builder.add_tube("GraftNeedle", [place(-0.030), place(0.036), place(0.056), place(0.078)], [0.0030, 0.0030, 0.0020, 0.0004], self.m["steel"], ["tool.needle"], 10, rows=12, reference=reference)
        self.builder.add_tube("GraftNeedlePlunger", [place(-0.064), place(-0.060), place(-0.059), place(-0.044)], [0.0085, 0.0085, 0.0034, 0.0034], self.m["steel"], ["tool.needle"], 12, rows=10, reference=reference)
