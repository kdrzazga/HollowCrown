from pathlib import Path

import bpy
import numpy as np


class Parchment:
    def __init__(self):
        self.path = Path(__file__).resolve().parent / "resources" / "parchment.png"
        self.pixels = 1024
        self.width, self.height = 1.34, 1.70
        self.random = np.random.default_rng(11)
        across, up = np.meshgrid(np.linspace(0, self.width, self.pixels), np.linspace(0, self.height, self.pixels))
        self.across, self.up = across, up
        self.color = np.ones((self.pixels, self.pixels, 3)) * (0.86, 0.76, 0.56)
        self.alpha = np.ones((self.pixels, self.pixels))

    def noise(self, cell):
        columns, rows = int(self.width / cell) + 3, int(self.height / cell) + 3
        grid = self.random.random((rows, columns))
        x, y = self.across / cell, self.up / cell
        column, row = x.astype(int), y.astype(int)
        right, top = x - column, y - row
        right, top = right * right * (3 - 2 * right), top * top * (3 - 2 * top)
        lower = grid[row, column] * (1 - right) + grid[row, column + 1] * right
        upper = grid[row + 1, column] * (1 - right) + grid[row + 1, column + 1] * right
        return lower * (1 - top) + upper * top

    def layered_noise(self, cell, layers):
        weights = [0.5**layer for layer in range(layers)]
        return sum(weight * self.noise(cell * weight) for weight in weights) / sum(weights)

    def shade(self, amount):
        self.color *= amount[..., None]

    def blend(self, share, color):
        self.color = self.color * (1 - share[..., None]) + np.array(color) * share[..., None]

    def build(self):
        self.shade(0.80 + 0.34 * self.layered_noise(0.45, 6))
        self.shade(0.95 + 0.10 * self.noise(0.004))
        self.blend(0.30 * np.clip(self.layered_noise(0.30, 3) * 3 - 1.8, 0, 1), (0.50, 0.33, 0.16))
        self.fold()
        self.wear_edges()
        self.seal((self.width / 2, 0.30), 0.125)
        self.save()

    def fold(self):
        for distance in (self.up - self.height * 0.36, self.up - self.height * 0.68):
            bent = distance + 0.006 * (self.noise(0.2) - 0.5)
            self.shade(1 - 0.20 * np.exp(-((bent / 0.004) ** 2)) + 0.10 * np.exp(-(((bent - 0.010) / 0.007) ** 2)) - 0.06 * np.exp(-((bent / 0.05) ** 2)))

    def wear_edges(self):
        edge = np.minimum.reduce([self.across, self.width - self.across, self.up, self.height - self.up])
        edge = edge - 0.012 - 0.050 * self.layered_noise(0.10, 5) ** 1.5
        self.blend(0.75 * np.exp(-np.clip(edge, 0, None) / 0.035), (0.30, 0.18, 0.08))
        self.alpha = np.clip(edge / 0.0025, 0, 1)

    def seal(self, center, radius):
        x, y = self.across - center[0], self.up - center[1]
        angle, distance = np.arctan2(y, x), np.hypot(x, y)
        rim = radius * (1 + 0.05 * np.sin(3 * angle + 1) + 0.035 * np.sin(7 * angle) + 0.02 * np.sin(11 * angle + 2))
        shadow = np.clip(1 - (np.hypot(x - 0.008, y + 0.012) - rim) / 0.025, 0, 1)
        self.shade(1 - 0.45 * shadow)
        height = 0.016 * np.clip((rim - distance) / 0.022, 0, 1) ** 0.5 - 0.007 * self.soft(0.092 - distance) + 0.007 * self.soft(self.crown(x / radius, y / radius) * radius)
        slope_up, slope_across = np.gradient(height, self.height / self.pixels, self.width / self.pixels)
        normal = np.stack([-slope_across, -slope_up, np.ones_like(height)], -1)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        light = np.array((-0.45, 0.60, 0.66))
        glare = np.clip(normal @ (light + (0, 0, 1)) / np.linalg.norm(light + (0, 0, 1)), 0, 1) ** 40
        wax = np.array((0.50, 0.045, 0.06)) * (0.35 + 0.95 * np.clip(normal @ light, 0, 1))[..., None] + 0.35 * glare[..., None]
        covered = np.clip((rim - distance) / 0.002, 0, 1)[..., None]
        self.color = self.color * (1 - covered) + wax * covered

    def soft(self, inside):
        return np.clip(inside / 0.006 + 0.5, 0, 1)

    def crown(self, x, y):
        band = np.minimum(0.42 - abs(x), np.minimum(y + 0.34, -0.16 - y))
        tooth = 0.46 - 0.16 * (abs(x) > 0.14) - 1.9 * abs((x + 0.14) % 0.28 - 0.14)
        points = np.minimum(0.42 - abs(x), np.minimum(y + 0.10, (tooth - y) * 0.46))
        return np.maximum(band, points)

    def save(self):
        self.path.parent.mkdir(exist_ok=True)
        image = bpy.data.images.new("parchment", self.pixels, self.pixels, alpha=True)
        image.pixels.foreach_set(np.dstack([np.clip(self.color, 0, 1), self.alpha]).astype(np.float32).ravel())
        image.file_format = "PNG"
        image.save(filepath=str(self.path))
        print("PARCHMENT", self.path)


if __name__ == "__main__":
    Parchment().build()
