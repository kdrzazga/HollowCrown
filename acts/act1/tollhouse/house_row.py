from mathutils import Vector


class HouseRow:
    def __init__(self, part):
        self.part = part
        self.depth = 12
        self.top = 6.0
        self.shell = 0.3
        self.door_height = 2.3
        self.gallery = 3.0
        self.cellar = -2.6

    def build(self):
        self.build_shells()
        self.build_roofs()
        self.build_shop()
        self.build_workshop()
        self.build_courtyard()
        self.build_store()
        self.build_cellar()
        self.build_last_room()

    def cross_wall(self, part, x, openings, material, top=None):
        self.pierced(openings, top or self.top, lambda y, z: part.box(x, y, z, material))

    def pierced(self, openings, top, box):
        near = 0.0
        for start, end, low, high in openings:
            box((near, start), (0, top))
            if low:
                box((start, end), (0, low))
            box((start, end), (high, top))
            near = end
        box((near, self.depth), (0, top))

    def build_shells(self):
        for number, x, material in ((1, (0, 9), "plaster"), (2, (9, 20), "brick"), (3, (20, 32), "stone"), (4, (32, 43), "brick"), (5, (43, 53), "plaster")):
            shell = self.part(f"Solid_RowShell_{number}")
            top = 3.6 if number == 3 else self.top
            for y in ((0, self.shell), (self.depth - self.shell, self.depth)):
                shell.box(x, y, (0, top), material)
            if number == 1:
                self.cross_wall(shell, (0, self.shell), [(5.0, 7.0, 0, self.door_height)], material)
                self.cross_wall(shell, (8.85, 9.15), [(1.5, 3.4, 0, self.door_height)], material)
            if number == 2:
                self.cross_wall(shell, (19.85, 20.15), [(8.7, 10.6, self.gallery, 5.3)], material)
            if number == 4:
                self.cross_wall(shell, (31.85, 32.15), [(5.0, 7.0, 0, self.door_height)], material)
                self.cross_wall(shell, (42.85, 43.15), [(7.6, 9.4, 0, self.door_height)], material)
            if number == 5:
                self.cross_wall(shell, (52.7, 53), [(3.4, 4.6, 0, 2.15)], material)
        front = self.part("Decor_RowFront")
        for y in ((4.86, 5.0), (7.0, 7.14)):
            front.box((-0.05, 0.02), y, (0, 2.44), "planks")
        front.box((-0.05, 0.02), (4.86, 7.14), (2.30, 2.44), "planks")
        for y in (2.2, 9.6):
            front.box((-0.05, 0), (y - 0.5, y + 0.5), (1.3, 2.4), "iron")
        for y in (2.2, 6.0, 9.6):
            front.box((-0.05, 0), (y - 0.5, y + 0.5), (3.9, 5.0), "iron")
        for x in (3, 6.5, 12, 17, 35, 40, 46, 50):
            front.box((x - 0.5, x + 0.5), (self.depth, self.depth + 0.05), (1.3, 2.4), "iron")

    def build_roofs(self):
        for number, x, ridge, end in ((1, (0, 9), 8.8, "plaster"), (2, (9, 20), 9.7, "brick"), (4, (32, 43), 9.2, "brick"), (5, (43, 53), 8.4, "plaster")):
            self.part(f"Decor_RowRoof_{number}").gable_roof(x, (0, self.depth), self.top, ridge, "roof", end)
        beams = self.part("Decor_CourtyardBeams")
        for x in (23, 26, 29):
            beams.box((x - 0.1, x + 0.1), (0.3, 11.7), (3.3, 3.5), "planks")

    def floor(self, part, x, y, height=0.0):
        part.box(x, y, (height, height + 0.03), "planks")

    def ceiling(self, number, x, height):
        ceiling = self.part(f"Decor_RowCeiling_{number}")
        ceiling.box(x, (self.shell, self.depth - self.shell), (height, height + 0.08), "planks")
        for y in (3, 6, 9):
            ceiling.box(x, (y - 0.1, y + 0.1), (height - 0.2, height), "planks")

    def rail(self, part, start, end, floor):
        start, end = Vector((*start, floor)), Vector((*end, floor))
        spaces = max(1, round((end - start).length / 1.5))
        for step in range(spaces + 1):
            part.block(start.lerp(end, step / spaces), (0.1, 0.1, 1.05), "planks")
        for height in (0.45, 0.95):
            x, y = (tuple(sorted((start[axis], end[axis]))) for axis in (0, 1))
            part.box((x[0] - 0.04, x[1] + 0.04), (y[0] - 0.04, y[1] + 0.04), (floor + height, floor + height + 0.1), "planks")

    def barrel(self, part, x, y, floor=0.0):
        part.tube(((x, y, floor), (x, y, floor + 0.95)), 0.34, 12, "planks")
        for height in (0.12, 0.45, 0.78):
            part.tube(((x, y, floor + height), (x, y, floor + height + 0.05)), 0.355, 12, "iron")

    def shelves(self, part, center, size, floor=0.0):
        x, y = center
        width, depth = size
        for height in (0.45, 1.10, 1.75):
            part.block((x, y, floor + height), (width, depth, 0.06), "planks")
        for across in (-1, 1):
            for along in (-1, 1):
                part.block((x + across * (width / 2 - 0.05), y + along * (depth / 2 - 0.05), floor), (0.1, 0.1, 2.0), "planks")

    def build_shop(self):
        shop = self.part("Solid_Shop")
        self.ceiling(1, (0.3, 8.85), 2.9)
        shop.box((4.0, 4.7), (4.4, 11.0), (0, 0.95), "planks")
        shop.box((3.92, 4.78), (4.3, 11.0), (0.95, 1.02), "planks")
        for y in (5.6, 9.2):
            self.shelves(shop, (8.45, y), (0.5, 2.6))
        for x, y, size in ((1.0, 10.8, 1.1), (2.2, 11.0, 0.9), (7.6, 0.85, 0.9)):
            shop.block((x, y, 0), (size, size, size), "crate")
        self.barrel(shop, 0.9, 1.0)
        self.barrel(shop, 1.7, 0.8)

    def build_workshop(self):
        workshop = self.part("Solid_Workshop")
        gallery = self.part("Solid_Gallery")
        self.ceiling(2, (9.15, 19.85), 5.9)
        gallery.box((9.15, 19.85), (7.6, 11.7), (self.gallery - 0.2, self.gallery), "planks")
        gallery.stairs((10.4, 0), 1, (5.6, 7.5), 16, 0.36, self.gallery / 16, 0, "planks")
        gallery.box((16.16, 17.6), (5.6, 7.6), (self.gallery - 0.2, self.gallery), "planks")
        for start, end in (((9.2, 7.6), (16.16, 7.6)), ((17.6, 7.6), (19.8, 7.6)), ((17.6, 5.6), (17.6, 7.6)), ((16.16, 5.6), (17.6, 5.6))):
            self.rail(gallery, start, end, self.gallery)
        for x in (9.4, 17.5, 19.6):
            gallery.block((x, 7.7, 0), (0.2, 0.2, self.gallery - 0.2), "planks")
        workshop.box((14.0, 17.0), (0.5, 1.4), (0.80, 0.90), "planks")
        for x in (14.2, 16.8):
            workshop.block((x, 0.95, 0), (0.16, 0.8, 0.80), "planks")
        for x, y in ((12.2, 3.6), (13.1, 4.1), (12.4, 4.6), (19.2, 1.0), (19.2, 1.9), (18.4, 0.9), (12.0, 10.9), (12.9, 11.1), (18.9, 10.9)):
            self.barrel(workshop, x, y)
        for x, y in ((11.0, 11.0), (11.9, 11.1)):
            self.barrel(workshop, x, y, self.gallery)
        workshop.block((14.6, 10.9, self.gallery), (1.2, 1.0, 1.0), "crate")

    def build_courtyard(self):
        landing = self.part("Solid_CourtyardStairs")
        landing.box((20.15, 22.6), (8.4, 11.0), (self.gallery - 0.2, self.gallery), "planks")
        for step in range(16):
            landing.box((20.15, 22.1), (2.64 + step * 0.36, 2.64 + (step + 1) * 0.36), (0, (step + 1) * self.gallery / 16), "planks")
        for start, end in (((22.55, 8.4), (22.55, 11.0)), ((20.2, 11.0), (22.55, 11.0)), ((22.15, 8.4), (22.55, 8.4))):
            self.rail(landing, start, end, self.gallery)
        for x, y in ((22.5, 10.9), (22.5, 8.5)):
            landing.block((x, y, 0), (0.2, 0.2, self.gallery - 0.2), "planks")
        yard = self.part("Solid_Courtyard")
        for x, y, floor, size in ((27.4, 6.3, 0, 1.3), (27.3, 7.6, 0, 1.2), (27.4, 6.9, 1.2, 1.0), (30.8, 1.2, 0, 1.2)):
            yard.block((x, y, floor), (size, size, size), "crate")
        yard.box((28.6, 31.4), (9.6, 11.5), (0, 0.9), "straw")
        yard.box((23.6, 26.0), (0.6, 1.4), (0, 0.6), "stone")
        self.cart(yard, 26.6, 9.9)

    def cart(self, part, x, y):
        part.box((x - 1.4, x + 1.4), (y - 0.7, y + 0.7), (0.65, 0.75), "planks")
        for side in (-0.7, 0.7):
            part.box((x - 1.4, x + 1.4), (y + side - 0.04, y + side + 0.04), (0.75, 1.15), "planks")
            for wheel in (-0.8, 0.8):
                part.tube(((x + wheel, y + side * 1.12 - 0.05, 0.42), (x + wheel, y + side * 1.12 + 0.05, 0.42)), 0.42, 14, "planks")
        part.box((x - 3.0, x - 1.4), (y - 0.06, y + 0.06), (0.62, 0.72), "planks")

    def build_store(self):
        store = self.part("Solid_StoreFloor")
        self.ceiling(4, (32.15, 42.85), 3.2)
        for x, y in (
            ((32, 43), (1.6, 10.4)), ((32, 43), (0, 0.3)), ((32, 33.2), (0.3, 1.6)), ((37.7, 43), (0.3, 1.6)),
            ((32, 37.4), (10.4, 11.7)), ((41.9, 43), (10.4, 11.7)), ((32, 43), (11.7, 12)),
        ):
            store.box(x, y, (-0.2, 0), "planks")
        rise = -self.cellar / 14
        store.stairs((37.68, self.cellar), -1, (0.3, 1.6), 14, 0.32, rise, self.cellar, "stone")
        store.stairs((37.42, self.cellar), 1, (10.4, 11.7), 14, 0.32, rise, self.cellar, "stone")
        for start, end in (((33.2, 1.65), (37.7, 1.65)), ((37.75, 0.35), (37.75, 1.65)), ((37.4, 10.35), (41.9, 10.35)), ((37.35, 10.35), (37.35, 11.65))):
            self.rail(store, start, end, 0)
        goods = self.part("Solid_StoreGoods")
        for center, size in (((35.6, 4.2), (0.6, 2.8)), ((35.6, 8.2), (0.6, 2.6)), ((39.4, 3.9), (0.6, 2.6)), ((39.4, 7.4), (0.6, 2.6))):
            self.shelves(goods, center, size)
            for shift in (-0.8, 0.0, 0.7):
                goods.block((center[0], center[1] + shift, 1.16), (0.42, 0.42, 0.40), "crate")
        for x, y, size in ((33.0, 9.9, 1.1), (42.1, 2.4, 1.2), (41.9, 5.6, 1.0)):
            goods.block((x, y, 0), (size, size, size), "crate")

    def build_cellar(self):
        cellar = self.part("Solid_Cellar")
        low, high = self.cellar, -0.2
        cellar.box((32, 43), (0, 12), (low - 0.4, low), "stone")
        for x, y in (((32, 32.3), (0, 12)), ((42.7, 43), (0, 12)), ((32.3, 42.7), (0, 0.3)), ((32.3, 42.7), (11.7, 12))):
            cellar.box(x, y, (low, high), "stone")
        for y in (4.0, 8.0):
            cellar.block((35.5, y, low), (0.5, 0.5, high - low), "stone")
        for x, y in ((32.8, 4.4), (32.8, 5.2), (32.8, 6.0), (32.8, 6.8), (42.2, 5.0), (42.2, 5.8), (42.2, 6.6), (41.4, 5.4)):
            self.barrel(cellar, x, y, low)
        for x, y, floor, size in ((41.8, 1.2, 0, 1.2), (40.5, 1.1, 0, 1.0), (33.2, 10.9, 0, 1.2)):
            cellar.block((x, y, low + floor), (size, size, size), "crate")

    def build_last_room(self):
        room = self.part("Solid_LastRoom")
        self.ceiling(5, (43.15, 52.7), 2.9)
        room.box((47.0, 49.4), (7.1, 8.2), (0.70, 0.78), "planks")
        for x in (47.2, 49.2):
            room.block((x, 7.65, 0), (0.12, 0.9, 0.70), "planks")
        for y in (6.6, 8.7):
            room.box((47.2, 49.2), (y - 0.15, y + 0.15), (0.40, 0.46), "planks")
            for x in (47.4, 49.0):
                room.block((x, y, 0), (0.1, 0.28, 0.40), "planks")
        for x in (47.5, 49.1):
            room.block((x, 11.35, 0), (0.3, 0.7, 1.1), "brick")
        room.block((48.3, 11.35, 1.1), (1.9, 0.7, 0.2), "stone")
        room.block((48.3, 11.45, 1.3), (1.3, 0.5, 1.6), "brick")
        room.block((48.3, 11.4, 0), (1.3, 0.5, 0.08), "stone")
        for x, height in ((48.1, 0.24), (48.3, 0.36), (48.5, 0.20)):
            room.block((x, 11.4, 0.08), (0.12, 0.12, height), "flame")
        room.block((44.0, 2.0, 0.30), (1.0, 2.0, 0.14), "planks")
        room.block((44.0, 2.0, 0.44), (0.92, 1.9, 0.12), "straw")
        room.block((44.0, 1.7, 0.56), (0.98, 1.3, 0.05), "blanket")
        for y in (1.0, 3.0):
            room.block((44.0, y, 0), (1.0, 0.08, 0.8), "planks")
        self.shelves(room, (52.35, 8.4), (0.5, 2.4))
        room.block((46.2, 0.85, 0), (1.1, 0.6, 0.6), "crate")
