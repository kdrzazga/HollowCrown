import math

from panda3d.core import BitMask32, CollisionCapsule, CollisionNode, Point3


class LaidBody:
    def __init__(self, character, pose, marker, level, lighting):
        self.character = character
        self.actor = character.actor
        self.level = level
        self.length, self.thickness = 1.60, 0.16
        self.feet = marker.getPos(level.root)
        self.heading = marker.getH(level.root)
        character.lie(pose)
        self.actor.setPosHpr(self.feet, (self.heading, -90, 0))
        self.settle()
        self.middle = self.feet + self.along(self.length / 2)
        lighting.light(self.actor, self.middle)
        self.obstacle = self.create_obstacle()

    def along(self, distance):
        turn = math.radians(self.heading)
        return Point3(-math.sin(turn) * distance, math.cos(turn) * distance, self.thickness)

    def settle(self):
        self.actor.update(force=True)
        lowest, _ = self.actor.getTightBounds(self.level.root)
        self.actor.setZ(self.actor.getZ() + self.feet.z - lowest.z)

    def create_obstacle(self):
        node = CollisionNode(self.character.name)
        node.addSolid(CollisionCapsule(self.feet + self.along(0.1), self.feet + self.along(self.length - 0.1), self.thickness))
        node.setIntoCollideMask(self.level.people_mask)
        node.setFromCollideMask(BitMask32.allOff())
        return self.level.solids.attachNewNode(node)

    def remove(self):
        self.actor.cleanup()
