from panda3d.core import BitMask32, CollisionCapsule, CollisionNode, Point3, Vec3

from game.combatant import Blow, Combatant
from game.walker import Walker


class Enemy(Combatant):
    def __init__(self, character, marker, level, health, blows, shape, tall):
        super().__init__(character, health, blows)
        self.level = level
        self.tall = tall
        self.heading = marker.getH(level.root)
        self.walker = Walker(level, marker.getPos(level.root), tall)
        self.obstacle = self.create_obstacle(shape)
        self.rival = None
        self.rest = 0.0
        self.attack_rest, self.extra_rest = 2.1, 0.8
        self.hurt_rest, self.stagger_rest = 0.35, 1.2
        self.surprise = 0.0
        self.near = 1.35
        self.waiting_distance = 2.5
        self.running_distance = 3.0
        self.turn_pace = 9.0
        self.walking_angle = 65.0
        self.attack_angle = 22.0
        self.unaware_factor = 3.0
        self.lean_share = 1.0
        self.width = 0.36
        self.height = 1.80 if tall else 0.95
        self.shut_in = False
        self.loose = False
        self.pinned = False
        self.alarmed = False
        self.dominated = False
        self.side = "rebels"
        self.seeing_distance, self.seeing_half_angle = 7.0, 70.0
        self.visible_distance = 40.0
        self.tracking_distance = 0.0
        self.spreading_pace = 8.0
        self.route = []
        self.route_found = False
        self.route_interval, self.route_age = 1.2, 1.2
        self.arrival = 0.40
        self.look_interval, self.since_look = 0.25, 1.0
        self.path_clear = False
        self.settled_time, self.still = 4.0, 0.0
        self.place_actor()

    def create_obstacle(self, shape):
        node = CollisionNode(self.character.name)
        node.addSolid(shape)
        node.setIntoCollideMask(self.level.people_mask)
        node.setFromCollideMask(BitMask32.allOff())
        return self.level.solids.attachNewNode(node)

    @property
    def place(self):
        return self.walker.place

    @property
    def facing(self):
        return self.heading

    @property
    def settled(self):
        return self.still > self.settled_time

    def lie_dead(self, from_behind):
        self.health = 0.0
        self.alarmed = True
        self.still = self.settled_time * 2
        self.obstacle.stash()
        self.character.lie_dead(from_behind)
        self.walker.move(self.actor.getQuat().xform(self.character.step))
        self.place_actor()
        self.character.drop_weapon()
        for dropped in self.character.dropped.values():
            dropped.advance(dropped.fall_time)

    def place_actor(self):
        self.actor.setPos(self.place)
        self.actor.setHpr(self.heading + 180, self.recoil.lean * self.lean_share, 0)
        self.obstacle.setPos(self.place)
        self.obstacle.setH(self.heading + 180)

    def start_anywhere(self, share):
        self.character.advance(0.0)
        clip = self.character.current_clip
        last = self.character.last_frame(clip)
        self.character.control(clip).pose(int(share * last))
        self.character.control(clip).loop(False, 0, last)

    def rest_for(self, seconds):
        self.rest = max(self.rest, seconds)

    def stagger(self):
        self.drop_action()
        self.rest_for(self.stagger_rest)
        self.recoil.hit(10)

    def drop_action(self):
        if not self.character.falling:
            self.character.interrupt()
            self.character.action = None

    def receive(self, blow, attacker):
        windows = self.character.open_windows
        if "evade" in windows:
            return
        blocked = "block" in windows and self.guards_against(attacker) and not blow.heavy and not blow.tricky
        factor = self.blocked_share if blocked else 1.0 if self.rival else self.unaware_factor
        self.lose_health(blow.damage * factor, attacker)
        if not self.alive:
            self.obstacle.stash()
        elif blow.heavy:
            self.character.knock_down(from_behind=self.struck_from_behind(attacker))
        elif not blocked and "hit" not in windows:
            self.drop_action()
            self.rest_for(self.hurt_rest)

    def crush(self):
        super().crush()
        self.pinned = True
        self.obstacle.stash()

    def advance(self, dt, rival, battle):
        self.rest = max(0.0, self.rest - dt)
        self.surprise = max(0.0, self.surprise - dt)
        self.rival = rival
        if self.exposed:
            self.act(dt, battle)
        self.character.advance(dt)
        if not self.pinned:
            self.walker.move(self.actor.getQuat().xform(self.character.step) + self.elbow_room(dt, battle))
        self.recoil.advance(dt)
        self.place_actor()
        self.still = 0.0 if self.alive else self.still + dt

    def act(self, dt, battle):
        self.character.set_gait("idle")
        if not self.rival:
            self.lower_weapon()
            return
        self.ready_weapon()
        target = self.rival.place
        if self.character.action:
            if "hit" not in self.character.open_windows:
                self.turn_to(target, dt / 2)
            return
        if self.surprise:
            self.turn_to(target, dt)
            return
        self.look_ahead(target, dt, battle)
        distance = self.distance_to(target)
        chosen = battle.may_attack(self)
        if self.path_clear and distance < (self.near if chosen else self.waiting_distance):
            self.turn_to(target, dt)
            if chosen and not self.rest and abs(self.bearing(target)) < self.attack_angle:
                self.attack(distance, battle)
            return
        self.walk_to(self.next_place(target, dt, battle), distance, dt)

    def ready_weapon(self):
        self.character.armed = True

    def lower_weapon(self):
        self.character.armed = self.character.armed and bool(self.character.action)

    def look_ahead(self, target, dt, battle):
        self.since_look += dt
        if self.since_look > self.look_interval:
            self.since_look = battle.chance.uniform(0.0, 0.05)
            self.path_clear = abs(target.z - self.place.z) < 1.0 and battle.sight.walkable(self.place, target, self.tall)
        if self.distance_to(target) > self.near and self.stair_step(target, battle):
            self.path_clear = False

    def stair_step(self, target, battle):
        return battle.stairway.next_step(self.place, target) if battle.stairway else None

    def next_place(self, target, dt, battle):
        step = self.stair_step(target, battle)
        if step:
            self.route = []
            self.route_age = self.route_interval
            return step
        if self.path_clear:
            self.route = []
            self.route_age = self.route_interval
            return target
        self.route_age += dt
        if self.route_age > self.route_interval:
            self.route_age = 0.0
            self.route = battle.pathways[self.tall].route(self.place, target)
            self.route_found = bool(self.route)
        while self.route and self.distance_to(self.route[0]) < self.arrival:
            self.route.pop(0)
        if self.route:
            return self.route[0]
        return target if self.route_found else None

    def walk_to(self, place, distance, dt):
        if place is None:
            return
        self.turn_to(place, dt)
        if abs(self.bearing(place)) < self.walking_angle:
            self.character.set_gait("run" if distance > self.running_distance else "walk")

    def turn_to(self, place, dt):
        self.heading += self.bearing(place) * min(1.0, self.turn_pace * dt)

    @property
    def needs_room(self):
        return self.rival is not None

    def elbow_room(self, dt, battle):
        push = Vec3(0)
        if not self.needs_room or not self.alive:
            return push
        room = self.width * 2
        for other in battle.everyone:
            if other is self or not other.exposed:
                continue
            offset = Vec3(self.place - other.place)
            offset.z = 0
            distance = offset.length()
            if 0.01 < distance < room:
                push += offset / distance * (room - distance) * min(1.0, self.spreading_pace * dt)
        return push

    def attack(self, distance, battle):
        self.character.perform(battle.chance.choice(self.attacks_at(distance)))
        self.rest = self.attack_rest + battle.chance.uniform(0.0, self.extra_rest)

    def attacks_at(self, distance):
        return list(self.blows)

    def notices(self, stranger, sight):
        if not stranger.alive or not stranger.threatening or self.distance_to(stranger.place) > self.seeing_distance:
            return False
        return abs(self.bearing(stranger.place)) < self.seeing_half_angle and sight.sees(self.place, stranger.place)

    def knows(self, rival):
        return True

    def foresee_attack(self, hero, chance):
        return

    def remove(self):
        self.walker.remove()
        self.actor.cleanup()


