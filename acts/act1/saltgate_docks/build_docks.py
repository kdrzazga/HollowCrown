import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hoist import Hoist
from houses import street_houses
from meals import Meal
from textures import DockMaterials


class Part:
    def __init__(self, name, materials):
        self.name = name
        self.materials = materials
        self.slots = []
        self.vertices = []
        self.faces = []
        self.face_slots = []
        self.smooth_faces = []
        self.tile = 2.0

    def solid(self, vertices, faces, material, smooth=False):
        if material not in self.slots:
            self.slots.append(material)
        first = len(self.vertices)
        self.vertices += [Vector(vertex) for vertex in vertices]
        self.faces += [tuple(first + index for index in face) for face in faces]
        self.face_slots += [self.slots.index(material)] * len(faces)
        self.smooth_faces += [smooth] * len(faces)

    def box(self, x, y, z, material):
        corners = [(x[i], y[j], z[k]) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
        self.solid(corners, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], material)

    def block(self, center, size, material):
        x, y, floor = center
        width, depth, height = size
        self.box((x - width / 2, x + width / 2), (y - depth / 2, y + depth / 2), (floor, floor + height), material)

    def tube(self, path, radius, sides, material, closed=False, smooth=False):
        points = [Vector(point) for point in path]
        count = len(points)
        corners = []
        for index, point in enumerate(points):
            before = points[index - 1] if index or closed else point
            after = points[(index + 1) % count] if index < count - 1 or closed else point
            along = (after - before).normalized()
            first = along.cross(Vector((0.13, 0.97, 0.21))).normalized()
            second = along.cross(first)
            corners += [point + (first * math.cos(angle) + second * math.sin(angle)) * radius for angle in (2 * math.pi * side / sides for side in range(sides))]
        links = range(count if closed else count - 1)
        faces = [(link * sides + side, link * sides + (side + 1) % sides, (link + 1) % count * sides + (side + 1) % sides, (link + 1) % count * sides + side) for link in links for side in range(sides)]
        if not closed:
            faces += [tuple(reversed(range(sides))), tuple((count - 1) * sides + side for side in range(sides))]
        self.solid(corners, faces, material, smooth)

    def stairs(self, start, direction, side, count, run, rise, bottom, material):
        for step in range(count):
            near, far = start[0] + direction * step * run, start[0] + direction * (step + 1) * run
            top = start[1] + (step + 1) * rise
            self.box(tuple(sorted((near, far))), side, (bottom, top), material)

    def gable_roof(self, x, y, eaves, ridge, material, end_material):
        middle, thick, over = (y[0] + y[1]) / 2, 0.25, 0.45
        slope = (ridge - eaves) / (middle - y[0])
        for edge, sign in ((y[0] - over, 1), (y[1] + over, -1)):
            low = eaves - over * slope
            profile = [(edge, low), (middle, ridge), (middle, ridge + thick), (edge, low + thick)]
            corners = [(along, *point) for along in (x[0] - over, x[1] + over) for point in profile]
            faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            self.solid(corners, faces if sign > 0 else [face[::-1] for face in faces], material)
        for start, end in ((x[0], x[0] + 0.4), (x[1] - 0.4, x[1])):
            corners = [(along, *point) for along in (start, end) for point in ((y[0], eaves), (y[1], eaves), (middle, ridge))]
            self.solid(corners, [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], end_material)

    def create(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.vertices, [], self.faces)
        for slot in self.slots:
            mesh.materials.append(self.materials[slot])
        layer = mesh.uv_layers.new(name="UVMap")
        for polygon, slot, smooth in zip(mesh.polygons, self.face_slots, self.smooth_faces):
            polygon.material_index = slot
            polygon.use_smooth = smooth
            facing = max(range(3), key=lambda axis: abs(polygon.normal[axis]))
            axes = [axis for axis in range(3) if axis != facing]
            for loop in polygon.loop_indices:
                place = mesh.vertices[mesh.loops[loop].vertex_index].co
                layer.data[loop].uv = place[axes[0]] / self.tile, place[axes[1]] / self.tile
        item = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(item)


