import math

from panda3d.core import BitMask32, CollisionCapsule, CollisionNode

from game.combatant import Recoil


class RebelLeader:
    def __init__(self, character, marker, level, lighting):
        self.character = character
        self.actor = character.actor
        self.level = level
        self.lighting = lighting
        self.place = marker.getPos(level.root)
        self.heading = marker.getH(level.root)
        self.width, self.height = 0.34, 1.60
        self.turn_pace = 3.0
        self.recoil = Recoil(self.actor)
        self.present = False
        self.obstacle = self.create_obstacle()
        self.actor.hide()

    def create_obstacle(self):
        node = CollisionNode("rebel-leader")
        node.addSolid(CollisionCapsule(0, 0, 0.35, 0, 0, 1.35, 0.28))
        node.setIntoCollideMask(self.level.people_mask)
        node.setFromCollideMask(BitMask32.allOff())
        obstacle = self.level.solids.attachNewNode(node)
        obstacle.setPos(self.place)
        obstacle.stash()
        return obstacle

    @property
    def dead(self):
        return self.character.dead

    @property
    def targets(self):
        return [self] if self.present and not self.dead else []

    def appear(self):
        self.present = True
        self.obstacle.unstash()
        self.lighting.light(self.actor, self.place)
        self.actor.show()
        self.advance(0.0)

    def bearing(self, place):
        offset = place - self.place
        return (math.degrees(math.atan2(-offset.x, offset.y)) - self.heading + 180) % 360 - 180

    def receive(self, blow, attacker):
        self.recoil.hit(blow.damage)
        self.obstacle.stash()
        self.character.die(from_behind=abs(self.bearing(attacker.place)) > 90)

    def advance(self, dt, watched=None):
        if not self.present:
            return
        if watched and not self.dead:
            self.heading += self.bearing(watched) * min(1.0, self.turn_pace * dt)
        self.character.advance(dt)
        self.recoil.advance(dt)
        if self.dead:
            self.place += self.actor.getQuat().xform(self.character.step)
        self.actor.setPos(self.place)
        self.actor.setH(self.heading + 180)

    def remove(self):
        self.actor.cleanup()
