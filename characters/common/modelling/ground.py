import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector


class BodyState:
    def __init__(self, skeleton, values):
        self.skeleton = skeleton
        self.values = values

    @classmethod
    def read(cls, skeleton, pose):
        limbs = skeleton.limbs()
        jointed = {bone for limb in limbs for bone in limb.bones}
        values = {}
        for name, parent in pose.parents.items():
            if name in jointed or name.startswith("cape."):
                continue
            base = pose.delta[parent] if parent else Matrix.Identity(4)
            local = base.inverted() @ pose.delta[name]
            values[name] = np.array([*local.to_quaternion(), *(local @ pose.heads[name] - pose.heads[name])])
        for limb in limbs:
            values |= cls.read_limb(pose, limb)
        return cls(skeleton, values)

    @staticmethod
    def read_limb(pose, limb):
        root, joint, tip = (pose.point(bone) for bone in limb.bones)
        turns = [pose.delta[bone].to_quaternion() for bone in limb.bones]
        along = (tip - root).normalized()
        aside = (joint - root) - along * (joint - root).dot(along)
        pole = aside.normalized() if aside.length > 1e-4 else turns[0] @ Vector(limb.rest_pole)
        kept = dict(pose.fixed), pose.reach_error
        pose.reach(*limb.bones, tip, pole, limb.rest_pole)
        bare = [pose.fixed[bone].to_quaternion() for bone in limb.bones[:2]]
        pose.fixed, pose.reach_error = kept
        end_turn = turns[2] if limb.planted else turns[1].inverted() @ turns[2]
        return {
            f"{limb.end}:place": np.array(tip), f"{limb.end}:pole": np.array(pole),
            f"{limb.end}:upper": np.array([*(bare[0].inverted() @ turns[0])]), f"{limb.end}:lower": np.array([*(bare[1].inverted() @ turns[1])]),
            f"{limb.end}:turn": np.array([*end_turn]),
        }

    def copy(self):
        return BodyState(self.skeleton, {name: value.copy() for name, value in self.values.items()})

    def is_turn(self, name):
        return not name.endswith((":place", ":pole"))

    def aligned_to(self, earlier):
        result = self.copy()
        for name, value in result.values.items():
            if self.is_turn(name) and value[:4] @ earlier.values[name][:4] < 0:
                value[:4] *= -1
        return result

    def move(self, offset):
        self.values[self.skeleton.root][4:6] += offset
        for limb in self.skeleton.limbs():
            self.values[f"{limb.end}:place"][:2] += offset

    def apply(self, pose):
        pose.local, pose.fixed, pose.reach_error = {}, {}, 0.0
        for name, value in self.values.items():
            if ":" not in name:
                pose.set_local(name, Quaternion(value[:4]).normalized().to_matrix().to_4x4(), value[4:])
        pose.solve()
        for limb in self.skeleton.limbs():
            self.apply_limb(pose, limb)
        pose.solve()

    def apply_limb(self, pose, limb):
        place, pole, *turns = (self.values[f"{limb.end}:{part}"] for part in ("place", "pole", "upper", "lower", "turn"))
        upper_turn, lower_turn, end_turn = (Quaternion(turn).normalized() for turn in turns)
        tip = pose.reach(*limb.bones, Vector(place), pole, limb.rest_pole)
        for bone, turn in zip(limb.bones, (upper_turn, lower_turn)):
            head = pose.heads[bone]
            pose.fixed[bone] = pose.fixed[bone] @ Matrix.Translation(head) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-head)
        turn = end_turn if limb.planted else pose.fixed[limb.lower].to_quaternion() @ end_turn
        pose.fixed[limb.end] = Matrix.Translation(tip) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-pose.heads[limb.end])