class SaltgateDocksBuilder:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.folder = Path(__file__).resolve().parent
        self.materials = DockMaterials()
        self.parts = []
        self.water_level = -1.5
        self.seabed = -3.0
        self.jetty = -1.1
        self.lever = 48.1, 7.8, 1.25
        self.nail = 47.35, 8.0, 1.58
        self.hoist = Hoist(self.part, self.marker)
        self.houses = street_houses()
        self.crossbow_house = 1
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

    def build(self):
        self.build_quay()
        self.build_pier()
        self.build_water_route()
        self.build_yard()
        self.build_warehouse()
        self.build_loft()
        self.build_annex()
        self.build_annex_rooms()
        self.build_cage()
        self.hoist.build()
        self.build_lever("Lever", self.lever, 0)
        self.build_lever("TrapLever", self.hoist.lever, 90)
        self.build_keys()
        self.build_cargo()
        self.build_town()
        self.build_houses()
        self.serve_food()
        self.build_boats()
        self.build_lanterns()
        self.place_markers()
        for part in self.parts:
            part.create()

    def build_quay(self):
        quay = self.part("Solid_Quay")
        for x, y in (((-34, 17), (0, 42)), ((23, 34), (0, 42)), ((17, 23), (6.4, 42))):
            quay.box(x, y, (self.seabed, 0), "cobble")
        for x in (-27, -24, -14, -10, -6, -2):
            quay.block((x, 0.45, 0), (0.35, 0.35, 0.65), "iron")

    def build_pier(self):
        pier = self.part("Solid_Pier")
        pier.box((-21, -18), (-18, 0), (-0.25, 0), "planks")
        for y in (-17.8, -13.5, -9, -4.5):
            for x in (-21.1, -17.9):
                pier.block((x, y, self.seabed), (0.3, 0.3, 3.7), "planks")

    def build_water_route(self):
        route = self.part("Solid_WaterRoute")
        route.box((-1.5, 0), (-2, 0), (self.seabed, 0), "stone")
        route.stairs((3.0, self.jetty - 0.1833), -1, (-2, 0), 6, 0.5, 0.1833, self.seabed, "stone")
        route.box((3, 40), (-2, 0), (self.jetty - 0.2, self.jetty), "planks")
        route.stairs((40, self.jetty), 1, (-2, 0), 6, 0.5, 0.1833, self.seabed, "stone")
        route.box((43, 45.4), (-2, 0), (self.seabed, 0), "stone")
        for x in range(4, 40, 5):
            route.block((x, -2.1, self.seabed), (0.25, 0.25, 2.6), "planks")
        route.box((17, 23), (0, 6.4), (self.seabed, self.jetty), "stone")
        for step in range(6):
            route.box((17, 23), (4.2 + step * 0.3667, 6.4), (self.jetty, self.jetty + (step + 1) * 0.1833), "stone")

    def build_yard(self):
        yard = self.part("Solid_Yard")
        for x, y in (((-14, 6), (4.5, 4.9)), ((-14, 6.4), (26, 26.4)), ((6, 6.4), (20, 26)), ((-14, -13.6), (4.9, 10)), ((-14, -13.6), (14, 26))):
            yard.box(x, y, (0, 2.6), "stone")
        for y in (9.8, 14.2):
            yard.block((-13.8, y, 0), (0.7, 0.7, 3.2), "stone")

    def build_warehouse(self):
        house = self.part("Solid_Warehouse")
        top = 6.0
        for x in ((6, 17), (23, 30)):
            house.box(x, (0, 0.4), (0, top), "brick")
        for x in ((17, 19), (21, 23)):
            house.box(x, (0, 0.4), (self.jetty, top), "brick")
        house.box((19, 21), (0, 0.4), (0.15, top), "brick")
        for y, bottom in (((0.4, 8.2), 0), ((8.2, 9.7), 2.5), ((9.7, 20), 0)):
            house.box((29.6, 30), y, (bottom, top), "brick")
        for x, bottom in (((6, 24), 0), ((24, 25.3), 2.3), ((25.3, 30), 0)):
            house.box(x, (19.6, 20), (bottom, top), "brick")
        for y, bottom in (((0.4, 9), 0), ((9, 13), 3.6), ((13, 19.6), 0)):
            house.box((6, 6.4), y, (bottom, top), "brick")
        for y in ((8.88, 9.0), (13.0, 13.12)):
            house.box((4.1, 6), y, (0.05, 3.5), "planks")
        for x in (12, 18, 24):
            house.block((x, 7.2, 0), (0.35, 0.35, top), "planks")
            house.block((x, 14.8, 0), (0.35, 0.35, top), "planks")
        cover = self.part("Decor_WarehouseRoof")
        cover.gable_roof((6, 30), (0, 20), top, 9.6, "roof", "brick")
        for x in (12, 18, 24):
            cover.box((x - 0.15, x + 0.15), (0.4, 19.6), (top - 0.3, top), "planks")
        for x in (19.3, 19.65, 20.0, 20.35, 20.7):
            cover.box((x - 0.03, x + 0.03), (-0.08, -0.02), (0.16, 1.5), "iron")

    def build_loft(self):
        loft = self.part("Solid_Loft")
        floor = 3.2
        loft.box((6.4, 29.6), (14.6, 19.6), (floor - 0.2, floor), "planks")
        loft.stairs((8.0, 0), 1, (13.2, 14.5), 16, 0.36, floor / 16, 0, "planks")
        loft.box((13.76, 15.2), (13.2, 14.6), (floor - 0.2, floor), "planks")
        for x in ((6.4, 13.76), (15.2, 29.6)):
            for height in (0.45, 0.95):
                loft.box(x, (14.6, 14.68), (floor + height, floor + height + 0.1), "planks")
        for height in (0.45, 0.95):
            loft.box((15.12, 15.2), (13.2, 14.6), (floor + height, floor + height + 0.1), "planks")
            loft.box((13.76, 15.2), (13.2, 13.28), (floor + height, floor + height + 0.1), "planks")
        for x in (6.5, 9, 11.4, 13.7, 15.16, 17.4, 19.8, 22.2, 24.6, 27, 29.5):
            loft.block((x, 14.64, floor), (0.1, 0.1, 1.1), "planks")
        for y, bottom in (((14.68, 16.5), 0), ((16.5, 17.7), 2.2), ((17.7, 19.6), 0)):
            loft.box((22, 22.15), y, (floor + bottom, 6.0), "planks")
        loft.block((26.5, 18.6, floor), (1.8, 0.8, 0.8), "crate")

    def build_annex(self):
        annex = self.part("Solid_Annex")
        top = 4.0
        annex.box((34, 54), (0, 20), (self.seabed, 0), "cobble")
        for x, bottom in (((30, 43.3), 0), ((43.3, 44.5), 1.3), ((44.5, 54), 0)):
            annex.box(x, (0, 0.4), (bottom, top), "brick")
        annex.box((30, 54), (19.6, 20), (0, top), "brick")
        annex.box((53.6, 54), (0.4, 19.6), (0, top), "brick")
        for x, bottom in (((30, 38), 0), ((38, 39.3), 2.3), ((39.3, 53.6), 0)):
            annex.box(x, (12, 12.2), (bottom, top), "plaster")
        for x, bottom in (((30, 42), 0), ((42, 43.3), 2.3), ((43.3, 53.6), 0)):
            annex.box(x, (7.8, 8), (bottom, top), "plaster")
        cover = self.part("Decor_AnnexRoof")
        cover.box((30, 53.6), (0.4, 19.6), (3.4, 3.55), "planks")
        cover.gable_roof((30.5, 54), (0, 20), top, 5.9, "roof", "brick")
        for x in range(32, 54, 3):
            cover.box((x - 0.1, x + 0.1), (0.4, 19.6), (3.2, 3.4), "planks")

    def build_annex_rooms(self):
        rooms = self.part("Solid_AnnexRooms")
        for y in (19.2, 12.6):
            for x in (33.0, 36.2, 43.0, 46.2) if y > 15 else (43.0, 46.2):
                for height in (0.5, 1.2, 1.9):
                    rooms.box((x - 1.5, x + 1.5), (y - 0.35, y + 0.35), (height, height + 0.06), "planks")
                for end in (-1.45, 1.45):
                    rooms.block((x + end, y, 0), (0.1, 0.7, 2.1), "planks")
        for x, y, floor, size in ((32.0, 14.0, 0, 1.3), (33.4, 13.9, 0, 1.2), (32.6, 13.9, 1.3, 1.0), (50.5, 17.8, 0, 1.4), (52.0, 17.9, 0, 1.2), (51.2, 17.8, 1.4, 1.1), (51.8, 14.0, 0, 1.3), (35.2, 16.6, 0, 1.1)):
            rooms.block((x, y, floor), (size, size, size), "crate")
        for x in (32.0, 34.6, 37.2, 46.8, 49.4):
            rooms.box((x - 0.5, x + 0.5), (0.5, 2.6), (0.35, 0.50), "planks")
            rooms.box((x - 0.45, x + 0.45), (0.55, 2.5), (0.50, 0.62), "plaster")
            for y in (0.55, 2.55):
                rooms.block((x, y, 0), (1.0, 0.1, 0.8), "planks")
        rooms.box((38.8, 41.2), (3.5, 4.6), (0.72, 0.80), "planks")
        for x in (39.0, 41.0):
            rooms.block((x, 4.05, 0), (0.12, 0.9, 0.72), "planks")
        for y in (2.9, 5.2):
            rooms.box((38.9, 41.1), (y - 0.15, y + 0.15), (0.38, 0.45), "planks")
            for x in (39.1, 40.9):
                rooms.block((x, y, 0), (0.1, 0.28, 0.38), "planks")
        for x, y in ((31.0, 7.0), (51.5, 6.6), (52.6, 6.7)):
            rooms.block((x, y, 0), (0.9, 0.9, 0.9), "crate")

    def build_cage(self):
        bars = self.part("Solid_AnnexBars")
        gap = 0.16
        for step in range(25):
            y = 8 + gap / 2 + step * gap
            if y < 12:
                bars.block((48, y, 0), (0.045, 0.045, 3.4), "steel")
        for height in (0.12, 1.7, 3.2):
            bars.box((47.96, 48.04), (8, 12), (height, height + 0.07), "steel")
        cage = self.part("Solid_AnnexCage")
        cage.box((51.8, 53.6), (10.6, 12), (0, 0.06), "straw")
        cage.block((52.6, 8.5, 0), (0.6, 0.5, 0.18), "planks")

    def build_lever(self, name, place, heading):
        x, y, height = place
        turn = math.radians(heading)
        outward, aside = (math.sin(turn), -math.cos(turn)), (math.cos(turn), math.sin(turn))

        def box(part, across, out, high, material):
            corners = [(x + aside[0] * a + outward[0] * o, y + aside[1] * a + outward[1] * o) for a, o in zip(across, out)]
            part.box(tuple(sorted(corner[0] for corner in corners)), tuple(sorted(corner[1] for corner in corners)), (height + high[0], height + high[1]), material)

        plate = self.part(f"Decor_{name}Plate")
        box(plate, (-0.16, 0.16), (0, 0.04), (-0.32, 0.32), "iron")
        for side in (-0.07, 0.07):
            box(plate, (side - 0.02, side + 0.02), (0.04, 0.12), (-0.08, 0.08), "steel")
        handle = self.part(f"Decor_{name}Handle")
        box(handle, (-0.022, 0.022), (0.06, 0.50), (-0.022, 0.022), "steel")
        box(handle, (-0.045, 0.045), (0.50, 0.62), (-0.045, 0.045), "planks")
        self.marker(name, place, heading)

    def build_keys(self):
        x, wall, height = self.nail
        nail = self.part("Decor_Nail")
        nail.tube(((x, wall - 0.01, height - 0.006), (x, wall + 0.075, height + 0.004)), 0.006, 8, "iron")
        nail.tube(((x, wall + 0.073, height + 0.004), (x, wall + 0.081, height + 0.005)), 0.015, 10, "iron")
        keys = self.part("Decor_Keys")
        radius, depth = 0.062, wall + 0.040
        middle = height - radius + 0.002
        keys.tube(self.circle((x, depth, middle), radius, 28), 0.005, 8, "steel", closed=True)
        for tilt, shift, length in ((-26, -0.014, 0.15), (2, 0.0, 0.18), (27, 0.014, 0.14)):
            angle = math.radians(tilt)
            hook = Vector((x + radius * math.sin(angle), depth + shift, middle - radius * math.cos(angle)))
            self.hang_key(keys, hook, angle * 0.75, length)

    @staticmethod
    def circle(center, radius, count):
        x, y, z = center
        return [(x + radius * math.cos(angle), y, z + radius * math.sin(angle)) for angle in (2 * math.pi * step / count for step in range(count))]

    def hang_key(self, keys, hook, angle, length):
        down = Vector((math.sin(angle), 0, -math.cos(angle)))
        aside = Vector((down.z, 0, -down.x))
        bow = hook + down * 0.016
        keys.tube(self.circle(bow, 0.022, 18), 0.0055, 8, "brass", closed=True)
        keys.tube((bow + down * 0.022, bow + down * length), 0.0062, 10, "brass")
        for distance, reach in ((length - 0.008, 0.036), (length - 0.028, 0.026)):
            tooth = bow + down * distance
            keys.tube((tooth, tooth + aside * reach), 0.0065, 6, "brass")

    def build_cargo(self):
        cargo = self.part("Solid_Cargo")
        stacks = (
            (9.0, 3.0, 0, 1.3), (10.4, 3.1, 0, 1.2), (9.6, 3.0, 1.3, 1.1), (9.1, 6.2, 0, 1.2), (13.5, 10.2, 0, 1.3), (14.9, 10.3, 0, 1.2), (14.0, 10.2, 1.3, 1.1),
            (13.6, 4.2, 0, 1.2), (19.2, 11.2, 0, 1.3), (20.6, 11.0, 0, 1.1), (25.6, 4.0, 0, 1.3), (27.0, 4.2, 0, 1.2), (26.2, 4.1, 1.3, 1.1), (18.6, 17.6, 0, 1.2), (9.0, 17.8, 0, 1.3),
            (-10.5, 7.0, 0, 1.3), (-9.0, 7.1, 0, 1.2), (-9.8, 7.0, 1.3, 1.1), (-4.0, 18.0, 0, 1.3), (-2.6, 18.2, 0, 1.2), (-11.5, 22.5, 0, 1.4), (1.8, 23.8, 0, 1.3), (3.2, 23.9, 0, 1.2),
            (-25.5, 3.2, 0, 1.2), (-25.4, 4.6, 0, 1.3), (-8.0, 2.8, 0, 1.2), (31.6, 21.0, 0, 1.3), (12.0, 21.0, 0, 1.2), (17.5, 33.0, 0, 1.4),
        )
        for x, y, floor, size in stacks:
            cargo.block((x, y, floor), (size, size, size), "crate")
        for x, y, floor in ((25.4, 10.8, 0), (26.7, 10.8, 0), (25.4, 12.2, 0), (26.7, 12.2, 0), (26.0, 11.4, 1.0), (27.9, 11.6, 0)):
            cargo.block((x, y, floor), (1.1, 1.1, 1.0), "mercy")
        cargo.box((-6.5, -3.3), (12.4, 14.2), (0.6, 0.8), "planks")
        for x in (-5.9, -3.9):
            for y in (12.3, 14.3):
                cargo.block((x, y, 0), (0.9, 0.12, 0.9), "planks")

    def build_town(self):
        houses, details = self.part("Solid_Town"), self.part("Decor_Town")
        houses.box((-34, -26), (34, 42), (0, 6.0), "plaster")
        details.gable_roof((-34, -26), (34, 42), 6.0, 9.2, "roof", "plaster")
        for house in self.houses:
            house.build_shell(houses)
            house.build_front(details)
            (left, front, _), (right, back, _) = house.point(-house.width / 2, 0), house.point(house.width / 2, house.depth)
            rise = 3.2 if house.side == "north" else 2.6
            details.gable_roof(tuple(sorted((left, right))), tuple(sorted((front, back))), house.height, house.height + rise, "roof", "plaster")
        houses.box((33, 34), (20, 34), (0, 5), "stone")

    def build_houses(self):
        for house in self.houses:
            house.build_door(self.part(f"Solid_Door_{house.number}"))
            room = self.part(f"Solid_Room_{house.number}")
            house.build_room(room)
            self.marker(f"Door_{house.number}", house.point(0, 0), house.facing)
            self.marker(f"HouseLight_{house.number}", house.lamp())
            if house.mauled:
                house.build_blood(room)
                self.marker(f"HouseDog_{house.number}", house.dog_post(), house.facing)
            name, posts = ("DeadRebel", house.fallen_posts()) if house.mauled else ("HouseRebel", house.guard_posts())
            for index, place in enumerate(posts, 1):
                self.marker(f"{name}_{house.number}_{index}", place, house.facing)
            for kind, place in house.servings():
                self.serve(kind, place, house.number)
            if house.number == self.crossbow_house:
                aside, deep = house.table
                self.marker("Crossbow", house.point(aside - 0.22, deep, house.table_top), house.facing)

    def serve(self, kind, place, house=0):
        self.meals += 1
        name = f"Food_{kind}_{house}_{self.meals}"
        Meal(self.part(f"Decor_{name}"), place).serve(kind)
        self.marker(name, place)

    def serve_food(self):
        for kind, place in (
            ("bread", (-5.9, 13.0, 0.8)), ("sausage", (-4.0, 13.5, 0.8)),
            ("chicken", (39.4, 4.0, 0.8)), ("bread", (40.2, 4.2, 0.8)), ("sausage", (40.8, 3.9, 0.8)),
        ):
            self.serve(kind, place)

    def build_boats(self):
        boats = self.part("Decor_Boats")
        self.hull(boats, (-16.6, -15.2), 1.7, 4.2, -0.9, 0.8)
        self.hull(boats, (-6.5, -13.0), 5.4, 19.0, 1.4, 3.4)
        boats.block((-6.5, -12.0, 0.6), (0.35, 0.35, 12), "planks")
        boats.box((-9.5, -3.5), (-12.1, -11.9), (8.4, 8.6), "planks")
        self.part("Decor_Water").box((-130, 130), (-160, 0), (self.water_level - 0.1, self.water_level), "water")

    def hull(self, part, center, width, length, rim, depth):
        x, y = center
        outline = ((0, -0.5), (0.42, -0.30), (0.5, 0.05), (0.40, 0.46), (-0.40, 0.46), (-0.5, 0.05), (-0.42, -0.30))
        deck = rim - min(0.4, depth / 3)
        rings = [[(x + across * width * narrow, y + along * length * narrow, height) for across, along in outline] for narrow, height in ((0.72, rim - depth), (1.0, rim), (0.90, rim), (0.88, deck))]
        count = len(outline)
        faces = [(ring * count + i, ring * count + (i + 1) % count, (ring + 1) * count + (i + 1) % count, (ring + 1) * count + i) for ring in range(3) for i in range(count)]
        part.solid([point for ring in rings for point in ring], [*faces, tuple(range(3 * count, 4 * count))], "planks")

    def build_lanterns(self):
        posts, lamps = self.part("Solid_LanternPosts"), self.part("Decor_Lanterns")
        for name, x, y in (("Pier", -16.8, 1.2), ("Gate", -14.6, 9.2), ("SideDoor", 23.2, 20.9), ("Street", -22.0, 24.0), ("BunkroomGate", 45.1, -1.75)):
            posts.block((x, y, 0), (0.16, 0.16, 2.6), "iron")
            lamps.block((x, y, 2.6), (0.26, 0.26, 0.36), "flame")
            lamps.block((x, y, 2.96), (0.34, 0.34, 0.06), "iron")
        lamps.block((18, 9.5, 3.9), (0.3, 0.3, 0.4), "flame")
        lamps.block((18, 9.5, 4.3), (0.04, 0.04, 1.7), "iron")
        for x, y in ((35.5, 10), (45.5, 10), (40, 16), (40, 4)):
            lamps.block((x, y, 2.75), (0.24, 0.24, 0.32), "flame")
            lamps.block((x, y, 3.07), (0.04, 0.04, 0.33), "iron")
        for name, place in (("Pier", (-16.8, 1.2, 2.9)), ("Gate", (-14.6, 9.2, 2.9)), ("SideDoor", (23.2, 20.9, 2.9)), ("Warehouse", (18, 9.5, 3.7)), ("CorridorNear", (35.5, 10, 2.7)), ("CorridorFar", (45.5, 10, 2.7)), ("Storeroom", (40, 16, 2.6)), ("Bunkroom", (40, 4, 2.6)), ("BunkroomGate", (45.1, -1.75, 2.9))):
            self.marker(f"Light_{name}", place)

    def place_markers(self):
        self.marker("Start_Player", (-19.5, -16.0, 0))
        for index, (place, heading) in enumerate((((2.5, 11.0, 0), 90), ((11.5, 8.0, 0), 180), ((22.0, 8.6, 0), 60), ((17.5, 16.5, 3.2), 180), ((-6.0, 21.0, 0), 200)), 1):
            self.marker(f"Rebel_{index}", place, heading)
        for index, (x, y, heading) in enumerate(((33.0, 11.2, 95), (34.8, 8.8, 80), (36.8, 11.1, 100), (40.6, 11.2, 70), (41.2, 8.8, 110), (44.6, 8.9, 85), (46.4, 11.0, 100), (38.6, 8.7, 90), (43.0, 11.1, 80)), 1):
            self.marker(f"CorridorRebel_{index}", (x, y, 0), heading)
        for index, (x, y, heading) in enumerate(((49.4, 9.0, 95), (50.4, 10.2, 80), (49.3, 11.2, 100), (51.6, 9.0, 100)), 1):
            self.marker(f"Dog_{index}", (x, y, 0), heading)
        self.marker("StreetRebel_1", (0.0, 30.0, 0), 90)
        self.marker("StreetRebel_2", (-12.8, 27.3, 0), 100)
        self.marker("KeyRing", (self.nail[0], self.nail[1] + 0.040, self.nail[2] - 0.060))
        self.marker("Keys", (self.nail[0], self.nail[1] + 0.15, self.nail[2] - 0.12))
        ways = (
            (31.0, 9.0, 0), (34.0, 10.0, 0), (38.65, 10.0, 0), (42.65, 10.0, 0), (46.5, 10.0, 0), (50.0, 10.0, 0), (38.65, 13.2, 0), (38.65, 15.8, 0), (44.5, 15.8, 0), (49.0, 15.0, 0), (38.65, 17.7, 0), (33.5, 17.8, 0),
            (42.65, 6.6, 0), (36.0, 6.4, 0), (33.0, 5.0, 0), (43.9, 3.4, 0), (48.0, 5.4, 0), (51.8, 3.0, 0), (28.6, 8.95, 0), (23.0, 8.95, 0), (16.0, 8.5, 0), (11.5, 8.3, 0), (8.0, 11.0, 0), (11.5, 12.2, 0),
            (16.5, 12.6, 0), (22.0, 13.4, 0), (24.65, 18.4, 0), (24.65, 21.6, 0), (20.0, 2.9, -1.1), (20.0, 7.4, 0), (7.1, 13.85, 0), (14.5, 13.9, 3.2), (14.5, 16.4, 3.2), (21.0, 17.1, 3.2), (24.5, 17.1, 3.2),
            (3.0, 11.0, 0), (-2.0, 10.5, 0), (-8.0, 11.0, 0), (-17.0, 12.0, 0), (-19.5, 3.0, 0), (-9.5, 1.4, 0), (-0.75, 3.0, 0), (-0.75, -1.0, 0), (5.0, -1.0, self.jetty), (15.0, -1.0, self.jetty), (26.0, -1.0, self.jetty), (38.0, -1.0, self.jetty), (43.9, -1.0, 0), (-17.0, 20.0, 0), (-17.0, 28.5, 0), (-7.0, 29.0, 0), (3.0, 29.0, 0), (14.0, 29.0, 0), (24.6, 29.0, 0), (-26.8, 8.0, 0), (-24.0, 14.0, 0), (-24.0, 26.0, 0), (30.5, 29.0, 0),
            *(way for house in self.houses for way in house.ways()),
        )
        for index, place in enumerate(ways, 1):
            self.marker(f"Way_{index}", place)
        self.marker("Fisherwoman", (-19.5, -16.4, 0), 0)
        self.marker("DockGuard", (21.5, 22.0, 0), 0)
        for name, place, size in (("Alley", (31.0, 27, 1.5), (4, 13, 3)), ("LoadingBay", (20, 3.2, 0), (6, 6, 2.4)), ("UnderLoft", (10, 17.2, 1.5), (7, 4.8, 3)), ("Jetty", (14, -1, 0), (20, 2, 2.4))):
            self.marker(f"Dark_{name}", place, size=size)

    def save(self):
        bpy.ops.wm.save_as_mainfile(filepath=str(self.folder / "SaltgateDocks.blend"), compress=True)
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.export_scene.gltf(filepath=str(self.folder / "SaltgateDocks.glb"), export_format="GLB", use_selection=True, export_yup=True, export_tangents=True, export_animations=False)
        print("DOCKS", len(self.parts), "parts", sum(len(part.faces) for part in self.parts), "faces")


if __name__ == "__main__":
    builder = SaltgateDocksBuilder()
    builder.build()
    builder.save()
