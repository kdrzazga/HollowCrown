from panda3d.core import BitMask32, CollisionHandlerQueue, CollisionNode, CollisionSegment, CollisionTraverser, Point3, Vec3


class Sight:
    def __init__(self, level):
        self.level = level
        self.chest_height = 0.95
        self.knee_height = 0.55
        self.head_height = 1.60
        self.half_width = 0.27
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
        path = Vec3(end - start)
        aside = Vec3(-path.y, path.x, 0)
        if not aside.normalize():
            return True
        heights = (self.knee_height, self.head_height) if tall else (self.knee_height,)
        shifts = [Vec3(0, 0, height) + aside * side for height in heights for side in (-self.half_width, self.half_width)]
        return all(self.clear(start + shift, end + shift) for shift in shifts)
