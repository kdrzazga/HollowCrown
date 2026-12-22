import bpy
import numpy as np


class PalacePainter:
    def __init__(self, maker_random=23):
        self.size = 512
        self.random = np.random.default_rng(maker_random)
        self.down, self.across = np.mgrid[0:self.size, 0:self.size] / self.size

    def noise(self, cells):
        grid = self.random.random((cells, cells))
        steps = np.arange(self.size) * cells / self.size
        low = steps.astype(int)
        share = (steps - low) ** 2 * (3 - 2 * (steps - low))
        high = (low + 1) % cells
        top = grid[np.ix_(low, low)] * (1 - share) + grid[np.ix_(low, high)] * share
        bottom = grid[np.ix_(high, low)] * (1 - share) + grid[np.ix_(high, high)] * share
        return top * (1 - share[:, None]) + bottom * share[:, None]

    def cloud(self):
        return 0.5 * self.noise(4) + 0.3 * self.noise(9) + 0.2 * self.noise(24)

    @staticmethod
    def step(low, high, value):
        share = np.clip((value - low) / (high - low), 0, 1)
        return share * share * (3 - 2 * share)

    @staticmethod
    def mix(first, second, share):
        return np.array(first) * (1 - share[..., None]) + np.array(second) * share[..., None]

    def save(self, name, colour):
        pixels = np.ones((self.size, self.size, 4), np.float32)
        pixels[..., :3] = np.clip(colour, 0, 1)
        image = bpy.data.images.new(name, self.size, self.size)
        image.pixels.foreach_set(pixels.ravel())
        image.pack()
        return image

    def plain(self, name, colour, depth=0.12):
        return self.save(name, np.array(colour) * (1 - depth + 2 * depth * self.cloud())[..., None])

    def marble(self, name, base, vein):
        bend = self.across * 3 + self.down * 2 + 2.2 * self.cloud()
        lines = 1 - self.step(0.0, 0.10, np.abs(np.sin(bend * np.pi)))
        return self.save(name, self.mix(base, vein, 0.75 * lines) * (0.90 + 0.20 * self.cloud())[..., None])

    def flourish(self, repeats):
        pattern = np.zeros((self.size, self.size))
        for shift in (0.0, 0.5):
            x = (self.across * repeats + shift) % 1 - 0.5
            y = (self.down * repeats + shift) % 1 - 0.5
            radius, angle = np.hypot(x, y * 0.80), np.arctan2(y, x)
            for size, petals, width in ((0.33, 6, 0.030), (0.23, 6, 0.045), (0.10, 5, 0.050)):
                edge = size * (1 + 0.24 * np.cos(angle * petals + size * 9))
                pattern = np.maximum(pattern, 1 - self.step(width * 0.5, width, np.abs(radius - edge)))
            leaf = np.abs(x - 0.09 * np.sin(y * 2 * np.pi)) - 0.035 * np.cos(y * np.pi) ** 2
            pattern = np.maximum(pattern, 0.8 * (1 - self.step(0.0, 0.02, leaf)))
        return pattern

    def damask(self, name, ground, figure, repeats=5):
        weave = 0.94 + 0.06 * np.sin(self.across * 2 * np.pi * 128) * np.sin(self.down * 2 * np.pi * 128)
        return self.save(name, self.mix(ground, figure, self.flourish(repeats)) * weave[..., None])

    def brocade(self, name):
        colour = self.mix((0.44, 0.34, 0.15), (0.80, 0.70, 0.46), self.flourish(4))
        flowers = self.step(0.62, 0.70, self.noise(14))
        return self.save(name, colour * (1 - 0.55 * flowers[..., None]) + np.array((0.45, 0.12, 0.07)) * 0.55 * flowers[..., None])

    def carpet(self, name):
        colour = self.mix((0.78, 0.71, 0.58), (0.66, 0.42, 0.34), 0.45 * self.flourish(9))
        x, y = self.across - 0.5, self.down - 0.5
        radius, angle = np.hypot(x, y), np.arctan2(y, x)
        medallion = (radius < 0.17 * (1 + 0.12 * np.cos(8 * angle))) & (radius > 0.13 * (1 + 0.12 * np.cos(8 * angle)))
        border = np.maximum(np.abs(x), np.abs(y))
        colour[medallion] = 0.55, 0.20, 0.18
        colour[(border > 0.40) & (border < 0.415)] = 0.50, 0.22, 0.18
        colour[(border > 0.47) & (border < 0.485)] = 0.32, 0.30, 0.38
        return self.save(name, colour * (0.88 + 0.24 * self.noise(128))[..., None])

    def parquet(self, name):
        x, y = self.across * 2 % 1, self.down * 2 % 1
        slanted, crossed = (x + y) * 4, (x - y) * 4
        checker = (np.floor(slanted / 2) + np.floor(crossed / 2)) % 2
        along = np.where(checker > 0, slanted, crossed)
        grain = 0.86 + 0.14 * np.sin(np.where(checker > 0, crossed, slanted) * 40 + 6 * self.noise(16))
        joint = self.step(0.0, 0.06, np.minimum(along % 1, 1 - along % 1))
        frame = np.minimum.reduce([x, 1 - x, y, 1 - y])
        colour = self.mix((0.44, 0.24, 0.11), (0.62, 0.38, 0.19), checker)
        colour[frame < 0.07] = 0.36, 0.18, 0.08
        joint = np.where(frame < 0.07, self.step(0.0, 0.008, np.abs(frame - 0.07)), joint)
        return self.save(name, colour * (grain * (0.45 + 0.55 * joint))[..., None])


