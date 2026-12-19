import bpy
import numpy as np
from mathutils import Matrix, Vector

from common.modelling.ground import BodyShape


class Limb:
    def __init__(self, upper, lower, end, rest_pole, planted):
        self.upper, self.lower, self.end = upper, lower, end
        self.bones = (upper, lower, end)
        self.rest_pole = rest_pole
        self.planted = planted


class Skeleton:
    def __init__(self, name):
        self.name = name
        self.root = "hips"
        self.weapon_hand, self.weapon_grip = None, None
        self.loose_parts = ("neck",)
        self.measured_shape = None
        self.bones = {}
        self.armature = None

    def add_bone(self, name, head, tail, parent=None, roll_axis=None):
        self.bones[name] = (tuple(map(float, head)), tuple(map(float, tail)), parent, roll_axis)

    def create(self):
        data = bpy.data.armatures.new(f"{self.name}Rig")
        self.armature = bpy.data.objects.new(self.name, data)
        bpy.context.collection.objects.link(self.armature)
        bpy.context.view_layer.objects.active = self.armature
        bpy.ops.object.mode_set(mode="EDIT")
        for name, (head, tail, parent, roll_axis) in self.bones.items():
            bone = data.edit_bones.new(name)
            bone.head, bone.tail = head, tail
            if parent:
                bone.parent = data.edit_bones[parent]
            if roll_axis is not None:
                bone.align_roll(Vector(roll_axis))
        bpy.ops.object.mode_set(mode="OBJECT")
        for bone in self.armature.pose.bones:
            bone.rotation_mode = "QUATERNION"

    def limbs(self):
        raise NotImplementedError

    def skull(self):
        raise NotImplementedError

    def ellipsoid(self, centre, radii):
        turn, rise = np.meshgrid(np.linspace(0, 2 * np.pi, 16, endpoint=False), np.linspace(-np.pi / 2, np.pi / 2, 9))
        directions = np.stack([np.cos(rise) * np.cos(turn), np.cos(rise) * np.sin(turn), np.sin(rise)], -1).reshape(-1, 3)
        return np.array(centre) + directions * np.array(radii)

    def body_shape(self):
        if self.measured_shape is None:
            self.measured_shape = BodyShape(self)
        return self.measured_shape

    def rest_matrices(self):
        return {name: self.armature.data.bones[name].matrix_local.copy() for name in self.bones}

    def segment_distance(self, points, name):
        head, tail = (np.array(p, float) for p in self.bones[name][:2])
        axis = tail - head
        t = np.clip((points - head) @ axis / (axis @ axis), 0, 1)
        return np.linalg.norm(points - head - t[:, None] * axis, axis=1)

    def proximity_weights(self, points, names):
        influence = np.stack([1 / (self.segment_distance(points, n) + 0.004) ** 5 for n in names])
        return dict(zip(names, influence / influence.sum(0)))

    def strongest_four(self, weights):
        names = list(weights)
        table = np.stack([np.broadcast_to(weights[n], np.shape(weights[names[0]])) for n in names])
        if len(names) > 4:
            threshold = np.sort(table, axis=0)[-4]
            table = np.where(table < threshold, 0, table)
        table = np.where(table < 0.01, 0, table)
        return names, table / table.sum(0)

    def bind(self, obj, bones):
        points = np.array([v.co for v in obj.data.vertices])
        weights = bones(points) if callable(bones) else self.proximity_weights(points, bones)
        names, table = self.strongest_four(weights)
        for name, values in zip(names, table):
            if not values.any():
                continue
            group = obj.vertex_groups.new(name=name)
            for index in np.nonzero(values)[0]:
                group.add([int(index)], float(values[index]), "REPLACE")
        obj.parent = self.armature
        obj.modifiers.new("Rig", "ARMATURE").object = self.armature


