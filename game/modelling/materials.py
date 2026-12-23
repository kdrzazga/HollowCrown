import bpy
import numpy as np


class TextureMaker:
    def __init__(self):
        self.size = 256
        self.random = np.random.default_rng(11)

    def noise(self, cells):
        grid = self.random.random((cells, cells))
        steps = np.arange(self.size) * cells / self.size
        low = steps.astype(int)
        share = steps - low
        share = share * share * (3 - 2 * share)
        high = (low + 1) % cells
        top = grid[np.ix_(low, low)] * (1 - share) + grid[np.ix_(low, high)] * share
        bottom = grid[np.ix_(high, low)] * (1 - share) + grid[np.ix_(high, high)] * share
        return top * (1 - share[:, None]) + bottom * share[:, None]

    def grain(self):
        return 0.5 * self.noise(8) + 0.3 * self.noise(32) + 0.2 * self.noise(128)

    def blocks(self, rows, columns, joint, shifted):
        row_height, column_width = self.size / rows, self.size / columns
        down, across = np.mgrid[0:self.size, 0:self.size]
        row = (down // row_height).astype(int)
        across = (across + shifted * (row % 2) * column_width / 2) % self.size
        column = (across // column_width).astype(int)
        shade = self.random.random((rows, columns))[row, column]
        edge = np.minimum.reduce([down % row_height, row_height - down % row_height, across % column_width, column_width - across % column_width])
        return 0.82 + 0.30 * shade, np.clip(edge / joint, 0, 1)

    def paint(self, name, color, shade, edge):
        brightness = shade * (0.80 + 0.40 * self.grain()) * (0.45 + 0.55 * edge)
        pixels = np.ones((self.size, self.size, 4), np.float32)
        pixels[..., :3] = np.clip(np.array(color) * brightness[..., None], 0, 1)
        image = bpy.data.images.new(name, self.size, self.size)
        image.pixels.foreach_set(pixels.ravel())
        image.pack()
        return image

    def patterned(self, name, color, rows, columns, joint=3, shifted=True):
        return self.paint(name, color, *self.blocks(rows, columns, joint, shifted))

    def craggy(self, name, color):
        cracks = np.abs(self.noise(4) - 0.5) / 0.02
        return self.paint(name, color, 0.60 + 0.45 * self.noise(6) + 0.45 * self.noise(24), np.clip(cracks, 0.55, 1))

    def plain(self, name, color):
        return self.paint(name, color, np.ones((self.size, self.size)), np.ones((self.size, self.size)))


class LevelMaterials:
    def __init__(self):
        maker = TextureMaker()
        self.materials = {
            "cobble": self.create("Cobble", maker.patterned("Cobble", (0.40, 0.40, 0.42), 8, 8, 4), 0.85),
            "stone": self.create("Stone", maker.patterned("Stone", (0.46, 0.45, 0.43), 4, 3, 4), 0.90),
            "brick": self.create("Brick", maker.patterned("Brick", (0.42, 0.27, 0.22), 12, 5, 3), 0.90),
            "planks": self.create("Planks", maker.patterned("Planks", (0.42, 0.31, 0.21), 8, 1, 3), 0.80),
            "crate": self.create("Crate", maker.patterned("Crate", (0.55, 0.42, 0.27), 6, 1, 4), 0.75),
            "mercy": self.create("MercyCrate", maker.patterned("MercyCrate", (0.78, 0.74, 0.62), 6, 1, 4), 0.70),
            "plaster": self.create("Plaster", maker.plain("Plaster", (0.56, 0.52, 0.45)), 0.95),
            "sandstone": self.create("Sandstone", maker.patterned("Sandstone", (0.64, 0.50, 0.30), 5, 3, 4), 0.90),
            "ochreplaster": self.create("OchrePlaster", maker.plain("OchrePlaster", (0.68, 0.56, 0.36)), 0.95),
            "ashstone": self.create("AshStone", maker.patterned("AshStone", (0.38, 0.40, 0.43), 4, 3, 4), 0.92),
            "tuff": self.create("Tuff", maker.patterned("Tuff", (0.46, 0.38, 0.26), 6, 4, 3), 0.95),
            "roof": self.create("Roof", maker.patterned("Roof", (0.24, 0.22, 0.25), 10, 8, 4), 0.85),
            "iron": self.create("Iron", maker.plain("Iron", (0.16, 0.16, 0.18)), 0.55),
            "steel": self.create("Steel", maker.plain("Steel", (0.52, 0.54, 0.58)), 0.40),
            "lead": self.create("Lead", maker.plain("Lead", (0.30, 0.33, 0.38)), 0.50),
            "brass": self.create("Brass", maker.plain("Brass", (0.80, 0.58, 0.24)), 0.35),
            "limewash": self.create("Limewash", maker.plain("Limewash", (0.66, 0.60, 0.50)), 0.95),
            "blanket": self.create("Blanket", maker.patterned("Blanket", (0.36, 0.16, 0.13), 32, 32, 1), 0.95),
            "crust": self.create("BreadCrust", maker.plain("BreadCrust", (0.58, 0.32, 0.12)), 0.75),
            "crumb": self.create("BreadCrumb", maker.plain("BreadCrumb", (0.86, 0.70, 0.44)), 0.90),
            "roast": self.create("RoastSkin", maker.plain("RoastSkin", (0.62, 0.30, 0.09)), 0.35),
            "bone": self.create("Bone", maker.plain("Bone", (0.86, 0.80, 0.66)), 0.60),
            "blackpudding": self.create("BlackPudding", maker.plain("BlackPudding", (0.15, 0.035, 0.035)), 0.30),
            "blood": self.create("Blood", maker.plain("Blood", (0.45, 0.02, 0.02)), 0.20),
            "rope": self.create("Rope", maker.patterned("Rope", (0.60, 0.48, 0.30), 48, 8, 2), 0.95),
            "straw": self.create("Straw", maker.patterned("Straw", (0.62, 0.52, 0.28), 24, 6, 2), 0.95),
            "water": self.create("Water", maker.plain("Water", (0.05, 0.09, 0.11)), 0.25),
            "elixir": self.create("Elixir", maker.plain("Elixir", (0.86, 0.62, 0.24)), 0.20, glow=(0.34, 0.20, 0.05)),
            "flame": self.create("Flame", maker.plain("Flame", (1.0, 0.78, 0.42)), 0.60, glow=(1.0, 0.55, 0.20)),
            "greywood": self.create("GreyWood", maker.patterned("GreyWood", (0.50, 0.51, 0.53), 6, 1, 4), 0.75),
            "darkgreywood": self.create("DarkGreyWood", maker.patterned("DarkGreyWood", (0.36, 0.37, 0.39), 8, 1, 3), 0.80),
            "earth": self.create("Earth", maker.plain("Earth", (0.27, 0.22, 0.16)), 0.95),
            "paper": self.create("Paper", maker.plain("Paper", (0.84, 0.78, 0.62)), 0.90),
            "bookleather": self.create("BookLeather", maker.plain("BookLeather", (0.30, 0.09, 0.07)), 0.55),
            "moss": self.create("Moss", maker.plain("Moss", (0.20, 0.24, 0.13)), 0.95),
            "stainedglass": self.create("StainedGlass", maker.patterned("StainedGlass", (0.46, 0.20, 0.16), 6, 4, 5), 0.30, glow=(0.22, 0.07, 0.03)),
            "godbone": self.create("GodBone", maker.plain("GodBone", (0.60, 0.60, 0.56)), 0.70),
            "leyiron": self.create("LeyIron", maker.plain("LeyIron", (0.10, 0.20, 0.42)), 0.35, glow=(0.02, 0.07, 0.22)),
            "leyglow": self.create("LeyGlow", maker.plain("LeyGlow", (0.30, 0.60, 1.0)), 0.30, glow=(0.12, 0.45, 1.0)),
            "rock": self.create("Rock", maker.craggy("Rock", (0.42, 0.41, 0.41)), 0.95),
            "darkrock": self.create("DarkRock", maker.craggy("DarkRock", (0.30, 0.28, 0.28)), 0.95),
        }

    def create(self, name, image, roughness, glow=None):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        nodes, links = material.node_tree.nodes, material.node_tree.links
        shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        links.new(texture.outputs["Color"], shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Metallic"].default_value = 0.0
        if glow:
            shader.inputs["Emission Color"].default_value = (*glow, 1)
            shader.inputs["Emission Strength"].default_value = 1.0
        return material

    def __getitem__(self, name):
        return self.materials[name]