class PalaceMaterials:
    def __init__(self, materials):
        paint = PalacePainter()
        make = self.make = materials.create
        self.materials = {
            "gilt": make("Gilt", paint.plain("Gilt", (0.86, 0.60, 0.22), 0.20), 0.30, glow=(0.10, 0.055, 0.012)),
            "creammarble": make("CreamMarble", paint.marble("CreamMarble", (0.80, 0.74, 0.63), (0.58, 0.47, 0.34)), 0.35),
            "whitemarble": make("WhiteMarble", paint.marble("WhiteMarble", (0.84, 0.83, 0.79), (0.56, 0.56, 0.58)), 0.30),
            "bluemarble": make("BlueMarble", paint.marble("BlueMarble", (0.10, 0.15, 0.24), (0.46, 0.50, 0.56)), 0.28),
            "parquet": make("Parquet", paint.parquet("Parquet"), 0.24),
            "wallsilk": make("WallSilk", paint.damask("WallSilk", (0.72, 0.62, 0.46), (0.80, 0.71, 0.55)), 0.75),
            "creampaint": make("CreamPaint", paint.plain("CreamPaint", (0.78, 0.70, 0.55), 0.06), 0.70),
            "redvelvet": make("RedVelvet", paint.plain("RedVelvet", (0.46, 0.035, 0.050), 0.22), 0.85),
            "redbrocade": make("RedBrocade", paint.damask("RedBrocade", (0.42, 0.10, 0.06), (0.74, 0.47, 0.24), 4), 0.70),
            "goldbrocade": make("GoldBrocade", paint.brocade("GoldBrocade"), 0.62),
            "olivesilk": make("OliveSilk", paint.plain("OliveSilk", (0.42, 0.37, 0.25), 0.10), 0.62),
            "carpet": make("Carpet", paint.carpet("Carpet"), 0.95),
            "mahogany": make("Mahogany", paint.plain("Mahogany", (0.30, 0.10, 0.045), 0.25), 0.25),
            "crystal": make("Crystal", paint.plain("Crystal", (0.90, 0.92, 0.95), 0.05), 0.08, glow=(0.30, 0.27, 0.20)),
            "wax": make("Wax", paint.plain("Wax", (0.90, 0.84, 0.70), 0.05), 0.60, glow=(0.16, 0.11, 0.05)),
            "moonglass": make("MoonGlass", paint.plain("MoonGlass", (0.34, 0.44, 0.60), 0.18), 0.15, glow=(0.09, 0.14, 0.24)),
            "warmglass": make("WarmGlass", paint.plain("WarmGlass", (0.90, 0.62, 0.28), 0.18), 0.25, glow=(0.85, 0.48, 0.16)),
            "mirror": make("Mirror", paint.plain("Mirror", (0.42, 0.40, 0.36), 0.30), 0.06, glow=(0.07, 0.06, 0.045)),
            "lampshade": make("Lampshade", paint.plain("Lampshade", (0.90, 0.78, 0.54), 0.05), 0.80, glow=(0.62, 0.40, 0.16)),
            "hedge": make("Hedge", paint.plain("Hedge", (0.09, 0.17, 0.07), 0.60), 0.95),
            "lawn": make("Lawn", paint.plain("Lawn", (0.15, 0.22, 0.09), 0.35), 0.95),
            "gravel": make("Gravel", paint.plain("Gravel", (0.46, 0.42, 0.35), 0.25), 0.95),
            "tiles": make("KitchenTiles", paint.plain("KitchenTiles", (0.52, 0.44, 0.35), 0.20), 0.60),
        }
