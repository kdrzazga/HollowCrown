import math

from panda3d.core import Vec3


class Avatar:
    def __init__(self, character, player):
        self.character = character
        self.player = player
        self.head_parts = ("Hair", "Skin", "Eyes", "EarSkin")
        self.still_speed = 0.25
        self.running_speed = 2.2
        self.turn_pace = 10.0
        self.speed_pace = 12.0
        self.slowest_clip, self.fastest_clip = 0.6, 1.4
        self.widest_turn_inside = 60.0
        self.shift_pace = 8.0
        self.backward = False
        self.heading = player.heading
        self.speed = 0.0
        self.shift = 0.0
        self.inside = False
        self.last_place = player.body.getPos()

    def show_from_inside(self, inside):
        self.inside = inside
        self.character.hide_face(inside)
        for name in self.head_parts:
            part = self.character.mesh(name)
            if inside:
                part.hide()
            else:
                part.show()

    def place(self):
        self.heading = self.player.heading
        self.speed = 0.0
        self.shift = self.wanted_shift()
        self.last_place = self.player.body.getPos()
        self.follow_player()

    def advance(self, dt, intent):
        self.measure_speed(dt)
        self.turn(dt, intent)
        gait = self.choose_gait()
        self.character.set_gait(gait)
        self.character.advance(dt)
        self.match_steps(gait)
        self.shift += (self.wanted_shift() - self.shift) * min(1.0, self.shift_pace * dt)
        self.follow_player()

    def measure_speed(self, dt):
        place = self.player.body.getPos()
        moved = Vec3(place - self.last_place)
        self.last_place = place
        speed = moved.getXy().length() / dt if dt and self.player.grounded else 0.0
        self.speed += (min(speed, self.player.run_speed) - self.speed) * min(1.0, self.speed_pace * dt)

    def turn(self, dt, intent):
        aside = 0.0
        if self.character.action:
            self.backward = False
        elif intent.forward or intent.aside:
            self.backward = intent.forward < 0
            aside = math.degrees(math.atan2(intent.aside, abs(intent.forward))) * (1 if self.backward else -1)
        if self.inside:
            aside = max(-self.widest_turn_inside, min(self.widest_turn_inside, aside))
        difference = (self.player.heading + aside - self.heading + 180) % 360 - 180
        self.heading += difference * min(1.0, self.turn_pace * dt)

    def choose_gait(self):
        moving = self.speed > self.still_speed
        if self.player.airborne:
            return "jump"
        if self.player.crouched:
            return "crouch_walk" if moving else "crouch_idle"
        if not moving:
            return "idle"
        return "run" if self.speed > self.running_speed else "walk"

    def match_steps(self, gait):
        clip = self.character.current_clip
        pace = self.character.clips[clip]["speed"] * self.character.stature
        if not pace:
            return
        rate = max(self.slowest_clip, min(self.fastest_clip, self.speed / pace))
        self.character.control(clip).setPlayRate(-rate if self.backward else rate)

    def wanted_shift(self):
        if self.player.crouched:
            return 0.52 if self.inside else 0.25
        if not self.inside:
            return 0.0
        return 0.36 if self.speed > self.running_speed else 0.20

    def follow_player(self):
        turn = math.radians(self.player.heading)
        back = Vec3(math.sin(turn), -math.cos(turn), 0) * self.shift
        self.character.actor.setPos(self.player.body.getPos() + back)
        self.character.actor.setZ(self.player.smooth_feet)
        self.character.actor.setH(self.heading + 180)

    def remove(self):
        self.character.actor.cleanup()
