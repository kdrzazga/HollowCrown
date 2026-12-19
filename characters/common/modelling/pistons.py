import numpy as np
from mathutils import Matrix, Vector


class Piston:
    def __init__(self, skeleton, label, upper, lower, start, finish):
        self.upper, self.lower = upper, lower
        self.start, self.finish = np.asarray(start, float), np.asarray(finish, float)
        self.axis = (self.finish - self.start) / np.linalg.norm(self.finish - self.start)
        self.cylinder, self.rod = f"piston.{label}.cylinder", f"piston.{label}.rod"
        skeleton.add_bone(self.cylinder, self.start, self.start + self.axis * 0.08, upper)
        skeleton.add_bone(self.rod, self.finish, self.finish - self.axis * 0.08, lower)

    def build(self, builder, bore, cylinder_length, rod_length, casing, polished):
        reference = (0.3, 1, 0.1)
        shell = [self.start - self.axis * 0.012, self.start + self.axis * 0.010, self.start + self.axis * cylinder_length]
        builder.add_tube(f"{self.cylinder}.Tube", shell, [bore * 0.80, bore, bore], casing, [self.cylinder], 16, rows=8, reference=reference)
        collar = self.start + self.axis * cylinder_length
        builder.add_tube(f"{self.cylinder}.Collar", [collar - self.axis * 0.016, collar + self.axis * 0.004], [bore * 1.22] * 2, casing, [self.cylinder], 16, rows=4, reference=reference)
        builder.add_tube(f"{self.rod}.Rod", [self.finish, self.finish - self.axis * rod_length], [bore * 0.52] * 2, polished, [self.rod], 12, rows=4, reference=reference)
        for name, place, bone in ((self.cylinder, self.start, self.cylinder), (self.rod, self.finish, self.rod)):
            hinge = np.cross(self.axis, reference)
            hinge /= np.linalg.norm(hinge)
            builder.add_tube(f"{name}.Pin", [place - hinge * bore * 1.35, place + hinge * bore * 1.35], [bore * 0.85] * 2, polished, [bone], 12, rows=4, reference=tuple(self.axis))

    def aim(self, pose):
        first = pose.delta[self.upper] @ Vector(self.start)
        last = pose.delta[self.lower] @ Vector(self.finish)
        wanted = (last - first).normalized()
        for bone, carrier, place, origin in ((self.cylinder, self.upper, first, self.start), (self.rod, self.lower, last, self.finish)):
            carried = pose.delta[carrier].to_quaternion()
            turn = (carried @ Vector(self.axis)).rotation_difference(wanted) @ carried
            pose.fixed[bone] = Matrix.Translation(place) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-Vector(origin))

    def apply(self, motion, poses):
        for pose in poses:
            self.aim(pose)
            pose.solve()
