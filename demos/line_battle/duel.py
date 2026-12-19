import math

from panda3d.core import Vec3


class Combatant:
    def __init__(self, character, place, heading):
        self.character = character
        self.actor = character.actor
        self.home = Vec3(place)
        self.heading = heading
        self.pace = 1
        self.sidestep_speed = 0.6
        self.label_share = 1.0
        self.turn_home(0.0)
        self.actor.setPos(place)

    def turn_home(self, lean):
        self.actor.setHpr(self.heading, lean, 0)

    @property
    def forward(self):
        angle = math.radians(self.heading)
        return Vec3(math.sin(angle), -math.cos(angle), 0)

    @property
    def walking_speed(self):
        return self.speed_of("walk")

    def speed_of(self, gait):
        return self.character.clips[gait]["speed"] * self.character.stature * self.character.general_speed

    def travel(self, gait, pace=1):
        if pace != self.pace:
            self.pace = pace
            for clip in self.character.clips:
                if clip.startswith("walk"):
                    self.character.control(clip).setPlayRate(pace * self.character.general_speed)
        self.character.set_gait(gait)

    def stand(self):
        self.character.set_gait("idle")

    def advance(self, dt):
        self.character.advance(dt)
        step = self.character.step
        if not self.busy:
            step = step * self.pace
        position = self.actor.getPos() + self.forward * -step.y + self.forward.cross(Vec3(0, 0, 1)) * -step.x
        if self.character.gait != "idle" and not self.busy:
            drift = self.home.x - position.x
            position.x += math.copysign(min(abs(drift), self.sidestep_speed * dt), drift)
        self.actor.setPos(position)

    def perform(self, move):
        self.character.perform(move)

    @property
    def busy(self):
        raise NotImplementedError

    def landed(self, move, moment):
        raise NotImplementedError

    def defence_delay(self, move):
        return 0.0


class ArmedCombatant(Combatant):
    @property
    def busy(self):
        return bool(self.character.action or self.character.queued_move)

    def window(self, move, name):
        return self.character.clips[move]["windows"][name]

    def landed(self, move, moment):
        if self.character.action != move:
            return False
        return self.character.control(move).getFrame() >= self.window(move, moment)[0]

    def defence_delay(self, move):
        windows = self.character.clips[move]["windows"]
        first, last = next(windows[name] for name in ("block", "parry", "evade", "ward") if name in windows)
        return (first + last) / 2 / 30 / self.character.general_speed


class UnarmedCombatant(Combatant):
    def __init__(self, character, place, heading):
        super().__init__(character, place, heading)
        self.ducking_frames = 22

    @property
    def busy(self):
        return self.character.gesture is not None

    def defence_delay(self, move):
        return self.ducking_frames / 30 / self.character.general_speed

    def landed(self, move, moment):
        return self.character.gesture == move and self.character.control(move).getFrame() >= moment


class ImmortalRebel(ArmedCombatant):
    def __init__(self, character, place, heading):
        super().__init__(character, place, heading)
        self.full_health = 45.0
        self.health = self.full_health
        self.least_health = 1.0
        self.recovery, self.recovery_delay = 14.0, 1.6
        self.since_hit = 99.0
        self.last_damage = 0
        self.flash_time = 0.35
        self.lean, self.lean_speed = 0.0, 0.0
        self.stiffness, self.friction = 95.0, 11.0
        self.slide = 0.0
        self.slide_rate = 7.0
        self.attack_moves = ["swing", "smash", "jab"]
        self.attacks = 0
        self.closest = 0.90

    def receive(self, damage, push=None):
        self.health = max(self.least_health, self.health - damage)
        self.last_damage = damage
        self.since_hit = 0.0
        self.lean_speed -= min(330.0, 70.0 + 5.0 * damage)
        self.slide += push or min(0.16, 0.004 * damage)

    def next_attack(self):
        return self.attack_moves[self.attacks % len(self.attack_moves)]

    def attack(self):
        self.perform(self.next_attack())
        self.attacks += 1

    def answer_gesture(self):
        return

    def step_back(self):
        return

    def attack_delay(self):
        first, last = self.window(self.next_attack(), "hit")
        return (first + last) / 2 / 30 / self.character.general_speed

    def advance(self, dt):
        super().advance(dt)
        self.since_hit += dt
        if self.since_hit > self.recovery_delay:
            self.health = min(self.full_health, self.health + self.recovery * dt)
        for _ in range(4):
            self.lean_speed += (-self.stiffness * self.lean - self.friction * self.lean_speed) * dt / 4
            self.lean += self.lean_speed * dt / 4
        self.turn_home(self.lean)
        moved = self.slide * min(1.0, self.slide_rate * dt)
        self.slide -= moved
        self.actor.setPos(self.actor.getPos() - self.forward * moved)
        glow = max(0.0, 1 - self.since_hit / self.flash_time)
        self.actor.setColorScale(1 + 1.6 * glow, 1 - 0.55 * glow, 1 - 0.65 * glow, 1)