class HumanoidSkeleton(Skeleton):
    def __init__(self, name, shoulder_shift=0.0):
        super().__init__(name)
        self.shoulder_shift = shoulder_shift
        self.forearm_twist = 0.0
        self.weapon_hand, self.weapon_grip = "hand.R", "grip.R"
        self.loose_parts = ("neck", "sheath")
        self.add_bone("hips", (0, 0, 0.98), (0, 0, 1.10))
        self.add_bone("spine", (0, 0, 1.10), (0, 0, 1.28), "hips")
        self.add_bone("chest", (0, 0, 1.28), (0, 0.01, 1.52), "spine")
        self.add_bone("neck", (0, 0.01, 1.52), (0, 0, 1.64), "chest")
        self.add_bone("head", (0, 0, 1.64), (0, 0, 1.86), "neck")
        for side, sign in (("L", 1), ("R", -1)):
            self.add_arm(side, sign)
            self.add_leg(side, sign)

    def limbs(self):
        legs = [Limb(f"thigh.{side}", f"shin.{side}", f"foot.{side}", (0, -1, 0), True) for side in "LR"]
        return [*legs, *(Limb(f"upper_arm.{side}", f"forearm.{side}", f"hand.{side}", (0, 1, 0), False) for side in "LR")]

    def skull(self):
        return self.ellipsoid((0, -0.008, 1.758), (0.078, 0.100, 0.118))

    def add_arm(self, side, sign):
        self.add_arm_bone(sign, f"clavicle.{side}", (sign * 0.03, 0.01, 1.50), (sign * 0.19, 0.01, 1.485), "chest")
        self.add_arm_bone(sign, f"upper_arm.{side}", (sign * 0.19, 0.01, 1.485), (sign * 0.272, 0.022, 1.215), f"clavicle.{side}")
        self.add_arm_bone(sign, f"forearm.{side}", (sign * 0.272, 0.022, 1.215), (sign * 0.335, -0.030, 0.965), f"upper_arm.{side}")
        self.add_arm_bone(sign, f"hand.{side}", (sign * 0.335, -0.030, 0.965), (sign * 0.345, -0.045, 0.872), f"forearm.{side}")
        self.add_arm_bone(sign, f"fingers.{side}", (sign * 0.345, -0.045, 0.872), (sign * 0.342, -0.050, 0.828), f"hand.{side}")
        self.add_arm_bone(sign, f"fingertips.{side}", (sign * 0.342, -0.050, 0.828), (sign * 0.326, -0.052, 0.788), f"fingers.{side}")
        self.add_arm_bone(sign, f"thumb.{side}", (sign * 0.334, -0.062, 0.925), (sign * 0.319, -0.101, 0.855), f"hand.{side}")
        self.add_arm_bone(sign, f"grip.{side}", (sign * 0.312, -0.115, 0.868), (sign * 0.312, -0.215, 0.868), f"hand.{side}", (0, 0, -1))

    def add_arm_bone(self, sign, name, head, tail, parent, roll_axis=None):
        shift = np.array([sign * self.shoulder_shift, 0, 0])
        start = np.array(head) if parent == "chest" else np.array(head) + shift
        self.add_bone(name, start, np.array(tail) + shift, parent, roll_axis)

    def add_leg(self, side, sign):
        self.add_bone(f"thigh.{side}", (sign * 0.095, 0, 0.94), (sign * 0.115, -0.005, 0.52), "hips")
        self.add_bone(f"shin.{side}", (sign * 0.115, -0.005, 0.52), (sign * 0.130, 0.025, 0.09), f"thigh.{side}")
        self.add_bone(f"foot.{side}", (sign * 0.130, 0.025, 0.09), (sign * 0.145, -0.15, 0.03), f"shin.{side}")


