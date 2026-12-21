import math

from panda3d.core import BitMask32, CollisionHandlerQueue, CollisionNode, CollisionSegment, CollisionTraverser, Point3, Quat, Vec3


class PlayerView:
    def __init__(self, camera, level, player, avatar):
        self.camera = camera
        self.level = level
        self.player = player
        self.avatar = avatar
        self.distance = 2.6
        self.shoulder = 0.45
        self.above = 0.12
        self.wall_gap = 0.22
        self.closest = 0.55
        self.group_distance = 3.5
        self.talk_distance, self.talk_height, self.talk_aim = 2.9, 1.50, 1.15
        self.outside = True
        self.build_probe()
        self.avatar.show_from_inside(not self.outside)

    def build_probe(self):
        self.segment = CollisionSegment(0, 0, 0, 0, 1, 0)
        node = CollisionNode("camera-path")
        node.addSolid(self.segment)
        node.setFromCollideMask(self.level.solid_mask)
        node.setIntoCollideMask(BitMask32.allOff())
        self.probe = self.level.root.attachNewNode(node)
        self.hits = CollisionHandlerQueue()
        self.traverser = CollisionTraverser("camera")
        self.traverser.addCollider(self.probe, self.hits)

    def switch(self):
        self.outside = not self.outside
        self.avatar.show_from_inside(not self.outside)
        self.avatar.place()
        self.follow()

    def follow(self):
        turn = Quat()
        turn.setHpr((self.player.heading, self.player.tilt, 0))
        eyes = self.player.eyes
        place = self.place_behind(eyes, turn) if self.outside else eyes
        self.camera.setPos(self.level.root, place)
        self.camera.setQuat(self.level.root, turn)
        if self.outside and (place - eyes).length() < self.closest:
            self.avatar.character.actor.hide()
        else:
            self.avatar.character.actor.show()

    def watch_talk(self, partner, turn, company):
        if not self.outside:
            self.switch()
        near = self.player.body.getPos()
        self.camera.setPos(self.level.root, self.talk_place(partner, turn, company))
        self.camera.lookAt(self.level.root, (near + partner) / 2 + Vec3(0, 0, self.talk_aim))
        if company:
            self.center_on([near, *company])
        self.avatar.character.actor.show()

    def watch_shot(self, eye, aim):
        if not self.outside:
            self.switch()
        self.camera.setPos(self.level.root, eye)
        self.camera.lookAt(self.level.root, aim)
        self.avatar.character.actor.show()

    def talk_place(self, partner, turn, company):
        near = self.player.body.getPos()
        along = Vec3(partner - near)
        along.z = 0
        along.normalize()
        eyes = (near + partner) / 2 + Vec3(0, 0, self.talk_height)
        distance = self.group_distance if company else self.talk_distance
        sides = [Quat(), Quat()]
        for side, angle in zip(sides, (-90 - turn, 90 + turn)):
            side.setFromAxisAngle(angle, Vec3(0, 0, 1))
        ways = [self.free_part(eyes, side.xform(along) * distance) for side in sides]
        return eyes + max(ways, key=lambda way: round(way.length(), 1))

    def center_on(self, places):
        seen = [self.camera.getRelativePoint(self.level.root, place) for place in places]
        bearings = [math.degrees(math.atan2(-place.x, place.y)) for place in seen]
        self.camera.setH(self.camera.getH() + (min(bearings) + max(bearings)) / 2)

    def place_behind(self, eyes, turn):
        return eyes + self.free_part(eyes, Vec3(turn.xform(Vec3(self.shoulder, -self.distance, self.above))))

    def free_part(self, eyes, path):
        wanted = eyes + path
        self.segment.setPointA(eyes)
        self.segment.setPointB(Point3(wanted + path / path.length() * self.wall_gap))
        self.traverser.traverse(self.level.solids)
        free = min(((hit.getSurfacePoint(self.level.root) - eyes).length() for hit in self.hits.getEntries()), default=path.length() + self.wall_gap)
        return path / path.length() * max(0.0, free - self.wall_gap)