class ImmortalDog(ImmortalRebel):
    def __init__(self, character, place, heading):
        super().__init__(character, place, heading)
        self.label_share = 0.52
        self.lean_share = 0.30
        self.attack_moves = ["bite", "pounce", "maul"]
        self.closest = 1.35
        self.overshoot = 0.25

    def turn_home(self, lean):
        self.actor.setHpr(self.heading, lean * self.lean_share if lean else 0.0, 0)

    def answer_gesture(self):
        if not self.busy:
            self.perform("bark")

    def step_back(self):
        if (self.home - self.actor.getPos()).dot(self.forward) < -self.overshoot and not self.busy:
            self.perform("dodge_back")


class Duel:
    def __init__(self, fighter, steps, rebel):
        self.fighter, self.rebel = fighter, rebel
        self.steps = steps
        self.current_move = ""
        self.rounds = 0
        self.tolerance = 0.06
        self.pause = 0.25
        self.slow_walk = 0.5
        self.time_step = 0.0
        self.script = self.fight()

    def advance(self, dt):
        self.time_step = dt
        next(self.script)
        self.fighter.advance(dt)
        self.rebel.advance(dt)

    @property
    def distance(self):
        return abs(self.fighter.actor.getY() - self.rebel.actor.getY())

    def fight(self):
        yield from self.walk_in()
        while True:
            for step in self.steps:
                self.current_move = ""
                yield from self.keep_distance(step.distance)
                self.current_move = step.move
                yield from self.play(step)
                yield from self.wait(self.pause)
            self.rounds += 1
            self.current_move = ""
            yield from self.regroup()

    def wait(self, seconds):
        while seconds > 0:
            seconds -= self.time_step
            yield

    def walk_in(self):
        pairs = (self.fighter, self.rebel)
        for combatant in pairs:
            combatant.travel("run" if combatant.walking_speed < self.slow_walk else "walk")
        while any(combatant.character.gait != "idle" for combatant in pairs):
            for combatant in pairs:
                if self.ahead(combatant) < self.braking(combatant):
                    combatant.stand()
            yield
        self.rebel.character.armed = True

    def ahead(self, combatant):
        return (combatant.home - combatant.actor.getPos()).dot(combatant.forward)

    def braking(self, combatant):
        return combatant.character.ground_speed * combatant.character.fade_time / combatant.character.general_speed / 2

    def keep_distance(self, wanted):
        direction = 1 if self.distance > wanted else -1
        while direction * (self.distance - wanted) > self.tolerance + self.braking(self.fighter):
            self.fighter.travel("walk", direction)
            yield
        self.fighter.stand()
        while self.fighter.character.ground_speed > 0.02:
            yield

    def play(self, step):
        if step.defends:
            yield from self.time_defence(step)
        else:
            self.fighter.perform(step.move)
            self.rebel.answer_gesture()
        pending = dict(step.damage)
        yield
        while self.fighter.busy or "missile" in pending:
            for moment in list(pending):
                if self.missile_arrived(step) if moment == "missile" else self.fighter.landed(step.move, moment):
                    self.rebel.receive(pending.pop(moment), step.push)
            yield

    def time_defence(self, step):
        lead = self.rebel.attack_delay() - self.fighter.defence_delay(step.move)
        if lead > 0:
            self.rebel.attack()
            yield from self.wait(lead)
            self.fighter.perform(step.move)
        else:
            self.fighter.perform(step.move)
            yield from self.wait(-lead)
            self.rebel.attack()

    def missile_arrived(self, step):
        missile = getattr(self.fighter.character, step.missile)
        if missile.flown is None or missile.flown < self.distance - 0.9:
            return False
        missile.put_away()
        return True

    def regroup(self):
        fighter, rebel = self.fighter, self.rebel
        rebel.step_back()
        while True:
            back = -self.ahead(fighter)
            fighter_home = self.ahead(fighter) >= -self.braking(fighter) if back > 0 else True
            rebel_home = self.ahead(rebel) <= self.tolerance + self.braking(rebel)
            if fighter_home:
                fighter.stand()
            else:
                fighter.travel("walk", -1)
            if rebel_home or self.distance < rebel.closest or rebel.busy:
                rebel.stand()
            else:
                rebel.travel("walk")
            if fighter_home and rebel_home:
                break
            yield
        yield from self.wait(self.pause)
