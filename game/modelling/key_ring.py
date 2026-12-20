import math

from mathutils import Vector


class KeyRing:
    def __init__(self, part, marker, nail):
        self.part = part
        self.marker = marker
        self.nail = nail

    def build(self):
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

    def place_markers(self):
        x, wall, height = self.nail
        self.marker("KeyRing", (x, wall + 0.040, height - 0.060))
        self.marker("Keys", (x, wall + 0.15, height - 0.12))
