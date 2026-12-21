import math

from panda3d.core import BitMask32, CollisionHandlerPusher, CollisionHandlerQueue, CollisionNode, CollisionRay, CollisionSphere, CollisionTraverser, Point3


class Walker:
    def __init__(self, level, place, tall):
        self.level = level
        self.radius = 0.30
        self.step_height = 0.45
        self.longest_move = 0.10
        self.gravity = 9.8
        self.jump_height = 0.75
        self.longest_drop = 4.0
        self.may_drop = False
        self.rise_speed = 0.0
        self.airborne = False
        self.body = level.root.attachNewNode("walker")
        self.body.setPos(place)
        self.pusher = CollisionHandlerPusher()
        self.pusher.setHorizontal(True)
        self.head_height = 1.50
        self.walls = CollisionTraverser("walker-walls")
        self.add_sphere(self.step_height + self.radius)
        if tall:
            self.add_sphere(self.head_height)
        self.floors = CollisionHandlerQueue()
        self.ground = CollisionTraverser("walker-ground")
        self.ground.addCollider(self.add_probe(CollisionRay(0, 0, self.step_height + 0.1, 0, 0, -1)), self.floors)

    def add_sphere(self, height):
        sphere = self.add_probe(CollisionSphere(0, 0, height, self.radius))
        self.pusher.addCollider(sphere, self.body)
        self.walls.addCollider(sphere, self.pusher)

    def add_probe(self, solid):
        node = CollisionNode("walker")
        node.addSolid(solid)
        node.setFromCollideMask(self.level.solid_mask)
        node.setIntoCollideMask(BitMask32.allOff())
        return self.body.attachNewNode(node)

    @property
    def place(self):
        return self.body.getPos()

    def move(self, step):
        step.z = 0
        length = step.length()
        if length < 1e-5:
            return
        pieces = math.ceil(length / self.longest_move)
        for _ in range(pieces):
            self.move_once(step / pieces)

    def jump(self):
        if not self.airborne:
            self.airborne = True
            self.rise_speed = math.sqrt(2 * self.gravity * self.jump_height)

    def fall(self, dt):
        if not self.airborne:
            return
        self.rise_speed -= self.gravity * dt
        self.body.setZ(self.place.z + self.rise_speed * dt)
        floor = self.floor_below()
        if self.rise_speed < 0 and self.place.z <= floor:
            self.body.setZ(floor)
            self.airborne = False

    def floor_below(self):
        self.ground.traverse(self.level.solids)
        return max((hit.getSurfacePoint(self.level.root).z for hit in self.floors.getEntries()), default=-math.inf)

    def move_once(self, step):
        before = Point3(self.place)
        self.body.setPos(before + step)
        self.walls.traverse(self.level.solids)
        if self.airborne:
            return
        floor = self.floor_below()
        drop = before.z - floor
        if self.may_drop and self.step_height < drop < self.longest_drop:
            self.airborne, self.rise_speed = True, 0.0
        elif abs(drop) > self.step_height:
            self.body.setPos(before)
        else:
            self.body.setZ(floor)

    def remove(self):
        self.body.removeNode()