class BodyShape:
    def __init__(self, skeleton):
        self.skeleton = skeleton
        self.most_points = 700
        self.firmness = 0.55
        self.points = self.measure()
        self.limb_groups = {limb.end: ([limb.upper, limb.lower], self.family(limb.end)) for limb in skeleton.limbs()}
        in_limbs = {bone for limb in skeleton.limbs() for bone in self.family(limb.upper)}
        apart = in_limbs.union(*(self.family(part) for part in skeleton.loose_parts))
        self.trunk = [bone for bone in self.points if bone not in apart]

    def family(self, name):
        bones = skeleton_bones = self.skeleton.bones
        if name not in bones:
            return set()
        found = {name}
        for bone, details in skeleton_bones.items():
            if details[2] in found:
                found.add(bone)
        return found

    def measure(self):
        gathered = {}
        for mesh in self.skeleton.armature.children:
            if mesh.type != "MESH":
                continue
            places = np.empty(len(mesh.data.vertices) * 3, np.float32)
            mesh.data.vertices.foreach_get("co", places)
            places = places.reshape(-1, 3)
            names = {group.index: group.name for group in mesh.vertex_groups}
            for vertex in mesh.data.vertices:
                for link in vertex.groups:
                    if link.weight > self.firmness:
                        gathered.setdefault(names[link.group], []).append(places[vertex.index])
        head = self.skeleton.skull()
        points = {name: self.thinned(np.array(places)) for name, places in gathered.items() if not name.startswith("cape.")}
        return points | {"head": head}

    def thinned(self, places):
        step = max(1, len(places) // self.most_points)
        return places[::step]

    def lowest(self, pose, bones):
        low = None
        for bone in bones:
            if bone not in self.points:
                continue
            turn = np.array(pose.delta[bone])
            heights = self.points[bone] @ turn[2, :3] + turn[2, 3]
            index = int(np.argmin(heights))
            if low is None or heights[index] < low.z:
                low = Vector(self.points[bone][index] @ turn[:3, :3].T + turn[:3, 3])
        return low


class Ground:
    def __init__(self, shape):
        self.shape = shape
        self.skeleton = shape.skeleton
        self.slack = 0.006
        self.tries = 5
        self.elbow_lift = 6.0
        self.farthest_turn = 40.0
        self.blade_length = 0.0
        self.propped = ()
        self.blade_thickness = 0.020

    def support(self, pose, state, rests=False):
        state.apply(pose)
        held_turn = pose.delta[self.skeleton.weapon_hand].to_quaternion() if self.blade_length else None
        low = self.shape.lowest(pose, self.shape.trunk).z
        if rests or low < -self.slack:
            state.values[self.skeleton.root][6] -= low
            state.apply(pose)
        for _ in range(self.tries):
            moved = [self.support_limb(pose, state, limb, rests) for limb in self.skeleton.limbs()]
            if not any(moved):
                break
            state.apply(pose)
            if held_turn:
                self.keep_weapon_turned(pose, state, held_turn)
        for name in self.skeleton.loose_parts:
            if name in pose.parents:
                self.level(pose, name, rests)

    def keep_weapon_turned(self, pose, state, held_turn):
        hand = self.skeleton.weapon_hand
        state.values[f"{hand}:turn"][:] = pose.delta[pose.parents[hand]].to_quaternion().inverted() @ held_turn
        state.apply(pose)

    def support_limb(self, pose, state, limb, rests):
        upper, end = self.shape.limb_groups[limb.end]
        low = self.end_height(pose, limb, end)
        place, pole = state.values[f"{limb.end}:place"], state.values[f"{limb.end}:pole"]
        moved = False
        if low < -self.slack or rests and low > self.slack and limb.end not in self.propped:
            place[2] -= low
            moved = True
        joint = self.shape.lowest(pose, upper)
        if joint is not None and joint.z < -self.slack:
            if limb.planted and pole[2] < 0 and not rests:
                state.values[self.skeleton.root][6] -= 0.6 * joint.z
            else:
                pole[2] -= self.elbow_lift * joint.z
                place[2] -= 0.5 * joint.z
            moved = True
        return moved

    def end_height(self, pose, limb, bones):
        point = self.shape.lowest(pose, bones)
        low = point.z if point else pose.point(limb.end).z
        if self.blade_length and limb.end == self.skeleton.weapon_hand:
            grip = pose.matrix(self.skeleton.weapon_grip)
            low = min(low, *((grip @ Vector((0, along, 0))).z - self.blade_thickness for along in (-0.15, self.blade_length)))
        return low

    def level(self, pose, name, rests):
        point = self.shape.lowest(pose, self.shape.family(name))
        if point is None or point.z > -self.slack and not (rests and point.z > self.slack):
            return
        pivot = pose.point(name)
        arm = point - pivot
        now, wanted = (math.degrees(math.asin(max(-1.0, min(1.0, height / arm.length)))) for height in (arm.z, -pivot.z))
        angle = max(-self.farthest_turn, min(self.farthest_turn, wanted - now))
        axis = arm.cross(Vector((0, 0, 1))).normalized()
        turn = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(angle), 4, axis) @ Matrix.Translation(-pivot)
        pose.fixed[name] = turn @ pose.delta[name]
        pose.solve()
