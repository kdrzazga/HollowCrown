class Masonry:
    def __init__(self, part):
        self.part = part

    def floor(self, x, y, z, material, holes=()):
        rows = self.cuts(y, [hole[1] for hole in holes])
        for near, far in zip(rows, rows[1:]):
            blocked = sorted(hole[0] for hole in holes if hole[1][0] < far and hole[1][1] > near)
            start = x[0]
            for left, right in blocked:
                if left > start:
                    self.part.box((start, left), (near, far), z, material)
                start = max(start, right)
            if start < x[1]:
                self.part.box((start, x[1]), (near, far), z, material)

    @staticmethod
    def cuts(span, pieces):
        edges = {edge for piece in pieces for edge in piece if span[0] < edge < span[1]}
        return sorted({*span, *edges})

    def wall_along_x(self, x, y, z, material, openings=()):
        self.pierced(x, z, openings, lambda along, height: self.part.box(along, y, height, material))

    def wall_along_y(self, x, y, z, material, openings=()):
        self.pierced(y, z, openings, lambda along, height: self.part.box(x, along, height, material))

    def pierced(self, span, z, openings, box):
        near = span[0]
        for start, end, low, high in sorted(openings):
            if start > near:
                box((near, start), z)
            if low > z[0]:
                box((start, end), (z[0], low))
            if high < z[1]:
                box((start, end), (high, z[1]))
            near = end
        if near < span[1]:
            box((near, span[1]), z)

    def rail_along_x(self, x, y, floor):
        self.rail(x, floor, lambda along, z: self.part.box(along, (y - 0.05, y + 0.05), z, "planks"))

    def rail_along_y(self, x, y, floor):
        self.rail(y, floor, lambda along, z: self.part.box((x - 0.05, x + 0.05), along, z, "planks"))

    def rail(self, span, floor, box):
        spaces = max(1, round((span[1] - span[0]) / 1.6))
        for step in range(spaces + 1):
            middle = span[0] + (span[1] - span[0]) * step / spaces
            box((middle - 0.05, middle + 0.05), (floor, floor + 1.05))
        for height in (0.45, 0.95):
            box(span, (floor + height, floor + height + 0.1))
