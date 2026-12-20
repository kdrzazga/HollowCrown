import json
from pathlib import Path

import bmesh
import bpy
import numpy as np

from common.modelling.clubplay import ClubInFist, ClubRaised, club_guard, club_moves
from common.modelling.crossbowplay import crossbow_motions
from common.modelling.fallplay import fall_motions
from common.modelling.knifeplay import DrawDagger, KnifeHold, knife_guard, knife_moves
from common.modelling.motions import Idle, Run, Walk
from common.modelling.sculpting import MaterialLibrary, MeshBuilder
from common.modelling.skeleton import HumanoidSkeleton
from common.modelling.swordplay import Armed, DrawSword, Guard, SheatheSword, Stance, SwordHold, fight_moves
from common.modelling.weapons import Bolt, Club, Crossbow, ThrowingKnife


class OcclusionBaker:
    def __init__(self):
        self.samples = 48
        self.distance = 0.12
        self.default_floor = 0.22
        self.floors = {"Skin": 0.55, "Head": 0.55, "Eyes": 1.0, "Emblem": 1.0}

    def bake(self, meshes, hidden=()):
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = self.samples
        scene.world = scene.world or bpy.data.worlds.new("World")
        scene.world.light_settings.distance = self.distance
        scene.render.bake.target = "VERTEX_COLORS"
        for obj in hidden:
            obj.hide_render = True
        bpy.ops.object.select_all(action="DESELECT")
        for mesh in meshes:
            colours = mesh.data.color_attributes
            colours.active_color = colours.new("Occlusion", "FLOAT_COLOR", "POINT")
            colours.render_color_index = 0
            mesh.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.bake(type="AO")
        for obj in hidden:
            obj.hide_render = False
        for mesh in meshes:
            self.tone(mesh)

    def tone(self, mesh):
        data = mesh.data.color_attributes["Occlusion"].data
        values = np.empty(len(data) * 4, np.float32)
        data.foreach_get("color", values)
        values = values.reshape(-1, 4)
        floor = next((value for key, value in self.floors.items() if key in mesh.name), self.default_floor)
        values[:, :3] = floor + (1 - floor) * np.clip(values[:, :1] * 1.15, 0, 1)
        values[:, 3] = 1
        data.foreach_set("color", values.ravel())


