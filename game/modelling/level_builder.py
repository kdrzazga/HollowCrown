import math

import bpy

from game.modelling.materials import LevelMaterials
from game.modelling.meals import Meal
from game.modelling.part import Part


class LevelBuilder:
    def __init__(self, folder, name):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.folder = folder
        self.name = name
        self.materials = LevelMaterials()
        self.parts = []
        self.meals = 0

    def part(self, name):
        part = Part(name, self.materials)
        self.parts.append(part)
        return part

    def marker(self, name, place, heading=0.0, size=None):
        marker = bpy.data.objects.new(name, None)
        marker.location = place
        marker.rotation_euler = 0, 0, math.radians(heading)
        if size:
            marker.empty_display_type = "CUBE"
            marker.scale = [length / 2 for length in size]
        bpy.context.scene.collection.objects.link(marker)

    def serve(self, kind, place, house=0):
        self.meals += 1
        name = f"Food_{kind}_{house}_{self.meals}"
        Meal(self.part(f"Decor_{name}"), place).serve(kind)
        self.marker(name, place)

    def create_parts(self):
        for part in self.parts:
            part.create()

    def save(self):
        bpy.ops.wm.save_as_mainfile(filepath=str(self.folder / f"{self.name}.blend"), compress=True)
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.export_scene.gltf(filepath=str(self.folder / f"{self.name}.glb"), export_format="GLB", use_selection=True, export_yup=True, export_tangents=True, export_animations=False)
        print(self.name, len(self.parts), "parts", sum(len(part.faces) for part in self.parts), "faces")