class SwordBearer:
    def ready_weapon(self):
        if not self.character.armed and not self.character.action:
            self.character.toggle_sword()


class PostKeeper:
    def keep_this_post(self):
        self.post, self.post_heading = Point3(self.place), self.heading
        self.post_reach = 0.5
        self.haste = 0.0

    def march(self, place, dt, battle):
        self.look_ahead(place, dt, battle)
        self.walk_to(self.next_place(place, dt, battle), self.distance_to(place), dt)

    def keep_post(self, dt, battle):
        if self.distance_to(self.post) > self.post_reach:
            self.look_ahead(self.post, dt, battle)
            self.walk_to(self.next_place(self.post, dt, battle), self.haste, dt)
        else:
            self.heading += ((self.post_heading - self.heading + 180) % 360 - 180) * min(1.0, self.turn_pace * dt)


class Rebel(Enemy):
    def __init__(self, character, marker, level):
        blows = {"swing": Blow(20, 1.60, 60), "smash": Blow(28, 1.60, 30), "jab": Blow(14, 1.65, 25)}
        super().__init__(character, marker, level, 45.0, blows, CollisionCapsule(0, 0, 0.35, 0, 0, 1.45, 0.28), tall=True)
        self.blocking_distance = 2.4
        self.blocking_chance = 0.3

    def knows(self, rival):
        return self.alarmed or rival is self.rival

    def foresee_attack(self, hero, chance):
        ready = self.rival is hero and self.exposed and not self.character.action
        if ready and self.distance_to(hero.place) < self.blocking_distance and chance.random() < self.blocking_chance:
            self.character.perform("block")


