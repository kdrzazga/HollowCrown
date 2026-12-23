import math
import random
import struct
import zlib
from pathlib import Path


class Tiles:
    def __init__(self):
        self.chance = random.Random(3)
        self.names = {}
        self.pictures = []
        self.first_solid = 16
        self.paint_all()

    def add(self, name, painter):
        self.names[name] = len(self.pictures)
        self.pictures.append([[painter(x, y) for x in range(8)] for y in range(16)])

    def fill_to(self, count):
        while len(self.pictures) < count:
            self.pictures.append([[0] * 8 for _ in range(16)])

    def paint_all(self):
        self.add("DARK", lambda x, y: 0)
        cobble = {(1, 2), (5, 1), (3, 6), (7, 7), (1, 10), (5, 11), (3, 14), (7, 13)}
        self.add("COBBLE", lambda x, y: 1 if (x, y) in cobble else 3 if (x, y) in {(2, 2), (6, 11)} else 0)
        plank = lambda x, y: 0 if y % 4 == 3 or (x == (y // 4 * 3) % 8 and y % 4 != 3) else 2
        self.add("PLANK", plank)
        self.add("ROOMFLOOR", lambda x, y: 2 if (x + y // 2) % 4 == 0 and y % 2 == 0 else 0)
        body = lambda x, y: 1 if (x - 3.5) ** 2 / 5 + (y - 9) ** 2 / 30 < 1 else 2 if (x - 3.5) ** 2 / 3 + (y - 2.5) ** 2 / 5 < 1 else 0
        self.add("CORPSE", body)
        self.add("DOOR_OPEN", lambda x, y: 2 if y in (0, 15) and x % 2 or x in (0, 7) and y % 4 == 0 else 0)
        self.add("TRAP", lambda x, y: 1 if x in (0, 7) and y % 3 == 0 or y in (0, 15) and x % 2 == 0 else plank(x, y))
        self.add("HOLE", lambda x, y: 3 if y == 0 and x % 2 == 0 else 0)
        self.add("BREAD", lambda x, y: 2 if (x - 3.5) ** 2 / 9 + (y - 8) ** 2 / 16 < 1 and not (y == 6 and x in (2, 4)) else 0)
        self.add("SAUSAGE", lambda x, y: 2 if abs(y - 8 - round(2 * math.sin(x * 0.9))) < 2 and 0 < x < 7 else 0)
        self.add("CHICKEN", lambda x, y: 2 if (x - 3) ** 2 / 7 + (y - 7) ** 2 / 14 < 1 else 1 if x in (5, 6, 7) and y - 10 == x - 5 or (x, y) in {(6, 13), (7, 11)} else 0)
        self.add("KEYS", lambda x, y: 1 if 3 <= (x - 3) ** 2 + ((y - 4) / 2) ** 2 <= 6 or x == 3 and 7 < y < 14 or y in (11, 13) and x in (4, 5) else 0)
        self.fill_to(self.first_solid)
        self.add("WATER", lambda x, y: 0 if (y % 8 == 2 and x in (1, 2, 3)) or (y % 8 == 3 and x in (4, 5)) or (y % 8 == 6 and x in (6, 7, 0)) else 3)
        brick = lambda x, y: y % 4 == 3 or x == (1 if (y // 4) % 2 else 5)
        self.add("WALL_STONE", lambda x, y: 0 if y % 8 == 7 or x == (1 if (y // 8) % 2 else 5) else 1)
        self.add("WALL_BRICK", lambda x, y: 0 if brick(x, y) else 2 if (x + y // 4) % 5 else 1)
        self.add("WALL_HOUSE", lambda x, y: 2 if y in (0, 15) or x in (0, 7) else 1 if (x + y) % 2 else 3)
        self.add("ROOF", lambda x, y: 0 if y % 4 == 3 else 1 if (x + (y // 4) * 2) % 4 == 0 else 3 if (x + y) % 2 else 0)
        crate = lambda ink: lambda x, y: 0 if x in (0, 7) and y in (0, 15) else ink if x in (0, 7) or y in (0, 1, 14, 15) or abs(x * 2 - y) < 2 else 0
        self.add("CRATE", crate(2))
        self.add("MERCY", lambda x, y: 1 if x in (3, 4) and 3 < y < 12 or y in (7, 8) and 1 < x < 6 else crate(2)(x, y) if x in (0, 7) or y in (0, 1, 14, 15) else 0)
        self.add("DOOR_HOUSE", lambda x, y: 1 if (x, y) in {(5, 7), (5, 8), (5, 9)} else 2 if x % 3 or y in (3, 12) else 0)
        self.add("DOOR_BIG", lambda x, y: 1 if y in (3, 4, 11, 12) else 2 if x % 4 else 0)
        self.add("BARS", lambda x, y: 1 if y % 4 < 2 or x in (3, 4) else 0)
        lever = lambda x, y: 3 if 4 <= x + y // 3 <= 5 and 3 < y < 12 else 2 if (x - 5) ** 2 + (y - 3) ** 2 / 3 < 2 else 1 if x in (1, 6) or y in (1, 14) else 0
        self.add("LEVER_TRAP", lever)
        self.add("LEVER_CAGE", lever)
        self.add("TABLE", lambda x, y: 0 if x in (0, 7) and y in (0, 15) else 2 if y % 5 else 1)
        self.add("BED", lambda x, y: 0 if x == 0 else 1 if y < 4 else 3 if y < 14 else 2)
        self.add("BOLLARD", lambda x, y: 1 if (x - 3.5) ** 2 / 6 + (y - 8) ** 2 / 22 < 1 else 0)
        self.add("LANTERN", lambda x, y: 2 if (x - 3.5) ** 2 / 3 + (y - 5) ** 2 / 10 < 1 else 1 if x in (3, 4) and y > 7 else 0)
        self.add("BOAT", lambda x, y: 2 if x % 7 or y % 5 == 0 else 1)

    def charset(self):
        codes, chars, quarters = {}, [bytes(8), bytes(8)], [[], [], [], []]
        for number, picture in enumerate(self.pictures):
            for quarter, (left, top) in enumerate(((0, 0), (4, 0), (0, 8), (4, 8))):
                rows = bytes(sum(picture[top + y][left + x] << (6 - 2 * x) for x in range(4)) for y in range(8))
                if number == 0:
                    code = 0
                elif not any(rows):
                    code = 1
                else:
                    if rows not in codes:
                        codes[rows] = len(chars)
                        chars.append(rows)
                    code = codes[rows]
                quarters[quarter].append(code)
        assert len(chars) <= 256
        return b"".join(chars).ljust(2048, b"\0"), quarters


class Docks:
    def __init__(self, tiles):
        self.tiles = tiles.names
        self.first_solid = tiles.first_solid
        self.width, self.height = 88, 60
        self.west, self.north = -34, 41
        self.cells = [[self.tiles["WATER"]] * self.width for _ in range(self.height)]
        self.rooms, self.doors = [], []
        self.enemies = []
        self.build()

    def cell(self, x, y):
        return math.floor(x) - self.west, self.north - math.floor(y)

    def spot(self, x, y):
        column, row = self.cell(x, y)
        return column * 16 + 8, row * 16 + 8

    def put(self, name, x, y):
        column, row = self.cell(x, y)
        self.cells[row][column] = self.tiles[name]

    def fill(self, name, x, y):
        for across in range(*x):
            for along in range(*y):
                self.put(name, across, along)

    def at(self, x, y):
        column, row = self.cell(x, y)
        return self.cells[row][column]

    def shell(self, wall, floor, x, y):
        self.fill(wall, x, y)
        return self.room(floor, (x[0] + 1, x[1] - 1), (y[0] + 1, y[1] - 1))

    def room(self, floor, x, y):
        self.fill(floor, x, y)
        left, top = self.cell(x[0], y[1] - 1)
        right, bottom = self.cell(x[1] - 1, y[0])
        self.rooms.append((left, top, right, bottom))
        return len(self.rooms) - 1

    def door(self, name, x, y, upright, first, second=0xFF):
        for step in (0, 1):
            self.put(name, x + (0 if upright else step), y + (step if upright else 0))
        column, row = self.cell(x, y + 1 if upright else y)
        self.doors.append((column, row, int(upright), first, second, int(name == "DOOR_HOUSE")))

    def rebel(self, x, y, room=0xFF, direction=4):
        self.enemies.append((1, *self.spot(x, y), room, direction))

    def dog(self, x, y, room=0xFF, direction=6):
        self.enemies.append((0, *self.spot(x, y), room, direction))

    def build(self):
        self.fill("COBBLE", (-34, 34), (0, 42))
        self.fill("ROOF", (34, 54), (20, 42))
        self.fill("WALL_STONE", (33, 34), (20, 34))
        self.fill("PLANK", (-21, -18), (-18, 0))
        self.fill("PLANK", (-2, 46), (-2, 0))
        for x in (-27, -24, -14, -10, -6):
            self.put("BOLLARD", x, 0)
        for x, y in ((-16, -13), (-7, -10)):
            self.fill("BOAT", (x, x + 2 if x == -16 else x + 4), (y - 2, y + (2 if x == -16 else 6)))
        self.build_yard()
        self.build_warehouse()
        self.build_annex()
        self.build_houses()
        for x, y in ((-17, 1), (-15, 9), (23, 21), (-22, 24), (45, 1)):
            if self.at(x, y) == self.tiles["COBBLE"]:
                self.put("LANTERN", x, y)
        self.rebel(0, 30)
        self.rebel(-13, 27)
        self.rebel(-3, 12)
        self.rebel(-10, 2)

    def build_yard(self):
        for x, y in (((-14, 6), (4, 5)), ((-14, 7), (26, 27)), ((6, 7), (20, 26)), ((-14, -13), (4, 10)), ((-14, -13), (14, 27))):
            self.fill("WALL_STONE", x, y)
        for x, y in ((-11, 7), (-9, 7), (-4, 18), (-3, 18), (-12, 22), (1, 23), (3, 23), (-26, 3), (-26, 4), (-8, 2), (31, 21), (12, 21), (17, 33)):
            self.put("CRATE", x, y)
        self.fill("TABLE", (-7, -4), (13, 14))
        self.put("BREAD", -6, 12)
        self.put("SAUSAGE", -4, 12)

    def build_warehouse(self):
        self.warehouse = self.shell("WALL_BRICK", "PLANK", (6, 30), (0, 20))
        for x, y in ((9, 3), (10, 3), (9, 5), (14, 10), (15, 10), (14, 11), (13, 4), (19, 11), (20, 11), (25, 4), (27, 4), (26, 4), (18, 17), (12, 17), (12, 7), (18, 7), (24, 7), (18, 14)):
            self.put("CRATE", x, y)
        for x, y in ((25, 13), (26, 13), (25, 14), (26, 14), (27, 13)):
            self.put("MERCY", x, y)
        self.fill("TRAP", (8, 12), (9, 13))
        self.trap = *self.cell(8, 12), 4, 4
        self.put("LEVER_TRAP", 8, 17)
        self.door("DOOR_BIG", 6, 10, True, self.warehouse)
        self.door("DOOR_BIG", 24, 19, False, self.warehouse)
        self.door("DOOR_BIG", 19, 0, False, self.warehouse)
        self.rebel(9, 11, self.warehouse, 6)
        self.rebel(16, 14, self.warehouse)
        self.rebel(22, 5, self.warehouse, 0)

    def build_annex(self):
        self.fill("WALL_BRICK", (30, 54), (0, 20))
        corridor = self.room("ROOMFLOOR", (30, 53), (8, 12))
        store = self.room("PLANK", (30, 53), (13, 19))
        bunks = self.room("ROOMFLOOR", (30, 53), (1, 7))
        self.door("DOOR_BIG", 29, 9, True, self.warehouse, corridor)
        self.door("DOOR_BIG", 38, 12, False, corridor, store)
        self.door("DOOR_BIG", 42, 7, False, corridor, bunks)
        self.door("DOOR_BIG", 43, 0, False, bunks)
        self.fill("BARS", (48, 49), (8, 12))
        self.bars = *self.cell(48, 11), 4
        self.put("LEVER_CAGE", 46, 7)
        self.put("KEYS", 47, 8)
        for x in (32, 35, 37, 47, 50):
            self.fill("BED", (x, x + 1), (1, 3))
        self.fill("TABLE", (38, 41), (4, 5))
        for name, x in (("CHICKEN", 38), ("BREAD", 39), ("SAUSAGE", 40)):
            self.put(name, x, 3)
        for x, y in ((32, 14), (33, 14), (50, 17), (52, 17), (51, 14), (35, 16), (43, 17), (44, 17), (46, 14)):
            self.put("CRATE", x, y)
        self.rebel(33, 10, corridor, 6)
        self.rebel(39, 9, corridor, 6)
        self.rebel(34, 18, store)
        self.rebel(40, 2, bunks, 0)
        for x, y in ((49, 8), (50, 10), (49, 11), (52, 9)):
            self.dog(x, y, corridor)

    def build_houses(self):
        self.fill("ROOF", (-34, -26), (34, 42))
        for side, low, high, living, mauled, food in (
            ("west", 0, 9, 1, False, ("BREAD", "SAUSAGE")), ("west", 9, 18, 0, False, ("BREAD", "CHICKEN")), ("west", 18, 26, 0, True, ("SAUSAGE", "BREAD")), ("west", 26, 34, 1, False, ("CHICKEN",)),
            ("north", -26, -17, 0, True, ("BREAD", "SAUSAGE")), ("north", -17, -9, 0, False, ("SAUSAGE", "CHICKEN")), ("north", -9, 1, 3, False, ("CHICKEN", "BREAD", "SAUSAGE")),
            ("north", 1, 10, 1, False, ("BREAD",)), ("north", 10, 18, 0, True, ("SAUSAGE", "BREAD")), ("north", 18, 27, 0, False, ("CHICKEN", "SAUSAGE")), ("north", 27, 34, 1, False, ("BREAD", "SAUSAGE")),
        ):
            west = side == "west"
            x, y = ((-34, -28), (low, high)) if west else ((low, high), (34, 42))
            room = self.shell("WALL_HOUSE", "ROOMFLOOR", x, y)
            middle = (low + high) // 2 - 1
            self.door("DOOR_HOUSE", -29 if west else middle, middle if west else 34, west, room)
            place = (lambda aside, deep: (-30 - deep, low + 1 + aside)) if west else (lambda aside, deep: (low + 1 + aside, 35 + deep))
            deepest, widest = (3 if west else 5), high - low - 3
            self.put("BED", *place(0, deepest))
            self.put("TABLE", *place(widest, deepest))
            for number, name in enumerate(food):
                self.put(name, *place(widest - number * 2, deepest - 1))
            for number in range(living):
                self.rebel(*place(1 + number * 2, deepest - 1 - number % 2), room, 2 if west else 4)
            if mauled:
                self.put("CORPSE", *place(1, 1))
                self.put("CORPSE", *place(3, deepest))
                self.dog(*place(2, deepest - 1), room, 2 if west else 4)

    def check(self):
        rebels = [enemy for enemy in self.enemies if enemy[0] == 1]
        assert len(rebels) == 18 and len(self.enemies) == 25, (len(rebels), len(self.enemies))
        for kind, x, y, *_ in self.enemies:
            assert self.cells[y // 16][x // 16] < self.first_solid, (kind, x // 16 + self.west, self.north - y // 16)
        most = max(sum(left - 12 <= x < left + 316 and top - 10 <= y < top + 171 for _, x, y, *_ in self.enemies) for left in range(0, 1105, 8) for top in range(0, 800))
        assert most <= 7, most
        reached = self.reachable()
        for number, (left, top, right, bottom) in enumerate(self.rooms):
            assert any((x, y) in reached for x in range(left, right + 1) for y in range(top, bottom + 1)), number
        for kind, x, y, *_ in self.enemies:
            assert (x // 16, y // 16) in reached
        return most

    def reachable(self):
        passable = {self.tiles[name] for name in ("DOOR_HOUSE", "DOOR_BIG", "BARS")}
        waiting = [self.cell(-20, -16)]
        reached = set(waiting)
        while waiting:
            x, y = waiting.pop()
            for near in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if near not in reached and 0 <= near[0] < self.width and 0 <= near[1] < self.height:
                    tile = self.cells[near[1]][near[0]]
                    if tile < self.first_solid or tile in passable:
                        reached.add(near)
                        waiting.append(near)
        return reached


class Sprites:
    def __init__(self):
        self.skin, self.cloth, self.steel = 1, 2, 3
        self.frames = []
        for painter in (self.knight, self.rebel, self.dog):
            for direction in range(8):
                for frame in range(4):
                    self.frames.append(self.draw(painter, direction, frame))
        self.frames.append(self.draw(self.woman, 4, 1))

    def draw(self, painter, direction, frame):
        angle = direction * math.pi / 4
        rows = []
        for row in range(21):
            for column in range(12):
                x, y = column * 2 + 1 - 12, row + 0.5 - 10.5
                ahead, aside = x * math.sin(angle) - y * math.cos(angle), x * math.cos(angle) + y * math.sin(angle)
                rows.append(painter(ahead, aside, frame))
        return [rows[start:start + 12] for start in range(0, 252, 12)]

    @staticmethod
    def oval(ahead, aside, middle, size):
        return ((ahead - middle[0]) / size[0]) ** 2 + ((aside - middle[1]) / size[1]) ** 2 < 1

    @staticmethod
    def bar(ahead, aside, start, end, half):
        along = end[0] - start[0], end[1] - start[1]
        share = max(0, min(1, ((ahead - start[0]) * along[0] + (aside - start[1]) * along[1]) / (along[0] ** 2 + along[1] ** 2)))
        return math.hypot(ahead - start[0] - along[0] * share, aside - start[1] - along[1] * share) < half

    def person(self, ahead, aside, frame, weapon, hair):
        stride = {0: 4.5, 1: 0, 2: -4.5, 3: 2}[frame]
        if self.oval(ahead, aside, (0.3, 0), (3.4, 3.2)):
            return hair if ahead < 1.2 else self.skin
        reach = ((3.5, 6.0), (10.5, 1.0)) if frame == 3 else ((1.5, 7.0), (8.0, 8.5))
        if self.bar(ahead, aside, *reach, 1.25):
            return weapon
        if self.oval(ahead, aside, (3.2 if frame == 3 else 1.6, 6.6 if frame != 3 else 5.0), (2.0, 2.0)):
            return self.skin
        if self.oval(ahead, aside, (0, 0), (4.4, 8.4)):
            return self.cloth
        if self.oval(ahead, aside, (stride, -3), (3.6, 2.0)) or self.oval(ahead, aside, (-stride, 3), (3.6, 2.0)):
            return self.steel if weapon == self.steel else self.skin
        return 0

    def knight(self, ahead, aside, frame):
        shape = self.person(ahead, aside, frame, self.steel, self.steel)
        return shape or (self.cloth if self.oval(ahead, aside, (-4.5, 0), (4.5, 5.0)) else 0)

    def rebel(self, ahead, aside, frame):
        return self.person(ahead, aside, frame, self.skin, self.cloth)

    def woman(self, ahead, aside, frame):
        if self.oval(ahead, aside, (0.3, 0), (3.6, 3.6)):
            return self.steel if ahead < 1.4 else self.skin
        return self.cloth if self.oval(ahead, aside, (-0.5, 0), (6.0, 7.6)) else 0

    def dog(self, ahead, aside, frame):
        lunge = 2 if frame == 3 else 0
        if self.oval(ahead, aside, (7.0 + lunge, 0), (2.6, 1.8)):
            return self.steel if frame == 3 else self.skin
        if self.oval(ahead, aside, (4.6 + lunge, 0), (3.0, 3.0)) or self.oval(ahead, aside, (-1.0, 0), (6.4, 3.3)):
            return self.cloth
        stride = {0: 2, 1: 0, 2: -2, 3: 3}[frame]
        for along, side in ((3 + stride, 3.6), (3 - stride, -3.6), (-5 - stride, 3.4), (-5 + stride, -3.4)):
            if self.oval(ahead, aside, (along, side), (2.0, 1.5)):
                return self.cloth
        return self.cloth if self.bar(ahead, aside, (-6, 0), (-10, stride * 0.8), 0.9) else 0

    def binary(self):
        packed = bytearray()
        for frame in self.frames:
            for row in frame:
                for start in (0, 4, 8):
                    packed.append(sum(row[start + step] << (6 - 2 * step) for step in range(4)))
            packed.append(0)
        return bytes(packed)


class Preview:
    def __init__(self):
        self.colours = [(0, 0, 0), (0x6C, 0x6C, 0x6C), (0x43, 0x39, 0x00), (0x35, 0x28, 0x79)]

    def save(self, path, rows):
        raw = b"".join(b"\0" + bytes(channel for pixel in row for channel in pixel) for row in rows)
        chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

    def map(self, path, docks, tiles, dark):
        cells = [row[:] for row in docks.cells]
        if dark:
            for left, top, right, bottom in docks.rooms:
                for y in range(top, bottom + 1):
                    cells[y][left:right + 1] = [0] * (right - left + 1)
        self.save(path, [[self.colours[tiles.pictures[tile][line][x]] for tile in row for x in range(8) for _ in (0, 1)] for row in cells for line in range(16)])

    def sprites(self, path, sprites):
        colours = [(40, 40, 60), (0x9A, 0x67, 0x59), None, (0x95, 0x95, 0x95)]
        cloth = [(0x68, 0x37, 0x2B), (0x58, 0x8D, 0x43), (0x6F, 0x4F, 0x25), (0x6F, 0x3D, 0x86)]
        rows = []
        for start in range(0, len(sprites.frames), 16):
            group = sprites.frames[start:start + 16]
            group += [[[0] * 12] * 21] * (16 - len(group))
            for line in range(21):
                row = [cloth[(start + number) // 32] if pixel == 2 else colours[pixel] for number, frame in enumerate(group) for pixel in frame[line] for _ in range(4)]
                rows += [row, row]
        self.save(path, rows)


class Assets:
    def __init__(self):
        self.folder = Path(__file__).resolve().parent / "build"
        self.folder.mkdir(exist_ok=True)

    @staticmethod
    def table(name, values):
        return f"{name}: .byte {','.join(str(value) for value in values)}"

    def build(self):
        tiles, sprites = Tiles(), Sprites()
        docks = Docks(tiles)
        most = docks.check()
        charset, quarters = tiles.charset()
        (self.folder / "charset.bin").write_bytes(charset)
        (self.folder / "sprites.bin").write_bytes(sprites.binary())
        (self.folder / "tilemap.bin").write_bytes(bytes(tile for row in docks.cells for tile in row))
        kinds, xs, ys, rooms, directions = zip(*docks.enemies)
        start, woman = docks.spot(-20, -16), docks.spot(-20, -17)
        constants = {f"T_{name}": number for name, number in tiles.names.items()}
        constants |= {
            "FIRST_SOLID": tiles.first_solid, "MAP_W": docks.width, "MAP_H": docks.height, "ROOMS": len(docks.rooms), "DOORS": len(docks.doors), "ENEMIES": len(docks.enemies),
            "START_X": start[0], "START_Y": start[1], "WOMAN_X": woman[0], "WOMAN_Y": woman[1],
            "TRAP_X": docks.trap[0], "TRAP_Y": docks.trap[1], "TRAP_SIZE": docks.trap[2], "BARS_X": docks.bars[0], "BARS_Y": docks.bars[1], "BARS_SIZE": docks.bars[2],
        }
        (self.folder / "constants.asm").write_text("".join(f".const {name} = {value}\n" for name, value in constants.items()), encoding="utf-8")
        tables = [self.table(name, values) for name, values in zip(("tile_tl", "tile_tr", "tile_bl", "tile_br"), quarters)]
        tables += [self.table(name, values) for name, values in zip(("room_left", "room_top", "room_right", "room_bottom"), zip(*docks.rooms))]
        tables += [self.table(name, values) for name, values in zip(("door_x", "door_y", "door_upright", "door_first", "door_second", "door_locked"), zip(*docks.doors))]
        tables += [
            self.table("start_kind", kinds), self.table("start_xl", [x & 255 for x in xs]), self.table("start_xh", [x >> 8 for x in xs]), self.table("start_yl", [y & 255 for y in ys]),
            self.table("start_yh", [y >> 8 for y in ys]), self.table("start_room", rooms), self.table("start_dir", directions),
        ]
        (self.folder / "tables.asm").write_text("\n".join(tables) + "\n", encoding="utf-8")
        preview = Preview()
        preview.map(self.folder / "map-open.png", docks, tiles, False)
        preview.map(self.folder / "map-dark.png", docks, tiles, True)
        preview.sprites(self.folder / "sprites.png", sprites)
        print("chars", len(set(sum(quarters, []))), "sprites", len(sprites.frames), "rooms", len(docks.rooms), "doors", len(docks.doors), "most enemies in one view", most)


if __name__ == "__main__":
    Assets().build()
