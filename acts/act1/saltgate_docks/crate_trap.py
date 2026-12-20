import math

from panda3d.core import Point3, Vec3

from game.lever import Lever


class TrapCrate:
    def __init__(self, level, marker, shift, turn, hop):
        self.name = f"Solid_{marker.getName()}"
        self.shift = Vec3(*shift)
        self.turn = Vec3(*turn)
        self.hop = hop
        self.hanging = marker.getPos(level.root)
        self.pivot = level.root.attachNewNode("trap-crate")
        self.pivot.setPos(self.hanging)
        level.part(self.name).wrtReparentTo(self.pivot)
        self.solids = level.solids.attachNewNode("trap-crate")
        self.solids.setPos(self.hanging)
        level.solids_of(self.name).wrtReparentTo(self.solids)

    def place(self, drop, tumble):
        leap = self.hop * math.sin(math.pi * tumble)
        self.pivot.setPos(self.hanging + self.shift * tumble + Vec3(0, 0, leap - drop))
        self.pivot.setHpr(self.turn * tumble)
        self.solids.setPosHpr(self.pivot.getPos(), self.pivot.getHpr())


class Rope:
    def __init__(self, level):
        self.level = level
        self.swing_decay, self.swing_pace = 2.2, 4.5
        self.near, self.far, self.end = (self.point(name) for name in ("TrapRopeNear", "TrapRopeFar", "TrapRopeEnd"))
        hook = self.point("TrapHook")
        self.load_length = self.near.z - hook.z
        self.span_length = (self.far - self.near).length()
        self.tail_length = self.far.z - self.end.z
        self.load = self.hang("Decor_TrapRopeLoad", Point3(hook.x, hook.y, self.near.z))
        self.span = self.hang("Decor_TrapRopeSpan", self.near, self.far)
        self.tail = self.hang("Decor_TrapRopeTail", Point3(self.end.x, self.end.y, self.far.z))
        self.far_bend = level.part("Decor_TrapRopeFarBend")
        self.since_loose = 0.0

    def point(self, name):
        return self.level.marker(name).getPos(self.level.root)

    def hang(self, part, top, towards=None):
        pivot = self.level.root.attachNewNode("rope")
        pivot.setPos(top)
        if towards:
            pivot.lookAt(self.level.root, towards)
        self.level.part(part).wrtReparentTo(pivot)
        return pivot

    def pay_out(self, drop, dt):
        self.load.setSz((self.load_length + drop) / self.load_length)
        if drop < self.tail_length:
            self.tail.setSz(1 - drop / self.tail_length)
            return
        self.tail.hide()
        self.far_bend.hide()
        self.span.setSy(max(0.1, 1 - (drop - self.tail_length) / self.span_length))
        self.since_loose += dt
        swing = math.exp(-self.swing_decay * self.since_loose) * math.cos(self.swing_pace * self.since_loose)
        self.span.setP(-90 * (1 - swing))


class CrateTrap:
    def __init__(self, level):
        self.level = level
        self.gravity = 9.8
        self.half_width = 1.1
        self.body_width = 0.28
        self.tumble_time = 0.45
        self.lever = Lever(level, "TrapLever", "Decor_TrapLeverHandle")
        self.load = level.marker("TrapLoad").getPos(level.root)
        self.rope = Rope(level)
        self.deck = level.root.attachNewNode("trap-deck")
        level.part("Solid_TrapDeck").wrtReparentTo(self.deck)
        level.part("Decor_TrapSlings").wrtReparentTo(self.deck)
        self.solids = level.solids.attachNewNode("trap-deck")
        level.solids_of("Solid_TrapDeck").reparentTo(self.solids)
        tumbles = (
            ((-0.04, -0.05, 0), (-7, 0, 0), 0.16),
            ((0.05, -0.04, 0), (9, 0, 0), 0.10),
            ((-0.05, 0.04, 0), (5, 0, 0), 0.12),
            ((0.04, 0.05, 0), (-10, 0, 0), 0.08),
            ((0.06, -0.02, 0), (34, 0, 0), 0.34),
        )
        self.crates = [TrapCrate(level, level.marker(f"TrapCrate_{number}"), *tumble) for number, tumble in enumerate(tumbles, 1)]
        self.drop, self.speed = 0.0, 0.0
        self.since_landing = 0.0
        self.on_land = None
        self.crushed = set()

    @property
    def landing(self):
        return Point3(self.load.x, self.load.y, 0)

    @property
    def detours(self):
        return [marker.getPos(self.level.root) for marker in self.level.markers("Detour")]

    def while_fallen(self, work):
        self.drop, self.since_landing = self.load.z, self.tumble_time
        self.place()
        work()
        self.drop, self.since_landing = 0.0, 0.0
        self.place()

    @property
    def landed(self):
        return self.drop >= self.load.z

    def advance(self, dt, people):
        self.lever.advance(dt)
        if not self.lever.down or self.since_landing >= self.tumble_time:
            if self.lever.down:
                self.rope.pay_out(self.drop, dt)
            return
        if self.landed:
            self.since_landing = min(self.tumble_time, self.since_landing + dt)
        else:
            self.fall(dt)
            self.crush(people)
        self.place()
        self.rope.pay_out(self.drop, dt)

    def fall(self, dt):
        self.speed += self.gravity * dt
        self.drop = min(self.load.z, self.drop + self.speed * dt)
        if self.landed and self.on_land:
            self.place()
            self.on_land()

    def crush(self, people):
        for person in people:
            if person.alive and self.falls_on(person):
                person.crush()
                self.crushed.add(person)

    def falls_on(self, person):
        place = person.place
        reach = self.half_width + self.body_width
        beneath = abs(place.x - self.load.x) < reach and abs(place.y - self.load.y) < reach
        return beneath and place.z - 0.5 < self.load.z - self.drop < place.z + person.height

    def place(self):
        self.deck.setZ(-self.drop)
        self.solids.setZ(-self.drop)
        for crate in self.crates:
            crate.place(self.drop, self.since_landing / self.tumble_time)
