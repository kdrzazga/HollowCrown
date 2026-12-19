import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

from common.modelling.sculpting import smoothstep


class Cape:
    def __init__(self, surface, skeleton, sheath_contact=None):
        self.surface = surface
        self.skeleton = skeleton
        self.sheath_contact = sheath_contact
        self.columns, self.rows = 7, 6
        self.refine = 2
        self.top, self.bottom = 0.17, 1.0
        self.substeps = 8
        self.iterations = 6
        self.stiffness = 11.0
        self.drag = 1.15
        self.damping = 1.6
        self.weight = 5.0
        self.warmup_cycles = 4
        self.settling_frames = 25
        self.limbs = [
            ("thigh", (0.095, 0, 0.90), (0.115, -0.005, 0.52), 0.150), ("shin", (0.115, -0.005, 0.52), (0.130, 0.025, 0.10), 0.128),
            ("foot", (0.130, 0.025, 0.09), (0.130, 0.080, 0.04), 0.122), ("foot", (0.130, 0.025, 0.06), (0.145, -0.170, 0.03), 0.085),
            ("thigh", (0.095, 0, 0.92), (0.105, 0, 0.76), 0.190),
            ("upper_arm", (0.215, 0.010, 1.40), (0.272, 0.022, 1.215), 0.112), ("forearm", (0.272, 0.022, 1.215), (0.333, -0.028, 0.975), 0.104),
        ]
        self.floor_height = 0.035
        self.leg_margin, self.arm_margin = 0.050, 0.040
        self.skirt = ((0.0, 0.005, 1.00), (0.0, 0.03, 0.80), 0.178)
        self.back_heights = (1.02, 1.08, 1.14, 1.20, 1.26, 1.32, 1.38, 1.44, 1.48)
        self.back_middle = (0.131, 0.113, 0.098, 0.102, 0.110, 0.120, 0.125, 0.124, 0.117)
        self.back_side = (0.076, 0.050, 0.045, 0.048, 0.050, 0.069, 0.081, 0.080, 0.064)
        self.back_clearance, self.back_radius = 0.018, 0.070
        self.back = self.back_spheres()
        self.prepare_grid()
        self.add_bones()

    def back_spheres(self):
        spheres = []
        for height, middle, side in zip(self.back_heights, self.back_middle, self.back_side):
            bone = "chest" if height > 1.28 else "spine" if height > 1.10 else "hips"
            for across in np.linspace(-1, 1, 7):
                depth = middle + (side - middle) * abs(across) ** 2.4
                spheres.append((bone, Vector((0.16 * across, depth + self.back_clearance - self.back_radius, height))))
        return spheres

    def prepare_grid(self):
        fine_rows = (self.rows - 1) * self.refine + 1
        fine_columns = (self.columns - 1) * self.refine + 1
        self.along = np.linspace(self.top, self.bottom, fine_rows)
        self.around = np.linspace(-1, 1, fine_columns)
        grid_around, grid_along = np.meshgrid(self.around, self.along)
        self.rest = self.surface(grid_along, grid_around)
        self.contact = self.contact_weight(self.rest)
        look_along, look_around = np.linspace(0, 1, 160), np.linspace(-1, 1, 161)
        dense_around, dense_along = np.meshgrid(look_around, look_along)
        dense = self.surface(dense_along, dense_around).reshape(-1, 3)
        self.lookup = KDTree(len(dense))
        for index, point in enumerate(dense):
            self.lookup.insert(point, index)
        self.lookup.balance()
        self.dense_coordinates = np.stack([dense_along.ravel(), dense_around.ravel()], 1)

    def contact_weight(self, points):
        if self.sheath_contact is None:
            return np.zeros(points.shape[:-1])
        return self.sheath_contact(points)

    def node(self, row, column):
        return self.rest[row * self.refine, column * self.refine]

    def bone_name(self, row, column):
        return f"cape.{column}.{row}"

    def add_bones(self):
        for column in range(self.columns):
            for row in range(self.rows - 1):
                self.skeleton.add_bone(self.bone_name(row, column), self.node(row, column), self.node(row + 1, column), "chest")

    def weights(self, points):
        found = [self.lookup.find(point)[1] for point in points]
        along, around = self.dense_coordinates[found].T
        depth = (along - self.top) / (self.bottom - self.top) * (self.rows - 1) - 0.5
        across = (around + 1) / 2 * (self.columns - 1)
        contact = self.contact_weight(points)
        result = {"chest": (1 - contact) * np.clip(-depth, 0, 1)}
        if self.sheath_contact is not None:
            result["sheath"] = contact
        for column in range(self.columns):
            sideways = np.clip(1 - np.abs(across - column), 0, 1)
            for row in range(self.rows - 1):
                vertical = np.clip(1 - np.abs(depth - row), 0, 1)
                if row == self.rows - 2:
                    vertical = np.where(depth > row, 1, vertical)
                result[self.bone_name(row, column)] = (1 - contact) * sideways * vertical
        return result

    def transform(self, matrix, points):
        table = np.array(matrix)
        return points @ table[:3, :3].T + table[:3, 3]

    def targets(self, pose):
        upper = self.transform(pose.delta["chest"], self.rest)
        lower = self.transform(pose.delta["hips"], self.rest)
        share = smoothstep(0.0, 0.5, np.linspace(0, 1, len(self.along)))[:, None, None]
        target = upper * (1 - share) + lower * share
        held = self.transform(pose.delta["sheath"], self.rest) if self.sheath_contact is not None else target
        return target, held, upper[0]

    def obstacles(self, pose):
        centres, radii, margins = [], [], []
        capsules = [(f"{bone}.{side}", sign, start, end, radius) for side, sign in (("L", 1), ("R", -1)) for bone, start, end, radius in self.limbs]
        for name, sign, start, end, radius in capsules:
            first = pose.delta[name] @ Vector((sign * start[0], *start[1:]))
            last = pose.delta[name] @ Vector((sign * end[0], *end[1:]))
            centres += [first.lerp(last, t) for t in np.linspace(0, 1, 9)]
            radii += [radius] * 9
            margins += [self.arm_margin if "arm" in name else self.leg_margin] * 9
        for bone, centre in self.back:
            centres.append(pose.delta[bone] @ centre)
            radii.append(self.back_radius)
            margins.append(0.0)
        start, end, radius = self.skirt
        for t in np.linspace(0, 1, 4):
            centres.append(pose.delta["hips"] @ Vector(start).lerp(Vector(end), t))
            radii.append(radius)
            margins.append(0.0)
        return np.array(centres), np.array(radii), np.array(margins)

    def collide_tumbling(self, points, obstacles, turn):
        centres, radii, margins = obstacles
        points[...] = points @ turn
        self.push_off(points, (centres @ turn, radii, margins))
        points[...] = points @ turn.T
        points[..., 2] = np.maximum(points[..., 2], self.floor_height)

    def collide(self, points, obstacles):
        self.push_off(points, obstacles)
        points[..., 2] = np.maximum(points[..., 2], self.floor_height)

    def push_off(self, points, obstacles):
        centres, radii, margins = obstacles
        dx = np.maximum(np.abs(points[..., 0, None] - centres[:, 0]) - margins, 0)
        dz = points[..., 2, None] - centres[:, 2]
        inside = radii**2 - dx**2 - dz**2
        behind = np.where(inside > 0, centres[:, 1] + np.sqrt(np.clip(inside, 0, None)), -9.0).max(-1)
        push = np.clip(behind - points[..., 1], 0, None) * (1 - self.contact)
        points[..., 1] += np.minimum(push, 0.05)

    def links(self):
        rows, columns = self.rest.shape[:2]
        index = np.arange(rows * columns).reshape(rows, columns)
        pairs = [(index[:-1], index[1:]), (index[:, :-1], index[:, 1:]), (index[:-1, :-1], index[1:, 1:]), (index[:-1, 1:], index[1:, :-1]), (index[:-2], index[2:])]
        flat = self.rest.reshape(-1, 3)
        result = []
        for first, second in pairs:
            first, second = first.ravel(), second.ravel()
            result.append((first, second, np.linalg.norm(flat[first] - flat[second], axis=1)))
        return result

    def satisfy_links(self, points, links, free):
        flat, mobility = points.reshape(-1, 3), free.reshape(-1)
        for first, second, length in links:
            gap = flat[second] - flat[first]
            distance = np.linalg.norm(gap, axis=1)
            total = np.maximum(mobility[first] + mobility[second], 1e-6)
            correction = gap * ((distance - length) / np.maximum(distance, 1e-6) / total)[:, None]
            change, count = np.zeros_like(flat), np.zeros(len(flat))
            np.add.at(change, first, correction * mobility[first][:, None])
            np.add.at(change, second, -correction * mobility[second][:, None])
            np.add.at(count, first, 1)
            np.add.at(count, second, 1)
            flat += change / np.maximum(count, 1)[:, None] * 1.4

    def simulate(self, motion, poses):
        step = 1 / motion.fps / self.substeps
        prepared = [(self.targets(pose), self.obstacles(pose)) for pose in poses]
        turns = [np.array(pose.delta["chest"].to_3x3()) for pose in poses] if motion.tumbles else None
        links = self.links()
        free = np.ones(self.rest.shape[:2])
        free[0] = 0
        points = prepared[0][0][0].copy()
        velocity = np.zeros_like(points)
        cycles = self.warmup_cycles if motion.loops and motion.speed else 2
        recorded = [points.copy()]
        for cycle in range(cycles):
            if cycle:
                recorded = [recorded[-1]]
            settling = not motion.loops and cycle == 0
            for frame in range(self.settling_frames if settling else motion.frames):
                now, following = (0, 0) if settling else (frame, frame + 1)
                wind = np.zeros(3) if settling else motion.wind(frame)
                for part in range(self.substeps):
                    share = (part + 1) / self.substeps
                    (target0, held0, top0), _ = prepared[now]
                    (target1, held1, top1), obstacles = prepared[following]
                    target = target0 + (target1 - target0) * share
                    held = held0 + (held1 - held0) * share
                    pull = self.stiffness * (target - points) + self.drag * (wind - velocity) - self.damping * velocity
                    velocity += pull * step
                    if motion.tumbles:
                        velocity[..., 2] -= self.weight * (1 - turns[following][2, 2]) * step
                    previous = points.copy()
                    points = points + velocity * step
                    for _ in range(self.iterations):
                        self.satisfy_links(points, links, free)
                        points += (held - points) * self.contact[..., None]
                        if motion.tumbles:
                            self.collide_tumbling(points, obstacles, turns[following])
                        else:
                            self.collide(points, obstacles)
                        points[0] = top0 + (top1 - top0) * share
                    velocity = (points - previous) / step
                recorded.append(points.copy())
        frames = np.array(recorded)
        if motion.loops:
            drift = frames[-1] - frames[0]
            frames -= drift * np.linspace(0, 1, len(frames))[:, None, None, None]
        return frames

    def frame_at(self, points, row, column):
        fine_row, fine_column = row * self.refine, column * self.refine
        down = Vector(points[fine_row + self.refine, fine_column] - points[fine_row, fine_column]).normalized()
        left, right = max(fine_column - self.refine, 0), min(fine_column + self.refine, points.shape[1] - 1)
        across = Vector(points[fine_row + 1, right] - points[fine_row + 1, left])
        across = (across - down * across.dot(down)).normalized()
        return Matrix((across, down, across.cross(down))).transposed()

    def apply(self, motion, poses):
        for pose, points in zip(poses, self.simulate(motion, poses)):
            for column in range(self.columns):
                for row in range(self.rows - 1):
                    turn = self.frame_at(points, row, column) @ self.frame_at(self.rest, row, column).transposed()
                    head = Vector(points[row * self.refine, column * self.refine])
                    pose.fixed[self.bone_name(row, column)] = Matrix.Translation(head) @ turn.to_4x4() @ Matrix.Translation(-Vector(self.node(row, column)))
            pose.solve()