class Pose:
    def __init__(self, skeleton):
        self.skeleton = skeleton
        self.rest = skeleton.rest_matrices()
        self.parents = {name: bone[2] for name, bone in skeleton.bones.items()}
        self.heads = {name: Vector(bone[0]) for name, bone in skeleton.bones.items()}
        self.local = {}
        self.fixed = {}
        self.delta = {}
        self.openings = {}
        self.reach_error = 0.0

    def rotate(self, name, pitch=0.0, roll=0.0, yaw=0.0, shift=(0, 0, 0)):
        turn = Matrix.Rotation(np.radians(yaw), 4, "Z") @ Matrix.Rotation(np.radians(roll), 4, "Y") @ Matrix.Rotation(np.radians(pitch), 4, "X")
        self.set_local(name, turn, shift)

    def rotate_about(self, name, axis, angle):
        self.set_local(name, Matrix.Rotation(np.radians(angle), 4, Vector(axis)))

    def set_local(self, name, turn, shift=(0, 0, 0)):
        head = self.heads[name]
        self.local[name] = Matrix.Translation(head + Vector(shift)) @ turn @ Matrix.Translation(-head)

    def solve(self):
        for name, parent in self.parents.items():
            if name in self.fixed:
                self.delta[name] = self.fixed[name]
                continue
            base = self.delta[parent] if parent else Matrix.Identity(4)
            self.delta[name] = base @ self.local[name] if name in self.local else base.copy()

    def matrix(self, name):
        return self.delta[name] @ self.rest[name]

    def point(self, name, rest_point=None):
        return self.delta[name] @ (self.heads[name] if rest_point is None else Vector(rest_point))

    def basis(self, name):
        parent = self.parents[name]
        base = self.delta[parent] if parent else Matrix.Identity(4)
        rest = self.rest[name]
        return rest.inverted() @ base.inverted() @ self.delta[name] @ rest

    def limb_frame(self, along, normal):
        along = along.normalized()
        normal = (normal - along * normal.dot(along)).normalized()
        return Matrix((along, normal.cross(along), normal)).transposed()

    def reach(self, upper, lower, end, target, pole, rest_pole):
        root, joint, tip = self.heads[upper], self.heads[lower], self.heads[end]
        origin = self.delta[self.parents[upper]] @ root
        first, second = (joint - root).length, (tip - joint).length
        gap = target - origin
        distance = min(max(gap.length, abs(first - second) + 0.001), (first + second) * 0.9995)
        self.reach_error = max(self.reach_error, abs(gap.length - distance))
        direction = gap.normalized()
        pole = Vector(pole)
        side = (pole - direction * pole.dot(direction)).normalized()
        cosine = (first**2 + distance**2 - second**2) / (2 * first * distance)
        bend = origin + direction * first * cosine + side * first * max(0.0, 1 - cosine**2) ** 0.5
        end_point = origin + direction * distance
        normal = direction.cross(side)
        rest_normal = (tip - root).cross(Vector(rest_pole))
        for name, start, finish, rest_start, rest_finish in ((upper, origin, bend, root, joint), (lower, bend, end_point, joint, tip)):
            turn = self.limb_frame(finish - start, normal) @ self.limb_frame(rest_finish - rest_start, rest_normal).transposed()
            self.fixed[name] = Matrix.Translation(start) @ turn.to_4x4() @ Matrix.Translation(-rest_start)
        return end_point

    def place_foot(self, side, ankle, pitch, pole, yaw=0.0):
        end = self.reach(f"thigh.{side}", f"shin.{side}", f"foot.{side}", ankle, pole, (0, -1, 0))
        turn = Matrix.Rotation(np.radians(yaw), 4, "Z") @ Matrix.Rotation(np.radians(pitch), 4, "X")
        self.fixed[f"foot.{side}"] = Matrix.Translation(end) @ turn @ Matrix.Translation(-self.heads[f"foot.{side}"])

    def place_grip(self, side, grip, pole, slant=0.0, shares_twist=True):
        axes = grip.to_3x3()
        centre = grip.translation - axes.col[1] * 0.07
        turn = Matrix.Translation(centre) @ Matrix.Rotation(np.radians(-slant), 4, axes.col[0]) @ Matrix.Translation(-centre)
        rest = self.rest[f"grip.{side}"].inverted()
        hand = turn @ grip @ rest
        wrist = hand @ self.heads[f"hand.{side}"]
        end = self.reach(f"upper_arm.{side}", f"forearm.{side}", f"hand.{side}", wrist, pole, (0, 1, 0))
        self.fixed[f"hand.{side}"] = Matrix.Translation(end - wrist) @ hand
        self.fixed[f"grip.{side}"] = Matrix.Translation(end - wrist) @ grip @ rest
        if self.skeleton.forearm_twist and shares_twist:
            self.share_twist(side)

    def natural_grip(self, side, grip, pole):
        axes = grip.to_3x3()
        bar, along = axes.col[1].normalized(), axes.col[2].normalized()
        earlier_error = self.reach_error
        for _ in range(6):
            across = (along - bar * along.dot(bar)).normalized()
            slant = float(np.clip(np.degrees(np.arcsin(np.clip(along.dot(bar), -1, 1))), -20, 46))
            frame = Matrix((bar.cross(across), bar, across)).transposed().to_4x4()
            frame.translation = grip.translation
            self.place_grip(side, frame, pole, slant, shares_twist=False)
            forearm = self.fixed[f"forearm.{side}"]
            along = (forearm @ self.heads[f"hand.{side}"] - forearm @ self.heads[f"forearm.{side}"]).normalized()
        self.reach_error = earlier_error
        return frame, slant

    def wrap_grip(self, side, grip, pole):
        frame, slant = self.natural_grip(side, grip, pole)
        self.place_grip(side, frame, pole, slant)
        held = grip.copy()
        held.translation = (self.fixed[f"grip.{side}"] @ self.rest[f"grip.{side}"]).translation
        self.fixed[f"grip.{side}"] = held @ self.rest[f"grip.{side}"].inverted()

    def approach_grip(self, side, grip, pole, slant, amount, detour=(0, 0, 0)):
        upper, lower, hand, held = (f"{bone}.{side}" for bone in ("upper_arm", "forearm", "hand", "grip"))
        shoulder, elbow, start = (self.point(bone) for bone in (upper, lower, hand))
        along = (start - shoulder).normalized()
        outward = (elbow - shoulder) - along * (elbow - shoulder).dot(along)
        resting = self.delta[lower].to_quaternion().inverted() @ self.delta[hand].to_quaternion()
        earlier_error = self.reach_error
        self.place_grip(side, grip, pole, slant, shares_twist=False)
        self.reach_error = earlier_error
        holding = self.fixed[lower].to_quaternion().inverted() @ self.fixed[hand].to_quaternion()
        in_hand = self.fixed[hand].inverted() @ self.fixed[held]
        finish = self.fixed[hand] @ self.heads[hand]
        for bend in (resting, holding):
            if bend.w < 0:
                bend.negate()
        target = start.lerp(finish, amount) + Vector(detour) * np.sin(np.pi * amount)
        wrist = self.reach(upper, lower, hand, target, outward.normalized().lerp(Vector(pole).normalized(), amount), (0, 1, 0))
        turn = self.fixed[lower].to_quaternion() @ resting.slerp(holding, amount)
        self.fixed[hand] = Matrix.Translation(wrist) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-self.heads[hand])
        self.share_twist(side)
        self.fixed[held] = self.fixed[hand] @ in_hand

    def place_wrist(self, side, target, pole, turn=0.0, flex=0.0, tilt=0.0):
        self.reach(f"upper_arm.{side}", f"forearm.{side}", f"hand.{side}", Vector(target), pole, (0, 1, 0))
        sign = 1 if side == "L" else -1
        elbow, wrist = self.heads[f"forearm.{side}"], self.heads[f"hand.{side}"]
        half_turn = Matrix.Rotation(np.radians(-sign * turn / 2), 4, (wrist - elbow).normalized())
        self.fixed[f"forearm.{side}"] = self.fixed[f"forearm.{side}"] @ Matrix.Translation(elbow) @ half_turn @ Matrix.Translation(-elbow)
        self.set_local(f"hand.{side}", half_turn @ Matrix.Rotation(np.radians(sign * flex), 4, "Y") @ Matrix.Rotation(np.radians(tilt), 4, "X"))

    def add_bend(self, name, pitch=0.0, roll=0.0, yaw=0.0):
        earlier = self.local.get(name, Matrix.Identity(4))
        self.rotate(name, pitch, roll, yaw)
        self.local[name] = earlier @ self.local[name]

    def share_twist(self, side):
        forearm, hand = self.fixed[f"forearm.{side}"], self.fixed[f"hand.{side}"]
        elbow, wrist = self.heads[f"forearm.{side}"], self.heads[f"hand.{side}"]
        axis = (wrist - elbow).normalized()
        bend = forearm.to_quaternion().inverted() @ hand.to_quaternion()
        if bend.w < 0:
            bend.negate()
        angle = 2 * np.arctan2(Vector((bend.x, bend.y, bend.z)).dot(axis), bend.w)
        turn = Matrix.Rotation(angle * self.skeleton.forearm_twist, 4, axis)
        self.fixed[f"forearm.{side}"] = forearm @ Matrix.Translation(elbow) @ turn @ Matrix.Translation(-elbow)

    def curl(self, side, fingers, tips, thumb):
        sign = 1 if side == "L" else -1
        self.rotate(f"fingers.{side}", roll=sign * fingers)
        self.rotate(f"fingertips.{side}", roll=sign * tips)
        self.rotate(f"thumb.{side}", roll=sign * thumb, yaw=-sign * thumb * 0.6)
