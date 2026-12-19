import math

from panda3d.core import Material, MaterialAttrib, PNMImage, Texture, TextureStage, Vec3

from common.runtime.low_detail import LowDetailLoader
from CrucibleBrother.brother import CrucibleBrother
from Townsman.townsman import Townsman
from Townswoman.townswoman import Townswoman


class LeyIronCast:
    def __init__(self):
        self.shades = 24
        self.body = [self.make_material(step / (self.shades - 1), 0.035, 0.30) for step in range(self.shades)]
        self.glow_stage = TextureStage("choir-glow")
        self.glow_stage.setMode(TextureStage.MEmission)
        self.glow_texture = self.make_plain_texture(1.0, 1.0, 1.0)
        self.normal_stage = TextureStage("choir-normal")
        self.normal_stage.setMode(TextureStage.MNormal)
        self.normal_texture = self.make_plain_texture(0.5, 0.5, 1.0)
        self.eyes = [self.make_material(step / (self.shades - 1), 0.70, 1.60) for step in range(self.shades)]

    def make_plain_texture(self, red, green, blue):
        image = PNMImage(1, 1)
        image.fill(red, green, blue)
        texture = Texture("choir-plain")
        texture.load(image)
        return texture

    def make_material(self, loudness, quiet_glow, loud_glow):
        glow = quiet_glow + (loud_glow - quiet_glow) * loudness
        material = Material()
        material.setBaseColor((0.16, 0.21, 0.30, 1))
        material.setMetallic(0.55)
        material.setRoughness(0.36)
        material.setEmission((0.10 * glow, 0.42 * glow, 1.30 * glow, 1))
        return material

    def shade(self, loudness):
        return min(self.shades - 1, max(0, round(loudness * (self.shades - 1))))


class Voice:
    def __init__(self, character, cast, position, heading):
        self.character = character
        self.cast = cast
        self.delay = math.hypot(*position) * 0.55
        self.shown_shade = None
        character.actor.setPos(*position, 0)
        character.actor.setH(heading)
        character.set_general_speed(0.6)
        character.fade_time = 0.5
        self.eyes = self.cast_in_ley_iron()

    def cast_in_ley_iron(self):
        actor = self.character.actor
        for part in actor.findAllMatches("**"):
            part.clearColorScale()
        actor.setTextureOff(1)
        actor.setTexture(self.cast.glow_stage, self.cast.glow_texture, 2)
        actor.setTexture(self.cast.normal_stage, self.cast.normal_texture, 2)
        nodes = [part.node() for part in actor.findAllMatches("**/+GeomNode")]
        return [(node, index) for node in nodes for index in range(node.getNumGeoms()) if self.is_eye(node.getGeomState(index))]

    def is_eye(self, state):
        attribute = state.getAttrib(MaterialAttrib)
        return bool(attribute and attribute.getMaterial() and attribute.getMaterial().getName().startswith("Eyes"))

    def glow(self, loudness):
        shade = self.cast.shade(loudness)
        if shade == self.shown_shade:
            return
        self.shown_shade = shade
        self.character.actor.setMaterial(self.cast.body[shade], 1)
        bright = MaterialAttrib.make(self.cast.eyes[shade])
        for node, index in self.eyes:
            node.setGeomState(index, node.getGeomState(index).setAttrib(bright, 2))


class Choir:
    def __init__(self, loader, parent):
        self.title = "The Choir"
        self.actor = parent.attachNewNode("choir")
        self.loader = LowDetailLoader(loader)
        self.cast = LeyIronCast()
        self.step = Vec3(0)
        self.time = 0.0
        self.speaking = False
        self.volume = 0.0
        self.volume_fade = 0.8
        self.voices = self.gather()

    def gather(self):
        brother = CrucibleBrother(self.loader, self.actor)
        brother.stand_free()
        folk = [
            (Townsman, {"face": "1", "headgear": "bare head", "layer": "hood"}, (-1.00, 0.45)),
            (Townswoman, {"face": "1", "headgear": "bare head", "layer": "dress"}, (1.00, 0.45)),
            (Townswoman, {"face": "3", "headgear": "kerchief", "layer": "shawl"}, (-1.85, 1.25)),
            (Townsman, {"face": "3", "headgear": "cap", "layer": "apron"}, (1.85, 1.25)),
            (Townsman, {"face": "2", "headgear": "bare head", "layer": "tunic"}, (-0.62, 1.55)),
            (Townswoman, {"face": "2", "headgear": "linen cap", "layer": "apron"}, (0.62, 1.55)),
        ]
        return [Voice(brother, self.cast, (0.0, 0.0), 0.0), *(self.add_singer(*singer) for singer in folk)]

    def add_singer(self, character_class, look, position):
        singer = character_class(self.loader, self.actor)
        singer.wardrobe.wear(**look)
        return Voice(singer, self.cast, position, math.degrees(math.atan2(position[0], 6.0 + position[1])) * -1)

    def perform(self, gesture):
        for voice in self.voices:
            voice.character.perform(gesture)

    def toggle_speech(self):
        self.speaking = not self.speaking

    @property
    def gesture(self):
        return self.voices[0].character.gesture

    def advance(self, dt):
        self.time += dt
        goal = 1.0 if self.speaking or self.gesture else 0.0
        step = dt / self.volume_fade
        self.volume += min(step, max(-step, goal - self.volume))
        for voice in self.voices:
            pulse = 0.5 + 0.5 * math.sin(self.time * 3.4 - voice.delay * 2.2)
            murmur = 0.5 + 0.5 * math.sin(self.time * 7.9 - voice.delay * 3.0)
            voice.glow(self.volume * (0.25 + 0.75 * pulse * (0.6 + 0.4 * murmur)))
            voice.character.advance(dt)
