import math
import random
from pathlib import Path

from panda3d.core import CardMaker, ColorBlendAttrib, Filename, PNMImage, PointLight, Texture, TransparencyAttrib, Vec3


class Puff:
    def __init__(self, node, color, start, speed, sizes, lifetime, delay=0.0, weight=0.0, drag=0.0):
        self.node = node
        self.color = color
        self.place, self.speed = Vec3(start), Vec3(speed)
        self.sizes = sizes
        self.lifetime = lifetime
        self.age = -delay
        self.weight, self.drag = weight, drag
        self.floor = 0.05
        self.node.hide()

    @property
    def finished(self):
        return self.age >= self.lifetime

    def launch(self, start, speed, lifetime):
        self.place, self.speed = Vec3(start), Vec3(speed)
        self.lifetime = lifetime
        self.age = 0.0

    def advance(self, dt):
        if self.finished:
            return
        self.age += dt
        if self.age < 0:
            return
        share = self.age / self.lifetime
        if share >= 1:
            self.node.hide()
            return
        self.speed *= max(0.0, 1 - self.drag * dt)
        self.speed.z -= self.weight * dt
        self.place += self.speed * dt
        self.place.z = max(self.floor, self.place.z)
        first, last = self.sizes
        self.node.setPos(self.place)
        self.node.setScale(first + (last - first) * math.sqrt(share))
        red, green, blue, alpha = self.color
        self.node.setColorScale(red, green, blue, alpha * min(1.0, share * 12) * (1 - share))
        self.node.show()


class Effect:
    def __init__(self, level, place, name, seed):
        self.level = level
        self.chance = random.Random(seed)
        self.root = level.root.attachNewNode(name)
        self.root.setPos(place)
        self.texture = self.make_texture()

    def make_texture(self):
        size = 64
        image = PNMImage(size, size, 4)
        for x in range(size):
            for y in range(size):
                distance = math.hypot(x + 0.5 - size / 2, y + 0.5 - size / 2) / (size / 2)
                image.setXelA(x, y, 1, 1, 1, max(0.0, 1 - distance) ** 1.5)
        texture = Texture("puff")
        texture.load(image)
        texture.setWrapU(Texture.WMClamp)
        texture.setWrapV(Texture.WMClamp)
        return texture

    def card(self, name, glowing):
        maker = CardMaker(name)
        maker.setFrame(-0.5, 0.5, -0.5, 0.5)
        card = self.root.attachNewNode(maker.generate())
        card.setTexture(self.texture, 1)
        card.setShaderOff(10)
        card.setLightOff(10)
        card.setFogOff(10)
        card.setDepthWrite(False)
        card.setTransparency(TransparencyAttrib.MAlpha)
        if glowing:
            card.setAttrib(ColorBlendAttrib.make(ColorBlendAttrib.MAdd, ColorBlendAttrib.OIncomingAlpha, ColorBlendAttrib.OOne))
        return card

    def floating(self, name, glowing):
        card = self.card(name, glowing)
        card.setBillboardPointEye()
        return card

    def direction(self, lowest):
        turn, rise = self.chance.uniform(0, 2 * math.pi), self.chance.uniform(lowest, 1.0)
        flat = math.sqrt(1 - rise * rise)
        return Vec3(math.cos(turn) * flat, math.sin(turn) * flat, rise)

    def remove(self):
        self.root.removeNode()


class Explosion(Effect):
    def __init__(self, level, place, loader):
        super().__init__(level, place, "explosion", 7)
        self.age = 0.0
        self.flash_time = 0.55
        self.flash_color = Vec3(90, 48, 18)
        self.puffs = [*self.create_smoke(), *self.create_fire(), *self.create_embers()]
        self.burn_ground()
        self.flash = self.create_flash()
        self.sound = loader.loadSfx(Filename.fromOsSpecific(str(Path(__file__).resolve().parent / "resources" / "explosion.wav")))
        self.sound.play()
        self.advance(0.0)

    def create_fire(self):
        for _ in range(26):
            way = self.direction(0.05)
            color = self.chance.choice(((1.0, 0.62, 0.20, 0.95), (1.0, 0.42, 0.10, 0.90), (1.0, 0.86, 0.50, 0.85)))
            yield Puff(self.floating("fire", True), color, way * 0.4, way * self.chance.uniform(4, 9), (0.8, self.chance.uniform(2.6, 4.2)), self.chance.uniform(0.45, 0.95), drag=3.5)

    def create_smoke(self):
        for _ in range(20):
            way = self.direction(0.1)
            shade = self.chance.uniform(0.05, 0.13)
            speed = way * self.chance.uniform(1.5, 4.0) + Vec3(0, 0, 1.2)
            yield Puff(self.floating("smoke", False), (shade, shade, shade, 0.75), way * 0.8, speed, (1.5, self.chance.uniform(4.0, 6.5)), self.chance.uniform(2.6, 4.8), delay=0.12, drag=0.9)

    def create_embers(self):
        for _ in range(34):
            way = self.direction(0.2)
            yield Puff(self.floating("ember", True), (1.0, 0.55, 0.18, 1.0), way * 0.3, way * self.chance.uniform(6, 14), (0.20, 0.08), self.chance.uniform(0.9, 1.9), weight=9.8)

    def burn_ground(self):
        mark = self.card("scorch", False)
        mark.setP(-90)
        mark.setPos(0, 0, 0.03)
        mark.setScale(5.5)
        mark.setColorScale(0.02, 0.02, 0.02, 0.85)

    def create_flash(self):
        light = PointLight("flash")
        light.setAttenuation((1, 0, 0.12))
        light.setPriority(10)
        node = self.root.attachNewNode(light)
        node.setZ(1.6)
        self.level.root.setLight(node)
        return node

    def advance(self, dt):
        self.age += dt
        for puff in self.puffs:
            puff.advance(dt)
        if self.flash:
            self.shine()

    def shine(self):
        share = self.age / self.flash_time
        if share >= 1:
            self.put_out()
            return
        self.flash.node().setColor((*(self.flash_color * (1 - share) ** 2), 1))

    def put_out(self):
        self.level.root.clearLight(self.flash)
        self.flash.removeNode()
        self.flash = None

    def remove(self):
        if self.flash:
            self.put_out()
        self.sound.stop()
        super().remove()
