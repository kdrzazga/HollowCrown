import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


class IconStudio:
    def __init__(self):
        self.root = Path(__file__).resolve().parents[1]
        self.output = self.root / "game" / "resources"
        self.pixels = 256
        self.margin = 1.12

    def prepare_scene(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 96
        scene.render.film_transparent = True
        scene.render.resolution_x = scene.render.resolution_y = self.pixels
        scene.view_settings.view_transform = "Standard"
        world = bpy.data.worlds.new("studio")
        world.use_nodes = True
        background = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
        background.inputs["Color"].default_value = (0.75, 0.80, 0.90, 1)
        background.inputs["Strength"].default_value = 0.9
        scene.world = world
        self.add_lamp((-2, -3, 3), 260)
        self.add_lamp((3, -2, -1), 60)
        camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        camera.data.type = "ORTHO"
        camera.location = 0, -5, 0
        camera.rotation_euler = math.pi / 2, 0, 0
        scene.collection.objects.link(camera)
        scene.camera = camera

    def add_lamp(self, place, power):
        lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "AREA"))
        lamp.data.energy = power
        lamp.data.size = 2.0
        lamp.location = place
        lamp.rotation_euler = (-Vector(place)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(lamp)

    def load(self, path, part=None):
        bpy.ops.import_scene.gltf(filepath=str(self.root / path))
        for item in [item for item in bpy.context.scene.objects if item.type == "EMPTY" or (item.type == "MESH" and part and item.name != part)]:
            if item.type == "MESH":
                bpy.data.objects.remove(item)
        return [item for item in bpy.context.scene.objects if item.type == "MESH"]

    def points(self, items):
        return np.array([item.matrix_world @ vertex.co for item in items for vertex in item.data.vertices])

    def lay_diagonally(self, items):
        points = self.points(items)
        _, axes = np.linalg.eigh(np.cov((points - points.mean(0)).T))
        along, across = axes[:, 2], axes[:, 1]
        reach = (points - points.mean(0)) @ along
        if reach.max() < -reach.min():
            along = -along
        facing = np.cross(along, across)
        turn = Matrix([list(across), list(-facing), list(along)]).to_4x4()
        self.transform(items, Matrix.Rotation(math.radians(45), 4, "Y") @ turn)

    @staticmethod
    def transform(items, matrix):
        for item in items:
            item.matrix_world = matrix @ item.matrix_world
        bpy.context.view_layer.update()

    def photograph(self, items, name):
        points = self.points(items)
        low, high = points.min(0), points.max(0)
        self.transform(items, Matrix.Translation(-Vector((low + high) / 2)))
        bpy.context.scene.camera.data.ortho_scale = max(high[0] - low[0], high[2] - low[2]) * self.margin
        bpy.context.scene.render.filepath = str(self.output / name)
        bpy.ops.render.render(write_still=True)
        print("ICON", name)

    def build(self):
        self.prepare_scene()
        sword = self.load("characters/AldrenVey/Sword.glb")
        self.lay_diagonally(sword)
        self.photograph(sword, "sword.png")
        self.prepare_scene()
        crossbow = [item for item in self.load("characters/AldrenVey/Crossbow.glb") if not item.name.startswith("Crossbow_Loose")]
        bpy.data.objects.remove(bpy.data.objects["Crossbow_Loose"])
        self.transform(crossbow, Matrix.Rotation(math.radians(-45), 4, "Y") @ Matrix.Rotation(math.pi, 4, "X"))
        self.photograph(crossbow, "crossbow.png")
        self.prepare_scene()
        keys = self.load("acts/act1/saltgate_docks/SaltgateDocks.glb", "Decor_Keys")
        self.transform(keys, Matrix.Rotation(math.pi, 4, "Z"))
        self.photograph(keys, "keys.png")
        self.photograph_axe()
        self.photograph_bomb()
        self.photograph_mask()
        self.photograph_mercy()
        self.photograph_pickaxe()

    def photograph_axe(self):
        self.prepare_scene()
        axe = self.load("characters/AldrenVey/Axe.glb")
        self.lay_diagonally(axe)
        self.photograph(axe, "axe.png")

    def photograph_pickaxe(self):
        self.prepare_scene()
        pickaxe = self.load("characters/AldrenVey/Pickaxe.glb")
        self.lay_diagonally(pickaxe)
        self.photograph(pickaxe, "pickaxe.png")

    def photograph_bomb(self):
        self.prepare_scene()
        bomb = self.load("game/resources/Bomb.glb")
        self.transform(bomb, Matrix.Rotation(math.radians(20), 4, "Y"))
        self.photograph(bomb, "bomb.png")

    def photograph_mercy(self):
        self.prepare_scene()
        vial = self.load("game/resources/Mercy.glb")
        self.transform(vial, Matrix.Rotation(math.radians(20), 4, "Y"))
        self.photograph(vial, "mercy.png")

    def photograph_mask(self):
        self.prepare_scene()
        self.photograph(self.load("characters/AldrenVey/Mask.glb"), "mask.png")


if __name__ == "__main__":
    IconStudio().build()