class HumanoidBuilder:
    def __init__(self, name, output_dir):
        self.name = name
        self.output_dir = Path(output_dir)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.materials = self.create_materials()
        self.mesh = MeshBuilder(self.materials)
        self.skeleton = self.create_skeleton()
        self.cape = None
        self.followers = []
        self.separate_groups = ()
        self.meshes = []
        self.motions = []

    def create_materials(self):
        return MaterialLibrary(self.output_dir / "textures")

    def create_skeleton(self):
        return HumanoidSkeleton(self.name)

    def bake_passes(self):
        return [(self.meshes, ())]

    def part(self, name):
        return next(mesh for mesh in self.meshes if mesh.name == f"{self.name}_{name}")

    def swappable_passes(self, faces, headgear):
        heads = {face: [self.part(f"Head.{face}"), self.part(f"Hair.{face}")] for face in faces}
        fitted = {self.part(name): name.split(".")[1] for name in headgear if "." in name}
        headgear = [self.part(name) for name in headgear if "." not in name]
        swappable = [*headgear, *fitted, *(mesh for pair in heads.values() for mesh in pair)]
        body = [mesh for mesh in self.meshes if mesh not in swappable]
        first, *others = heads.values()
        spare = [mesh for pair in others for mesh in pair]
        passes = [(body, [*headgear, *fitted, *spare]), (headgear, [first[1], *fitted, *spare])]
        for cover, face in fitted.items():
            passes.append(([cover], [mesh for mesh in swappable if mesh not in (cover, heads[face][0])]))
        for face, hair in heads.values():
            passes += [([face], [mesh for mesh in swappable if mesh is not face]), ([hair], [mesh for mesh in swappable if mesh not in (face, hair)])]
        return passes

    def lone_passes(self, companions):
        swappable = {self.part(name): [self.part(other) for other in others] for name, others in companions.items()}
        passes = [([mesh for mesh in self.meshes if mesh not in swappable], list(swappable))]
        for mesh, shown in swappable.items():
            passes.append(([mesh], [other for other in swappable if other is not mesh and other not in shown]))
        return passes

    def weather(self):
        return

    def sculpt(self):
        raise NotImplementedError

    def create_motions(self):
        return [Idle(), Walk(), Run()]

    def create_falls(self):
        guard = self.fighting_guard()
        return fall_motions(guard, self.held_length()) if guard else []

    def fighting_guard(self):
        return next((motion for motion in self.motions if motion.name == "idle_armed"), None)

    def held_length(self):
        return 0.0

    def build(self):
        self.sculpt()
        self.skeleton.create()
        self.meshes = self.assemble(self.mesh.parts, self.name)
        for meshes, hidden in self.bake_passes():
            OcclusionBaker().bake(meshes, hidden)
        self.weather()
        self.motions = self.create_motions()
        self.motions += self.create_falls()
        for motion in self.motions:
            self.record(motion)
        self.skeleton.armature.animation_data.action = None
        self.reset_pose()
        self.report()
        self.save()

    def assemble(self, parts, prefix, skinned=True):
        groups = {}
        for obj, bones in parts:
            if skinned:
                self.skeleton.bind(obj, bones)
            key = next((group for group in self.separate_groups if obj.name.startswith(group)), obj.data.materials[0].name)
            groups.setdefault(key if skinned else "", []).append(obj)
        return [self.join(f"{prefix}_{key}" if key else prefix, objects) for key, objects in groups.items()]

    def join(self, name, objects):
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        joined = objects[0]
        bpy.context.view_layer.objects.active = joined
        if len(objects) > 1:
            bpy.ops.object.join()
        joined.name = joined.data.name = name
        edit = bmesh.new()
        edit.from_mesh(joined.data)
        bmesh.ops.triangulate(edit, faces=[f for f in edit.faces if len(f.verts) > 4])
        edit.to_mesh(joined.data)
        edit.free()
        return joined

    def record(self, motion):
        rig = self.skeleton.armature
        poses = motion.sample(self.skeleton)
        for follower in filter(None, [self.cape, *self.followers]):
            follower.apply(motion, poses)
        rig.animation_data_create()
        action = bpy.data.actions.new(motion.name)
        action.use_fake_user = True
        rig.animation_data.action = action
        previous = {}
        for frame, pose in enumerate(poses):
            for bone in rig.pose.bones:
                location, rotation, _ = pose.basis(bone.name).decompose()
                if bone.name in previous and previous[bone.name].dot(rotation) < 0:
                    rotation.negate()
                previous[bone.name] = rotation
                bone.location, bone.rotation_quaternion = location, rotation
                bone.keyframe_insert("location", frame=frame)
                bone.keyframe_insert("rotation_quaternion", frame=frame)
        print(f"MOTION {motion.name} frames={motion.frames} speed={motion.speed:.2f} reach_error_mm={max(p.reach_error for p in poses) * 1000:.1f}")

    def reset_pose(self):
        for bone in self.skeleton.armature.pose.bones:
            bone.location = (0, 0, 0)
            bone.rotation_quaternion = (1, 0, 0, 0)

    def report(self):
        triangles = sum(len(p.vertices) - 2 for mesh in self.meshes for p in mesh.data.polygons)
        print(f"CHARACTER {self.name} meshes={len(self.meshes)} triangles={triangles} bones={len(self.skeleton.bones)}")

    def save(self):
        scene = bpy.context.scene
        scene.render.fps = 30
        scene.frame_start, scene.frame_end = 0, max(m.frames for m in self.motions)
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(self.output_dir / f"{self.name}.blend"))
        self.export_glb(self.name, [self.skeleton.armature, *self.meshes], animated=True)
        details = {motion.name: motion.describe() for motion in self.motions}
        (self.output_dir / f"{self.name}.motions.json").write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")

    def export_glb(self, name, objects, animated):
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=str(self.output_dir / f"{name}.glb"), export_format="GLB", use_selection=True, export_yup=True, export_tangents=True,
            export_vertex_color="ACTIVE", export_animations=animated, export_animation_mode="ACTIONS", export_frame_range=False,
        )


class FighterBuilder(HumanoidBuilder):
    def __init__(self, name, output_dir):
        super().__init__(name, output_dir)
        self.weapon_mesh = MeshBuilder(self.materials)
        self.weapon = self.create_weapon()
        self.weapon_object = None

    def create_weapon(self):
        raise NotImplementedError

    def held_length(self):
        return self.weapon.blade_length

    def build(self):
        self.weapon.build_weapon(self.weapon_mesh)
        super().build()

    def save(self):
        self.weapon_object = self.assemble(self.weapon_mesh.parts, self.weapon.name, skinned=False)[0]
        OcclusionBaker().bake([self.weapon_object], hidden=self.meshes)
        super().save()
        self.export_glb(self.weapon.name, [self.weapon_object], animated=False)


