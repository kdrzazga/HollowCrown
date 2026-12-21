import math

from panda3d.core import Vec3


class Blow:
    def __init__(self, damage, reach, half_angle, heavy=False, tricky=False, ranged=False):
        self.damage = damage
        self.reach = reach
        self.half_angle = half_angle
        self.heavy = heavy
        self.tricky = tricky
        self.ranged = ranged


class Recoil:
    def __init__(self, actor):
        self.actor = actor
        self.stiffness, self.friction = 95.0, 11.0
        self.flash_time = 0.30
        self.lean, self.lean_speed = 0.0, 0.0
        self.glow = 0.0

    def hit(self, damage):
        self.lean_speed -= min(260.0, 60.0 + 4.0 * damage)
        self.glow = 1.0

    def advance(self, dt):
        for _ in range(4):
            self.lean_speed += (-self.stiffness * self.lean - self.friction * self.lean_speed) * dt / 4
            self.lean += self.lean_speed * dt / 4
        if self.glow:
            self.glow = max(0.0, self.glow - dt / self.flash_time)
            self.actor.setColorScale(1 + 1.2 * self.glow, 1 - 0.50 * self.glow, 1 - 0.60 * self.glow, 1)


class Combatant:
    def __init__(self, character, health, blows):
        self.character = character
        self.actor = character.actor
        self.full_health = health
        self.health = health
        self.blows = blows
        self.struck = set()
        self.attacked = set()
        self.recoil = Recoil(self.actor)
        self.blocked_share = 0.2
        self.guarded_half_angle = 80.0
        self.tallest_step = 1.2
        self.attackers_at_once = 2

    @property
    def alive(self):
        return not self.character.dead

    @property
    def exposed(self):
        return self.alive and not self.character.falling

    @property
    def place(self):
        raise NotImplementedError

    @property
    def facing(self):
        raise NotImplementedError

    def bearing(self, place):
        offset = place - self.place
        wanted = math.degrees(math.atan2(-offset.x, offset.y))
        return (wanted - self.facing + 180) % 360 - 180

    def distance_to(self, place):
        return Vec3(place - self.place).getXy().length()

    def strike(self, rivals, sight):
        if "hit" not in self.character.open_windows:
            self.struck.clear()
            return
        blow = self.blows[self.character.action]
        for rival in rivals:
            if rival not in self.struck and rival.exposed and self.reaches(rival, blow, sight):
                self.struck.add(rival)
                self.attacked.add(rival)
                rival.receive(blow, self)

    def reaches(self, rival, blow, sight):
        place = rival.place
        if abs(place.z - self.place.z) > self.tallest_step or self.distance_to(place) > blow.reach:
            return False
        return abs(self.bearing(place)) < blow.half_angle and sight.sees(self.place, place)

    def guards_against(self, attacker):
        return abs(self.bearing(attacker.place)) < self.guarded_half_angle

    def struck_from_behind(self, attacker):
        return abs(self.bearing(attacker.place)) > 90

    def receive(self, blow, attacker):
        raise NotImplementedError

    def crush(self):
        self.lose_health(self.health, self)

    def lose_health(self, damage, attacker):
        self.health = max(0.0, self.health - damage)
        self.recoil.hit(damage)
        if not self.health:
            self.character.die(from_behind=self.struck_from_behind(attacker))
