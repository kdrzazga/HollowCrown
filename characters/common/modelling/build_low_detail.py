import sys
import traceback
from pathlib import Path

import bpy


class LowDetailExporter:
    def __init__(self, blend_path):
        self.blend_path = Path(blend_path)
        self.name = self.blend_path.stem
        self.triangle_budget = 30000
        self.usual_faces, self.spare_face_budget = 3, 2500
        self.small_part = 700
        self.face_share = 2.2
        self.face_parts = ("Skin", "Eyes", "Head", "Hair")
        self.largest_texture = 512

    def export(self):
        bpy.ops.wm.open_mainfile(filepath=str(self.blend_path))
        rig = bpy.data.objects[self.name]
        meshes = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(f"{self.name}_")]
        before = sum(map(self.count, meshes))
        faces = sum(obj.name.startswith(f"{self.name}_Head.") for obj in meshes)
        self.triangle_budget += self.spare_face_budget * max(0, faces - self.usual_faces)
        ratio = self.find_ratio(meshes)
        for mesh in meshes:
            self.reduce(mesh, min(1.0, ratio * self.importance(mesh)))
        self.shrink_textures()
        bpy.ops.object.select_all(action="DESELECT")
        for obj in (rig, *meshes):
            obj.hide_set(False)
            obj.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=str(self.blend_path.with_name(f"{self.name}.low.glb")), export_format="GLB", use_selection=True, export_yup=True, export_tangents=True,
            export_vertex_color="ACTIVE", export_animations=True, export_animation_mode="ACTIONS", export_frame_range=False,
        )
        print(f"LOW {self.name} triangles {before} -> {sum(map(self.count, meshes))}")

    def count(self, mesh):
        return sum(len(polygon.vertices) - 2 for polygon in mesh.data.polygons)

    def importance(self, mesh):
        part = mesh.name.removeprefix(f"{self.name}_")
        return self.face_share if part.startswith(self.face_parts) else 1.0

    def find_ratio(self, meshes):
        sizes = [(self.count(mesh), self.importance(mesh)) for mesh in meshes]
        low, high = 0.0, 1.0
        for _ in range(30):
            middle = (low + high) / 2
            total = sum(size if size < self.small_part else size * min(1.0, middle * weight) for size, weight in sizes)
            low, high = (middle, high) if total < self.triangle_budget else (low, middle)
        return low

    def reduce(self, mesh, ratio):
        if self.count(mesh) < self.small_part or ratio >= 1.0:
            return
        modifier = mesh.modifiers.new("Reduce", "DECIMATE")
        modifier.ratio = ratio
        bpy.context.view_layer.objects.active = mesh
        mesh.modifiers.move(len(mesh.modifiers) - 1, 0)
        bpy.ops.object.modifier_apply(modifier=modifier.name)

    def shrink_textures(self):
        for image in bpy.data.images:
            largest = max(image.size)
            if largest > self.largest_texture:
                scale = self.largest_texture / largest
                image.scale(round(image.size[0] * scale), round(image.size[1] * scale))


if __name__ == "__main__":
    try:
        for path in sys.argv[sys.argv.index("--") + 1:]:
            LowDetailExporter(path).export()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