class SwordsmanBuilder(FighterBuilder):
    def __init__(self, name, output_dir):
        super().__init__(name, output_dir)
        self.weapon.add_bones(self.skeleton)
        self.separate_groups = ("Scabbard",)
        self.girth = 0.0

    def create_motions(self):
        draw = self.create_draw()
        armed = [Guard(self.create_stance()), Armed(Walk(), SwordHold(), "walk_armed"), Armed(Run(), SwordHold(), "run_armed")]
        return [*super().create_motions(), *armed, draw, SheatheSword(draw), *self.create_fight_moves()]

    def create_draw(self):
        return DrawSword(self.weapon.blade_length, self.girth)

    def create_stance(self):
        return Stance()

    def create_fight_moves(self):
        return fight_moves()

    def build(self):
        self.weapon.build_sheath(self.mesh)
        super().build()


class KnifeFighterBuilder(SwordsmanBuilder):
    def __init__(self, name, output_dir):
        super().__init__(name, output_dir)
        self.throwing_mesh = MeshBuilder(self.materials)
        self.throwing_knife = ThrowingKnife(*self.skeleton.bones["grip.L"][:2])

    def create_motions(self):
        draw = DrawDagger(self.weapon.blade_length, self.girth)
        armed = [Guard(knife_guard()), Armed(Walk(), KnifeHold(), "walk_armed"), Armed(Run(), KnifeHold(), "run_armed")]
        return [Idle(), Walk(), Run(), *armed, draw, SheatheSword(draw), *knife_moves()]

    def save(self):
        self.throwing_knife.build_weapon(self.throwing_mesh)
        knife = self.assemble(self.throwing_mesh.parts, self.throwing_knife.name, skinned=False)[0]
        OcclusionBaker().bake([knife], hidden=self.meshes)
        self.export_glb(self.throwing_knife.name, [knife], animated=False)
        knife.hide_render = True
        super().save()


class ClubmanBuilder(FighterBuilder):
    def create_weapon(self):
        return Club(*self.skeleton.bones["grip.R"][:2])

    def held_length(self):
        return self.weapon.reach

    def create_motions(self):
        calm = [Armed(Idle(), ClubRaised(), "idle"), Armed(Walk(), ClubRaised(), "walk"), Armed(Run(), ClubInFist(), "run")]
        return [*calm, Guard(club_guard()), *club_moves()]


class CrossbowHunterBuilder(SwordsmanBuilder):
    def __init__(self, name, output_dir):
        super().__init__(name, output_dir)
        self.crossbow = self.create_crossbow()
        self.crossbow.add_bones(self.skeleton)
        self.crossbow_mesh = MeshBuilder(self.materials)
        self.bolt = Bolt(*self.skeleton.bones["grip.L"][:2])
        self.bolt_mesh = MeshBuilder(self.materials)

    def create_motions(self):
        return [*super().create_motions(), *crossbow_motions()]

    def create_crossbow(self):
        return Crossbow(handle=(-0.135, 0.236, 1.455), barrel=(-0.10, 0.02, -1.0), up=(-0.10, -1.0, 0.0))

    def save(self):
        self.crossbow.build_weapon(self.crossbow_mesh)
        self.bolt.build_weapon(self.bolt_mesh)
        groups = {name: [part for part in self.crossbow_mesh.parts if part[0].name.startswith(name)] for name in self.crossbow.part_names}
        pieces = [self.assemble(parts, f"{self.crossbow.name}_{name}", skinned=False)[0] for name, parts in groups.items()]
        for piece in pieces:
            OcclusionBaker().bake([piece], hidden=[*self.meshes, *(other for other in pieces if other is not piece)])
        bolt = self.assemble(self.bolt_mesh.parts, self.bolt.name, skinned=False)[0]
        OcclusionBaker().bake([bolt], hidden=[*self.meshes, *pieces])
        self.export_glb(self.crossbow.name, pieces, animated=False)
        self.export_glb(self.bolt.name, [bolt], animated=False)
        for piece in (*pieces, bolt):
            piece.hide_render = True
        super().save()