class BribedGuard(SwordBearer, Rebel):
    def __init__(self, character, marker, level):
        super().__init__(character, marker, level)
        self.full_health = self.health = 90.0
        self.blows = {"cut": Blow(26, 1.70, 60), "thrust": Blow(26, 1.85, 25), "lunge": Blow(38, 2.25, 25, heavy=True)}
        self.height = 1.62
        self.blocking_chance = 0.45

    def lower_weapon(self):
        return


class Sentry(PostKeeper, BribedGuard):
    def __init__(self, character, marker, level):
        super().__init__(character, marker, level)
        self.full_health = self.health = 70.0
        self.height = 1.75
        self.keep_this_post()
        self.watched = None

    def notices(self, stranger, sight):
        return False

    def spots(self, hero, sight):
        if not self.exposed or not hero.alive or hero.concealed or self.distance_to(hero.place) > self.seeing_distance:
            return False
        return abs(self.bearing(hero.place)) < self.seeing_half_angle and sight.sees(self.place, hero.place)

    def lower_weapon(self):
        if self.character.armed and not self.character.action:
            self.character.toggle_sword()

    def act(self, dt, battle):
        super().act(dt, battle)
        if self.rival or self.character.action:
            return
        if self.watched is not None:
            self.turn_to(self.watched, dt)
        else:
            self.keep_post(dt, battle)

    def hurry_to(self, marker):
        root = self.level.root
        self.post, self.post_heading = marker.getPos(root), marker.getH(root)
        self.haste = self.running_distance * 2

    def stand_down(self):
        self.alarmed = False
        self.watched = None


class Dog(Enemy):
    def __init__(self, character, marker, level):
        blows = {"bite": Blow(14, 1.55, 40), "maul": Blow(20, 1.55, 40), "pounce": Blow(16, 1.60, 35)}
        super().__init__(character, marker, level, 50.0, blows, CollisionCapsule(0, -0.45, 0.50, 0, 0.35, 0.50, 0.25), tall=False)
        self.side = "wild"
        self.near = 1.95
        self.biting_distance = 1.45
        self.attack_rest = 1.2
        self.lean_share = 0.3
        self.width = 0.42
        self.unaware_factor = 1.0

    def attacks_at(self, distance):
        return ["pounce"] if distance > self.biting_distance else ["bite", "bite", "maul"]


class RebelDog(Dog):
    def __init__(self, character, marker, level):
        super().__init__(character, marker, level)
        self.side = "rebels"
        self.loose = True
        self.seeing_distance, self.seeing_half_angle = 8.0, 100.0
