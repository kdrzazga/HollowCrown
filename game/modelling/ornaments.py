import math

from mathutils import Vector


class Ornaments:
    def __init__(self, part):
        self.part = part

    def turned(self, center, profile, material, sides=16):
        x, y, floor = center
        corners = [(x + radius * math.cos(angle), y + radius * math.sin(angle), floor + height) for radius, height in profile for angle in (2 * math.pi * side / sides for side in range(sides))]
        faces = [(ring * sides + side, ring * sides + (side + 1) % sides, (ring + 1) * sides + (side + 1) % sides, (ring + 1) * sides + side) for ring in range(len(profile) - 1) for side in range(sides)]
        faces += [tuple(reversed(range(sides))), tuple((len(profile) - 1) * sides + side for side in range(sides))]
        self.part.solid(corners, faces, material, smooth=True)

    def ball(self, center, radius, material, sides=10):
        rings = 6
        profile = [(max(0.001, radius * math.sin(math.pi * ring / rings)), -radius * math.cos(math.pi * ring / rings)) for ring in range(rings + 1)]
        self.turned(center, profile, material, sides)

    def drop(self, top, length, radius, material="crystal"):
        x, y, z = top
        self.turned((x, y, z - length), [(0.001, 0), (radius, length * 0.30), (radius * 0.45, length * 0.75), (0.001, length)], material, 6)

    def candle(self, foot, height=0.16):
        x, y, z = foot
        self.turned((x, y, z), [(0.030, 0), (0.034, 0.015), (0.016, 0.03)], "gilt", 8)
        self.turned((x, y, z + 0.02), [(0.012, 0), (0.012, height)], "wax", 8)
        self.turned((x, y, z + 0.02 + height), [(0.002, 0), (0.011, 0.020), (0.002, 0.060)], "flame", 8)

    def chandelier(self, center, ceiling, radius, tiers=2, arms=12):
        x, y, floor = center
        self.part.tube(((x, y, ceiling), (x, y, floor + radius * 1.6)), 0.018, 8, "gilt")
        self.turned((x, y, floor), [(0.001, -0.10), (0.09, 0), (0.05, 0.12), (0.12, radius * 0.5), (0.04, radius * 0.7), (0.10, radius * 1.1), (0.03, radius * 1.6)], "crystal", 12)
        for tier in range(tiers):
            reach, height = radius * (1 - 0.42 * tier), floor + radius * (0.30 + 0.62 * tier)
            count = max(6, arms - 4 * tier)
            ring = [(x + reach * math.cos(2 * math.pi * step / 32), y + reach * math.sin(2 * math.pi * step / 32), height) for step in range(32)]
            self.part.tube(ring, 0.014, 6, "gilt", closed=True)
            for arm in range(count):
                angle = 2 * math.pi * (arm + 0.5 * tier) / count
                ahead = Vector((math.cos(angle), math.sin(angle), 0))
                middle = Vector((x, y, height))
                path = [middle + ahead * reach * share + Vector((0, 0, lift * radius)) for share, lift in ((0.05, 0.12), (0.35, -0.10), (0.70, -0.16), (1.0, 0.0))]
                self.part.tube(path, 0.011, 6, "gilt", smooth=True)
                tip = middle + ahead * reach
                self.candle(tip, 0.13)
                self.drop(tip - Vector((0, 0, 0.02)), 0.17 * radius + 0.05, 0.018)
                for share in (0.35, 0.68):
                    self.drop(middle + ahead * reach * share + Vector((0, 0, -0.13 * radius)), 0.14, 0.013)
                upper = Vector((x, y, height + radius * 0.60)) + ahead * reach * 0.10
                for bead in range(1, 7):
                    share = bead / 7
                    place = upper.lerp(tip, share) - Vector((0, 0, math.sin(math.pi * share) * 0.14 * radius))
                    self.drop(place, 0.055, 0.011)

    def sconce(self, wall_point, normal, arms=3):
        base, out = Vector(wall_point), Vector((*normal, 0))
        aside = Vector((-out.y, out.x, 0))
        self.ball(base + out * 0.03, 0.055, "gilt")
        self.leaf(base + out * 0.02, aside, out, 0.13, 0.34)
        for arm in range(arms):
            lean = arm - (arms - 1) / 2
            tip = base + out * (0.26 - 0.05 * abs(lean)) + aside * lean * 0.17 + Vector((0, 0, 0.10 + 0.05 * (1 - abs(lean))))
            self.part.tube((base, base + (tip - base) * 0.55 - Vector((0, 0, 0.10)), tip), 0.012, 6, "gilt", smooth=True)
            self.candle(tip)

    def leaf(self, center, aside, out, half_width, height):
        center = Vector(center)
        count = 12
        rim = [center + aside * half_width * math.sin(2 * math.pi * step / count) * (0.75 + 0.25 * (step % 2)) + Vector((0, 0, height / 2 * math.cos(2 * math.pi * step / count))) for step in range(count)]
        self.part.solid([center + out * 0.045, *rim], [(0, step + 1, (step + 1) % count + 1) for step in range(count)], "gilt")

    def scroll(self, center, aside, out, size, turn, thickness):
        center = Vector(center)
        path = []
        for step in range(15):
            share = step / 14
            angle, radius = turn * share * 3.6 * math.pi / 2, size * (1 - 0.80 * share)
            path.append(center + aside * math.cos(angle) * radius + Vector((0, 0, math.sin(angle) * radius)) + out * 0.02)
        self.part.tube(path, thickness, 6, "gilt", smooth=True)

    def arch(self, middle, along, out, width, spring, floor, steps=14, grow=0.0):
        middle, along, out = Vector(middle), Vector(along), Vector(out)
        half = width / 2 + grow
        points = [middle - along * half + Vector((0, 0, floor)), middle - along * half + Vector((0, 0, spring))]
        points += [middle + along * half * -math.cos(math.pi * step / steps) + Vector((0, 0, spring + half * math.sin(math.pi * step / steps))) for step in range(1, steps)]
        points += [middle + along * half + Vector((0, 0, spring)), middle + along * half + Vector((0, 0, floor))]
        return [point + out * 0.0 for point in points]

    def arched_window(self, middle, along, out, width, spring, floor, glass, bars=3):
        along, out = Vector(along), Vector(out)
        pane = [point + out * 0.03 for point in self.arch(middle, along, out, width, spring, floor)]
        self.part.solid(pane, [tuple(range(len(pane)))], glass)
        for bar in range(1, bars):
            aside = width * (bar / bars - 0.5)
            top = spring + math.sqrt(max(0.0, (width / 2) ** 2 - aside ** 2))
            foot = Vector(middle) + along * aside + out * 0.045
            self.part.tube((foot + Vector((0, 0, floor)), foot + Vector((0, 0, top))), 0.018, 4, "whitemarble")
        height = floor + 0.7
        while height < spring + 0.05:
            left = Vector(middle) + out * 0.045 + Vector((0, 0, height))
            self.part.tube((left - along * width / 2, left + along * width / 2), 0.014, 4, "whitemarble")
            height += 0.7
        frame = [point + out * 0.06 for point in self.arch(middle, along, out, width, spring, floor, grow=0.05)]
        self.part.tube(frame, 0.055, 8, "gilt", smooth=True)
        outer = [point + out * 0.04 for point in self.arch(middle, along, out, width, spring, floor, grow=0.20)]
        self.part.tube(outer, 0.030, 6, "gilt", smooth=True)
        key = Vector(middle) + out * 0.08 + Vector((0, 0, spring + width / 2 + 0.16))
        self.leaf(key, along, out, 0.20, 0.42)

    def panel(self, corner, along, out, width, height, thickness=0.014):
        corner, along, out = Vector(corner) + Vector(out) * 0.012, Vector(along), Vector(out)
        up = Vector((0, 0, 1))
        for inset in (0.0, 0.055):
            points = [corner + along * inset + up * inset, corner + along * (width - inset) + up * inset, corner + along * (width - inset) + up * (height - inset), corner + along * inset + up * (height - inset)]
            self.part.tube([*points, points[0]], thickness if not inset else thickness * 0.6, 5, "gilt")
        for x, z in ((0, 0), (width, 0), (width, height), (0, height)):
            self.leaf(corner + along * x + up * z, along, out, 0.055, 0.12)

    def framed(self, corner, along, out, width, height, picture, heaviness=1.0, trimmed=0.0):
        up, front = Vector((0, 0, 1)), 0.03 * heaviness
        pane = [corner + out * front, corner + along * width + out * front, corner + along * width + up * height + out * front, corner + up * height + out * front]
        self.part.solid(pane, [(0, 1, 2, 3)], picture, picture_places=[(0, trimmed), (1, trimmed), (1, 1 - trimmed), (0, 1 - trimmed)])
        for grown, thick in ((0.03, 0.045), (0.09, 0.022)):
            grown, thick = grown * heaviness, thick * heaviness
            rim = [corner - along * grown - up * grown, corner + along * (width + grown) - up * grown, corner + along * (width + grown) + up * (height + grown), corner - along * grown + up * (height + grown)]
            self.part.tube([point + out * 0.04 * heaviness for point in rim], thick, 8, "gilt", closed=True)

    def curtain(self, start, end, out, top, bottom, material, folds=7, tie=None, depth=0.07):
        start, end, out = Vector((*start, 0)), Vector((*end, 0)), Vector((*out, 0))
        columns, rows = folds * 8, 16
        corners = []
        for row in range(rows + 1):
            height = top + (bottom - top) * row / rows
            pinch, pull = 1.0, 0.0
            if tie:
                side, knot = tie
                closeness = math.exp(-(((height - knot) / (0.85 if height > knot else 0.45)) ** 2))
                pinch = 1 - 0.62 * closeness
                pull = side
            for column in range(columns + 1):
                share = column / columns
                share = pull + (share - pull) * pinch if tie else share
                wave = math.sin(column / columns * folds * 2 * math.pi) * depth * (0.55 + 0.45 * row / rows)
                corners.append(start + (end - start) * share + out * wave + Vector((0, 0, height)))
        wide = columns + 1
        faces = [(row * wide + column, row * wide + column + 1, (row + 1) * wide + column + 1, (row + 1) * wide + column) for row in range(rows) for column in range(columns)]
        self.part.solid(corners, faces, material, smooth=True)
        if tie:
            side, knot = tie
            middle = start + (end - start) * (side + (0.5 - side) * 0.38)
            half = (end - start) * 0.20
            self.part.tube((middle - half + out * 0.09 + Vector((0, 0, knot + 0.04)), middle + out * 0.13 + Vector((0, 0, knot - 0.03)), middle + half + out * 0.09 + Vector((0, 0, knot + 0.04))), 0.022, 6, "gilt", smooth=True)
            self.tassel(middle + out * 0.14 + Vector((0, 0, knot - 0.04)))

    def tassel(self, top):
        x, y, z = top
        self.turned((x, y, z - 0.24), [(0.035, 0), (0.020, 0.15), (0.032, 0.19), (0.008, 0.24)], "gilt", 8)

    def valance(self, start, end, out, top, drop, scallops, material):
        start, end, out = Vector((*start, 0)), Vector((*end, 0)), Vector((*out, 0))
        columns = scallops * 10
        corners, hem = [], []
        for column in range(columns + 1):
            share = column / columns
            low = top - drop * (0.62 + 0.38 * abs(math.sin(share * scallops * math.pi)))
            base = start + (end - start) * share + out * 0.025 * math.sin(share * scallops * 4 * math.pi)
            corners += [base + Vector((0, 0, top)), base + Vector((0, 0, low))]
            hem.append(base + out * 0.012 + Vector((0, 0, low)))
        self.part.solid(corners, [(2 * column, 2 * column + 1, 2 * column + 3, 2 * column + 2) for column in range(columns)], material, smooth=True)
        self.part.tube(hem, 0.016, 5, "gilt", smooth=True)
        for scallop in range(scallops + 1):
            place = start + (end - start) * scallop / scallops + out * 0.02 + Vector((0, 0, top - drop * 0.62))
            self.tassel(place)

    def cornice(self, x, y, top, depth=0.22, material="creampaint"):
        for step, (out, low, high, tone) in enumerate(((depth, 0.10, 0.0, "gilt"), (depth * 0.75, 0.26, 0.10, material), (depth * 0.45, 0.32, 0.26, "gilt"), (depth * 0.30, 0.50, 0.32, material), (depth * 0.40, 0.55, 0.50, "gilt"))):
            heights = top - low, top - high
            self.part.box((x[0], x[1]), (y[0], y[0] + out), heights, tone)
            self.part.box((x[0], x[1]), (y[1] - out, y[1]), heights, tone)
            self.part.box((x[0], x[0] + out), (y[0] + out, y[1] - out), heights, tone)
            self.part.box((x[1] - out, x[1]), (y[0] + out, y[1] - out), heights, tone)

    def armchair(self, x, y, floor, turn):
        forward = Vector((-math.sin(turn), math.cos(turn), 0))
        right = Vector((math.cos(turn), math.sin(turn), 0))
        spot = Vector((x, y, floor))
        at = lambda aside, ahead, height: spot + right * aside + forward * ahead + Vector((0, 0, height))
        self.cushion(at(0, 0.02, 0.36), right, forward, 0.62, 0.58, 0.16, "redvelvet")
        self.cushion(at(0, -0.27, 0.56), right, Vector((0, 0, 1)), 0.50, 0.0, 0.10, "redvelvet", upright=0.52, back=forward)
        frame = [at(0.31 * side, -0.29, height) for side, height in ((-1, 0.40), (-1, 0.98), (-0.55, 1.10), (0, 1.16), (0.55, 1.10), (1, 0.98), (1, 0.40))]
        self.part.tube(frame, 0.030, 8, "gilt", smooth=True)
        for side in (-1, 1):
            self.part.tube((at(0.31 * side, -0.28, 0.78), at(0.35 * side, 0.0, 0.70), at(0.34 * side, 0.24, 0.68), at(0.33 * side, 0.26, 0.42)), 0.025, 8, "gilt", smooth=True)
            for ahead in (-0.27, 0.28):
                self.part.tube((at(0.29 * side, ahead, 0.40), at(0.33 * side, ahead * 1.10, 0.22), at(0.30 * side, ahead * 1.05, 0.0)), 0.024, 8, "gilt", smooth=True)

    def cushion(self, center, right, forward, width, depth, height, material, upright=None, back=None):
        rounded = 0.72
        if upright:
            first, second, third, sizes = right, Vector((0, 0, 1)), back, (width, upright, height)
            center = center + Vector((0, 0, upright / 2))
        else:
            first, second, third, sizes = right, forward, Vector((0, 0, 1)), (width, depth, height)
        rings = ((0, rounded), (0.25, 1.0), (0.75, 1.0), (1, rounded))
        count = 20
        corners = []
        for share, grown in rings:
            for step in range(count):
                angle = 2 * math.pi * step / count
                c, s = math.cos(angle), math.sin(angle)
                along, across = math.copysign(abs(c) ** 0.45, c), math.copysign(abs(s) ** 0.45, s)
                corners.append(center + first * along * sizes[0] / 2 * grown + second * across * sizes[1] / 2 * grown + third * sizes[2] * (share if not upright else share - 0.5))
        faces = [(ring * count + step, ring * count + (step + 1) % count, (ring + 1) * count + (step + 1) % count, (ring + 1) * count + step) for ring in range(len(rings) - 1) for step in range(count)]
        faces += [tuple(reversed(range(count))), tuple((len(rings) - 1) * count + step for step in range(count))]
        self.part.solid(corners, faces, material, smooth=True)
