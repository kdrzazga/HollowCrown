import random

from panda3d.core import Point3, Vec3

from game.archery import first_struck
from game.combatant import Blow
from game.fire_bolt import FireBolt
from game.follower import Follower


class FireSetter(Follower):
    def __init__(self, character, level, lighting, battle, places, targets, ignite):
        super().__init__(character, places["Mara"], level, lighting)
        self.battle = battle
        self.chance = random.Random(23)
        self.blow = Blow(45, 60, 180, tricky=True)
        self.shooting_range = 45.0
        self.chest = Vec3(0, 0, 1.1)
        self.aim_share = 0.6
        self.eyes = Vec3(0, 0, 1.6)
        self.friend_gap = 0.45
        self.elbow_room = 1.5
        self.supporting = False
        self.chosen, self.chosen_place = None, None
        self.since_shot, self.pause = 0.0, 0.0
        self.shortest_pause, self.longest_pause = 3.0, 6.0
        self.bolt_flying = False
        self.character.bolt.speed, self.character.bolt.reach = 38.0, 60.0
        self.places = {name: marker.getPos(level.root) for name, marker in places.items()}
        self.post = places["MaraPost"]
        self.targets = list(targets)
        self.ignite = ignite
        self.bolts = []
        self.watching = None
        self.noticing_distance = 12.0
        self.arrival_reach = 2.0
        self.loaded = True
        self.destination = None
        self.stage = self.stand
        self.appear()

    def attend(self, place):
        self.watching = place

    def support(self):
        self.supporting = True
        self.character.request("take_crossbow")

    def set_fire(self):
        if self.stage in (self.shoot, self.leave_orchard):
            return
        self.supporting, self.chosen = False, None
        self.character.bolt.put_away()
        self.bolt_flying = False
        self.stand_at(self.post)
        self.trail = []
        self.walker = None
        self.walking = False
        self.appear()
        self.stage = self.shoot

    def head_for(self, place):
        self.destination = Point3(place)
        self.trail = []
        self.character.request("stow_crossbow")
        self.set_out()
        self.stage = self.walk_away

    def stand(self, dt):
        if self.chosen and not self.chosen.alive:
            self.chosen = None
        watched = self.watching if self.watching and self.distance_to(self.watching) < self.noticing_distance else None
        self.watching = None
        self.advance(dt, self.chosen.place if self.chosen else watched)
        self.since_shot += dt
        self.watch_bolt()
        if self.supporting:
            self.cover(dt)

    def cover(self, dt):
        if self.chosen and not self.in_sight(self.chosen):
            self.chosen = None
        if self.chosen:
            self.lead_aim(dt)
        if self.character.action:
            return
        if not self.character.loaded:
            self.character.request("reload")
        elif self.chosen is None and self.since_shot > self.pause:
            self.chosen = self.choose_target()
            self.chosen_place = Point3(self.chosen.place) if self.chosen else None
        elif self.chosen and abs(self.bearing(self.chosen.place)) < 4 and self.line_of_fire_free(self.chosen):
            self.character.request("shoot")

    def lead_aim(self, dt):
        moved = (self.chosen.place - self.chosen_place) / dt if dt else Vec3(0)
        self.chosen_place = Point3(self.chosen.place)
        flight = (self.chosen.place - self.place).length() / self.character.bolt.speed
        self.character.bolt.target = Point3(self.chosen.place + self.aim_point(self.chosen) + moved * flight)

    def choose_target(self):
        seen = [enemy for enemy in self.battle.targets if enemy.side == "rebels" and self.distance_to(enemy.place) < self.shooting_range and self.line_of_fire_free(enemy)]
        return min(seen, key=lambda enemy: self.distance_to(enemy.place), default=None)

    def in_sight(self, enemy):
        return self.distance_to(enemy.place) < self.shooting_range and self.battle.sight.clear(self.place + self.eyes, enemy.place + self.aim_point(enemy))

    def line_of_fire_free(self, enemy):
        start, end = self.place + self.eyes, enemy.place + self.aim_point(enemy)
        if not self.battle.sight.clear(start, end):
            return False
        friends = [ally.place for ally in self.battle.allies if ally.alive] + [self.battle.hero.place]
        path = end - start
        length = path.lengthSquared()
        for friend in friends:
            share = (friend + self.chest - start).dot(path) / length
            beside_her = self.distance_to(friend) < self.elbow_room
            if not beside_her and 0 < share < 1 and (start + path * share - friend - self.chest).length() < self.friend_gap:
                return False
        return True

    def aim_point(self, enemy):
        return Vec3(0, 0, enemy.height * self.aim_share)

    def watch_bolt(self):
        bolt = self.character.bolt
        if self.loaded and not self.character.loaded:
            self.bolt_flying = True
            self.since_shot = 0.0
            self.pause = self.chance.uniform(self.shortest_pause, self.longest_pause)
        self.loaded = self.character.loaded
        if not self.bolt_flying or bolt.flown is None:
            self.bolt_flying = False
            return
        start, end = bolt.last_place, bolt.flight.getPos()
        stop = self.battle.sight.first_hit(start, end)
        target, _ = first_struck(start, stop, [enemy for enemy in self.battle.targets if enemy.side == "rebels"])
        if target:
            target.receive(self.blow, self)
        if target or stop != end:
            bolt.put_away()
            self.bolt_flying = False

    def walk_away(self, dt):
        if self.character.action:
            self.advance(dt)
            return
        self.follow(dt, self.destination)
        if self.distance_to(self.destination) < self.arrival_reach:
            self.leave()
            self.stage = self.gone

    def shoot(self, dt):
        target = self.targets[0] if self.targets else None
        self.advance(dt, target)
        self.notice_shot()
        if not self.character.action:
            if target is None:
                self.head_for(self.places["MaraExit"])
                self.stage = self.leave_orchard
            elif abs(self.bearing(target)) < 4:
                self.character.request("shoot")

    def leave_orchard(self, dt):
        self.walk_away(dt)

    def notice_shot(self):
        loaded = self.character.loaded
        if self.loaded and not loaded and self.targets:
            self.character.bolt.put_away()
            start = self.character.crossbow.model.getPos(self.level.root) + Vec3(0, 0, 0.1)
            self.bolts.append(FireBolt(self.level, start, self.targets.pop(0), len(self.bolts) + 41))
        self.loaded = loaded

    def gone(self, dt):
        return

    def update(self, dt):
        if self.present:
            self.stage(dt)
        for bolt in list(self.bolts):
            was_flying = not bolt.landed
            bolt.advance(dt)
            if was_flying and bolt.landed:
                self.ignite(bolt.target)
            if bolt.finished:
                bolt.remove()
                self.bolts.remove(bolt)

    def remove(self):
        for bolt in self.bolts:
            bolt.remove()
        super().remove()
