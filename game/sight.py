import math

from panda3d.core import BitMask32, CollisionHandlerQueue, CollisionNode, CollisionSegment, CollisionTraverser, Point3, Vec3


class Sight:
    def __init__(self, level):
        self.level = level
        self.chest_height = 0.95
        self.knee_height = 0.55
        self.head_height = 1.60
        self.half_width = 0.27
        self.shoulders = -self.half_width, self.half_width
        self.ways_searched = 6
        self.segment = CollisionSegment(0, 0, 0, 0, 1, 0)
        node = CollisionNode("sight")
        node.addSolid(self.segment)
        node.setFromCollideMask(level.solid_mask)
        node.setIntoCollideMask(BitMask32.allOff())
        self.hits = CollisionHandlerQueue()
        self.traverser = CollisionTraverser("sight")
        self.probe = level.root.attachNewNode(node)
        self.traverser.addCollider(self.probe, self.hits)

    def clear(self, start, end):
        self.segment.setPointA(Point3(start))
        self.segment.setPointB(Point3(end))
        self.traverser.traverse(self.level.solids)
        return not self.hits.getNumEntries()

    def first_hit(self, start, end):
        if self.clear(start, end):
            return Point3(end)
        self.hits.sortEntries()
        return self.hits.getEntry(0).getSurfacePoint(self.level.root)

    def sees(self, start, end):
        raised = Vec3(0, 0, self.chest_height)
        return self.clear(start + raised, end + raised)

    def walkable(self, start, end, tall):
        return self.fits(start, end, tall, self.shoulders)

    def squeezable(self, start, end, tall):
        return False

    def heights_along(self, path, tall):
        return (self.knee_height, self.head_height) if tall else (self.knee_height,)

    def fits(self, start, end, tall, shoulders):
        path = Vec3(end - start)
        aside = Vec3(-path.y, path.x, 0)
        if not aside.normalize():
            return True
        heights = self.heights_along(path, tall)
        shifts = [Vec3(0, 0, height) + aside * side for height in heights for side in shoulders]
        return all(self.clear(start + shift, end + shift) for shift in shifts)


class CarefulSight(Sight):
    def __init__(self, level):
        super().__init__(level)
        self.shoulders = -self.half_width, 0.0, self.half_width
        self.bench, self.low_shelf, self.high_shelf = 0.43, 0.50, 1.50
        self.ways_searched = 18
        self.level_ground, self.stride, self.tallest_step = 0.50, 0.30, 0.45

    def squeezable(self, start, end, tall):
        return self.fits(start, end, tall, (0.0,))

    def heights_along(self, path, tall):
        heights = super().heights_along(path, tall)
        if abs(path.z) > self.level_ground:
            return heights
        heights = *heights, self.bench, self.low_shelf
        return (*heights, self.high_shelf) if tall else heights

    def fits(self, start, end, tall, shoulders):
        if not super().fits(start, end, tall, shoulders):
            return False
        path = end - start
        return abs(path.z) < self.level_ground or self.has_footing(start, path)

    def has_footing(self, start, path):
        strides = math.ceil(path.getXy().length() / self.stride)
        reach = Vec3(0, 0, self.tallest_step)
        foot = Point3(start)
        for step in range(1, strides + 1):
            place = start + path * (step / strides)
            place.z = foot.z
            if self.clear(place + reach, place - reach):
                return False
            foot = self.first_hit(place + reach, place - reach)
        return abs(foot.z - start.z - path.z) < self.tallest_step
