import math

from panda3d.core import (
    BitMask32,
    CollisionHandlerPusher,
    CollisionHandlerQueue,
    CollisionNode,
    CollisionRay,
    CollisionSphere,
    CollisionTraverser,
    Point3,
    Vec3,
)


class Player:
    def __init__(self, level):
        self.level = level
        self.run_speed = 3.2
        self.walk_speed = 1.2
        self.crouch_speed = 0.8
        self.standing_height = 1.80
        self.crouched_height = 1.22
        self.eye_drop = 0.10
        self.radius = 0.30
        self.step_height = 0.40
        self.acceleration = 12.0
        self.air_acceleration = 3.0
        self.jump_height = 0.75
        self.shortest_flight = 0.12
        self.rising_gap = 0.001
        self.since_grounded = 0.0
        self.crouch_pace = 3.5
        self.eye_pace = 12.0
        self.farthest_tilt = 85.0
        self.gravity = 9.8
        self.longest_move = 0.04
        self.footing_interval = 0.5

        self.body = level.root.attachNewNode("player")
        self.height = self.standing_height
        self.velocity = Vec3(0)
        self.fall_speed = 0.0
        self.landing_speed = 0.0
        self.heading = 0.0
        self.tilt = 0.0
        self.grounded = True
        self.pace = 1.0
        self.carry = Vec3(0)
        self.eye_height = 0.0
        self.footings = []
        self.since_footing = 0.0
        self.build_collisions()

    def build_collisions(self):
        self.walls = CollisionTraverser("walls")
        self.pusher = CollisionHandlerPusher()
        self.pusher.setHorizontal(True)
        self.legs = self.add_sphere("legs", self.step_height + self.radius)
        self.head = self.add_sphere("head", self.height - self.radius)
        self.probes = CollisionTraverser("probes")
        self.below = self.add_ray("below", -1)
        self.above = self.add_ray("above", 1)

    def add_sphere(self, name, height):
        node = self.probe_node(name, CollisionSphere(0, 0, 0, self.radius), self.level.solid_mask | self.level.people_mask)
        sphere = self.body.attachNewNode(node)
        sphere.setZ(height)
        self.pusher.addCollider(sphere, self.body)
        self.walls.addCollider(sphere, self.pusher)
        return sphere

    def add_ray(self, name, direction):
        node = self.probe_node(name, CollisionRay(0, 0, 0, 0, 0, direction), self.level.solid_mask)
        ray = self.body.attachNewNode(node)
        ray.setZ(self.step_height + 0.1)
        hits = CollisionHandlerQueue()
        self.probes.addCollider(ray, hits)
        return hits

    def probe_node(self, name, solid, mask):
        node = CollisionNode(name)
        node.addSolid(solid)
        node.setFromCollideMask(mask)
        node.setIntoCollideMask(BitMask32.allOff())
        return node

    def place(self, marker):
        self.body.setPos(marker.getPos(self.level.root))
        self.heading = marker.getH(self.level.root)
        self.velocity = Vec3(0)
        self.fall_speed = 0.0
        self.footings = [self.body.getPos()]
        self.eye_height = self.body.getZ() + self.height - self.eye_drop

    def advance(self, dt, intent):
        self.look(intent)
        self.probe()
        self.change_height(dt, intent.crouched)
        self.steer(dt, intent)
        moves = max(1, math.ceil((max(self.velocity.length(), abs(self.fall_speed)) * dt + self.carry.length()) / self.longest_move))
        for _ in range(moves):
            self.move(dt / moves, self.carry / moves)
        self.carry = Vec3(0)
        self.since_grounded = 0.0 if self.grounded else self.since_grounded + dt
        self.remember_footing(dt)
        self.follow_with_eyes(dt)

    def look(self, intent):
        self.heading = (self.heading + intent.turn) % 360
        self.tilt = max(-self.farthest_tilt, min(self.farthest_tilt, self.tilt + intent.tilt))

    @property
    def airborne(self):
        return self.since_grounded > self.shortest_flight

    def jump(self):
        if self.grounded and not self.crouched:
            self.fall_speed = -math.sqrt(2 * self.gravity * self.jump_height)
            self.grounded = False
            self.since_grounded = self.shortest_flight

    @property
    def crouched(self):
        return self.height < self.standing_height - 0.05

    def change_height(self, dt, wants_crouch):
        wanted = self.crouched_height if wants_crouch else min(self.standing_height, max(self.crouched_height, self.headroom()))
        step = self.crouch_pace * dt
        self.height += max(-step, min(step, wanted - self.height))
        self.head.setZ(self.height - self.radius)

    def headroom(self):
        ceiling = min((self.hit_height(hit) for hit in self.above.getEntries()), default=math.inf)
        return ceiling - self.body.getZ() - 0.02

    def steer(self, dt, intent):
        wish = Vec3(intent.aside, intent.forward, 0)
        if wish.lengthSquared() > 1:
            wish.normalize()
        speed = self.crouch_speed if self.crouched else self.walk_speed if intent.quiet else self.run_speed
        turn = math.radians(self.heading)
        wish = Vec3(wish.x * math.cos(turn) - wish.y * math.sin(turn), wish.x * math.sin(turn) + wish.y * math.cos(turn), 0) * speed * self.pace
        acceleration = self.acceleration if self.grounded else self.air_acceleration
        self.velocity += (wish - self.velocity) * min(1.0, acceleration * dt)

    def move(self, dt, carry):
        self.body.setPos(self.body.getPos() + self.velocity * dt + carry)
        self.walls.traverse(self.level.solids)
        self.probe()
        self.settle(dt)

    def probe(self):
        self.probes.traverse(self.level.solids)

    def hit_height(self, hit):
        return hit.getSurfacePoint(self.level.root).z

    def settle(self, dt):
        floor = max((self.hit_height(hit) for hit in self.below.getEntries()), default=-math.inf)
        feet = self.body.getZ()
        reach = self.step_height if self.grounded else -self.rising_gap if self.fall_speed < 0 else 0.0
        self.fall_speed += self.gravity * dt
        if self.fall_speed < 0 and -self.fall_speed * dt > self.headroom() - self.height:
            self.fall_speed = 0.0
        if feet - self.fall_speed * dt <= floor or floor >= feet - reach:
            if not self.grounded:
                self.landing_speed = max(self.landing_speed, self.fall_speed)
            self.body.setZ(floor)
            self.fall_speed = 0.0
            self.grounded = True
        else:
            self.body.setZ(feet - self.fall_speed * dt)
            self.grounded = False

    def remember_footing(self, dt):
        self.since_footing += dt
        if self.grounded and self.since_footing >= self.footing_interval:
            self.since_footing = 0.0
            self.footings = [*self.footings[-2:], self.body.getPos()]

    def return_to_footing(self):
        self.body.setPos(Point3(self.footings[0]))
        self.velocity = Vec3(0)
        self.fall_speed = 0.0
        self.grounded = True
        self.eye_height = self.body.getZ() + self.height - self.eye_drop

    def follow_with_eyes(self, dt):
        wanted = self.body.getZ() + self.height - self.eye_drop
        self.eye_height += (wanted - self.eye_height) * min(1.0, self.eye_pace * dt) if self.grounded else wanted - self.eye_height

    @property
    def eyes(self):
        return Point3(self.body.getX(), self.body.getY(), self.eye_height)

    @property
    def smooth_feet(self):
        return self.eye_height - self.height + self.eye_drop

    def remove(self):
        self.body.removeNode()
