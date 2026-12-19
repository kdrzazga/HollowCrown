import numpy as np

from common.modelling.townsfolk import TownsfolkOutfit


class RobedOutfit(TownsfolkOutfit):
    def add_wide_sleeve(self, name, side, label, reaches, radii, material):
        path = self.arm_path(side)
        keys = np.linspace(0, 1, len(path))
        along = np.stack([np.interp(reaches, keys, path[:, axis]) for axis in range(3)], 1)
        joint = np.array([side * (0.19 + self.arm_shift), 0.010, 1.485])
        dome = [joint + np.array([-side * lean, 0, rise]) for lean, rise in ((0.008, 0.020), (0.006, 0.016), (0.003, 0.008), (0.0, -0.004))]
        wide = np.concatenate([dome, along])
        shoulder = [(0.0008, 0.0008), (0.018, 0.021), (0.033, 0.037), (0.042, 0.047)]

        def creases(t, angle):
            elbow = np.exp(-0.5 * ((t - 0.56) / 0.13) ** 2)
            return 0.0045 * np.sin(t * 44 + 2.4 * np.sin(angle + side)) * elbow + 0.0070 * np.sin(angle * 4 + t * 7) * np.clip((t - 0.45) / 0.55, 0, 1)

        self.add_ragged_tube(name, wide, [*shoulder, *radii], material, [f"upper_arm.{label}", f"forearm.{label}"], 0.0, 1, 44, 60, creases)
        return along[-1], along[-1] - along[-2]

    def add_sleeve_rim(self, name, side, label, centre, along, radii, material):
        along = along / np.linalg.norm(along)
        turn = np.linspace(0, 2 * np.pi, 49)
        sideways = np.cross((0, 1, 0), along)
        sideways /= np.linalg.norm(sideways)
        forward = np.cross(along, sideways)
        wide, deep = radii
        ripple = 0.0070 * np.sin(turn * 4 + 7)
        rim = centre + np.outer(np.cos(turn) * (wide + ripple), sideways) + np.outer(np.sin(turn) * (deep + ripple), forward)
        self.builder.add_tube(name, rim, [0.0042] * 49, material, [f"upper_arm.{label}", f"forearm.{label}"], 10, rows=110, reference=tuple(along + (0.01, 0.02, 0)))

    def robe_folds(self, theta, z):
        skirt = 0.0170 * np.sin(theta * 12 + 1.1 * np.sin(theta * 3)) * np.clip((1.02 - z) / 0.60, 0, 1) ** 1.2
        gathers = 0.0030 * np.sin(theta * 24 + 1.5 * np.sin(theta * 4)) * np.exp(-0.5 * ((z - self.belt_height + 0.03) / 0.035) ** 2)
        return skirt + gathers

    def build_robe(self, material, trim, hem, top):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 131), np.linspace(0, 1, 60))
        z = hem + (top(theta) - hem) * rise
        points = self.torso_point(theta, z, self.robe_folds(theta, z))
        self.finish_cloth(self.builder.add_grid("Robe", points, material, self.coat_weights, self.cloth_uv(theta, z)), 0.0045)
        around = np.linspace(-np.pi, np.pi, 131)
        edge = np.full(131, hem + 0.004)
        rim = self.torso_point(around, edge, 0.001 + self.robe_folds(around, edge))
        self.builder.add_tube("RobeHem", rim, [0.0056] * 131, trim, self.coat_weights, 10, rows=240, reference=(0.01, 0.02, 1))

    def hang_from_belt(self, name, angle, drop, lift, radius, material):
        top = self.torso_point(np.array(angle), np.array(self.belt_height), 0.016)
        end = self.torso_point(np.array(angle), np.array(self.belt_height - drop), lift)
        self.builder.add_tube(name, [top, (top + end) / 2 + (0, 0, 0.004), end], [radius] * 3, material, self.coat_weights, 10, lambda t, a: radius * 0.3 * np.sin(t * 90 + 2 * a), rows=40)
        return end
