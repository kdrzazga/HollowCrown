import math

from panda3d.core import PNMImage, PointLight, Texture, Vec3

from game.explosion import Effect, Puff


class KillRune(Effect):
    def __init__(self, level, bearer, joint):
        super().__init__(level, (0, 0, 0), "kill-rune", 23)
        self.bearer = bearer
        self.joint = joint
        self.in_front, self.above = 0.26, 0.10
        self.size = 0.42
        self.color = (1.0, 0.16, 0.08)
        self.light_color = Vec3(7.0, 0.9, 0.4)
        self.calm_beat, self.wild_beat = 1.0, 2.6
        self.beat = self.calm_beat
        self.quickening = 0.12
        self.phase = 0.0
        self.fading_time = 1.4
        self.strength, self.fading = 0.0, False
        self.until_ember = 0.0
        self.glow = self.floating("rune-glow", True)
        self.sign = self.floating("rune-sign", True)
        self.sign.setTexture(self.draw_sign(), 2)
        self.sign.setScale(self.size)
        self.embers = [self.create_ember() for _ in range(14)]
        self.light = self.create_light()
        self.advance(0.0)

    def draw_sign(self):
        size, line = 128, 2.6
        strokes = [((64, 20), (64, 108)), ((64, 38), (40, 62)), ((64, 38), (88, 62)), ((40, 62), (64, 86)), ((88, 62), (64, 86)), ((46, 98), (82, 98))]
        image = PNMImage(size, size, 4)
        for x in range(size):
            for y in range(size):
                ring = abs(math.hypot(x - 64, y - 64) - 54)
                nearest = min(ring, *(self.distance_to_stroke(x, y, *stroke) for stroke in strokes))
                image.setXelA(x, y, 1, 1, 1, max(0.0, min(1.0, line + 1 - nearest)) + 0.35 * math.exp(-nearest / 5) * (nearest < 10))
        texture = Texture("rune")
        texture.load(image)
        texture.setWrapU(Texture.WMClamp)
        texture.setWrapV(Texture.WMClamp)
        return texture

    def distance_to_stroke(self, x, y, start, end):
        across, down = end[0] - start[0], end[1] - start[1]
        share = max(0.0, min(1.0, ((x - start[0]) * across + (y - start[1]) * down) / (across * across + down * down)))
        return math.hypot(x - start[0] - across * share, y - start[1] - down * share)

    def create_ember(self):
        return Puff(self.floating("rune-ember", True), (1.0, 0.30, 0.12, 1.0), (0, 0, 0), (0, 0, 0), (0.07, 0.02), 1.0, delay=-1.0, weight=-0.5, drag=0.8)

    def create_light(self):
        light = PointLight("rune-light")
        light.setAttenuation((1, 0, 0.6))
        light.setPriority(10)
        node = self.root.attachNewNode(light)
        self.level.root.setLight(node)
        return node

    @property
    def spot(self):
        ahead = self.level.root.getRelativeVector(self.bearer, Vec3(0, -1, 0))
        return self.joint.getPos(self.level.root) + ahead * self.in_front + Vec3(0, 0, self.above)

    def fade(self):
        self.fading = True

    def advance(self, dt):
        if self.fading:
            self.strength = max(0.0, self.strength - dt / self.fading_time)
        else:
            self.strength = min(1.0, self.strength + 4 * dt)
            self.beat = min(self.wild_beat, self.beat + self.quickening * dt)
        self.phase += self.beat * dt
        pulse = self.strength * (0.55 + 0.45 * math.exp(-5 * (self.phase % 1.0)))
        self.bearer.update(force=True)
        spot = self.spot
        for card in (self.glow, self.sign, self.light):
            card.setPos(spot)
        self.sign.setColorScale(*self.color, min(1.0, 1.6 * pulse))
        self.glow.setColorScale(*self.color, 0.7 * pulse)
        self.glow.setScale(0.7 + 0.5 * pulse)
        self.light.node().setColor((*(self.light_color * pulse), 1))
        self.shed_embers(dt, spot)

    def shed_embers(self, dt, spot):
        self.until_ember -= dt
        resting = next((ember for ember in self.embers if ember.finished), None)
        if self.until_ember <= 0 and resting and not self.fading:
            self.until_ember = self.chance.uniform(0.05, 0.16)
            resting.launch(spot, self.direction(0.1) * self.chance.uniform(0.2, 0.6), self.chance.uniform(0.6, 1.3))
        for ember in self.embers:
            ember.advance(dt)

    def remove(self):
        self.level.root.clearLight(self.light)
        super().remove()
