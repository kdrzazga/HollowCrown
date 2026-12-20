import math

from panda3d.core import BitMask32, CollisionCapsule, CollisionNode


class Bystander:
    def __init__(self, character, marker, level, lighting):
        self.character = character
        self.actor = character.actor
        self.level = level
        self.lighting = lighting
        self.place = marker.getPos(level.root)
        self.heading = marker.getH(level.root)
        self.turn_pace = 3.0
        self.present = False
        self.obstacle = self.create_obstacle()
        self.actor.hide()

    def create_obstacle(self):
        node = CollisionNode(self.character.name)
        node.addSolid(CollisionCapsule(0, 0, 0.35, 0, 0, 1.35, 0.28))
        node.setIntoCollideMask(self.level.people_mask)
        node.setFromCollideMask(BitMask32.allOff())
        obstacle = self.level.solids.attachNewNode(node)
        obstacle.setPos(self.place)
        obstacle.stash()
        return obstacle

    def stand_at(self, marker):
        self.place, self.heading = marker.getPos(self.level.root), marker.getH(self.level.root)
        self.character.set_gait("idle")

    def step_aside(self):
        self.obstacle.stash()

    def appear(self):
        self.present = True
        self.obstacle.unstash()
        self.actor.show()
        self.advance(0.0)

    def leave(self):
        self.present = False
        self.obstacle.stash()
        self.actor.hide()

    def distance_to(self, place):
        return (place - self.place).getXy().length()

    def bearing(self, place):
        offset = place - self.place
        return (math.degrees(math.atan2(-offset.x, offset.y)) - self.heading + 180) % 360 - 180

    def move(self, gait):
        if self.character.gait != gait:
            self.character.set_gait(gait)

    def advance(self, dt, watched=None):
        if not self.present:
            return
        if watched:
            self.heading += self.bearing(watched) * min(1.0, self.turn_pace * dt)
        self.character.advance(dt)
        self.place += self.actor.getQuat().xform(self.character.step)
        self.actor.setPos(self.place)
        self.actor.setH(self.heading + 180)
        self.obstacle.setPos(self.place)
        self.lighting.light(self.actor, self.place)

    def remove(self):
        self.actor.cleanup()
