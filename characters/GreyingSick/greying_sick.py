from pathlib import Path

from panda3d.core import Material, PNMImage, Texture, TextureStage

from common.runtime.character import Villager
from common.runtime.wardrobe import Wardrobe


class AshCast:
    def __init__(self):
        self.normal_stage = TextureStage("ash-normal")
        self.normal_stage.setMode(TextureStage.MNormal)
        self.normal_texture = self.make_flat_normal()
        self.stone = Material()
        self.stone.setBaseColor((0.270, 0.262, 0.250, 1))
        self.stone.setMetallic(0.0)
        self.stone.setRoughness(0.96)

    def make_flat_normal(self):
        image = PNMImage(1, 1)
        image.fill(0.5, 0.5, 1.0)
        texture = Texture("ash-flat")
        texture.load(image)
        return texture

    def cover(self, actor):
        actor.setTextureOff(1)
        actor.setTexture(self.normal_stage, self.normal_texture, 2)
        actor.setMaterial(self.stone, 1)
        for part in actor.findAllMatches("**/+GeomNode"):
            part.clearColorScale()

    def uncover(self, actor):
        actor.clearTexture()
        actor.clearTexture(self.normal_stage)
        actor.clearMaterial()


class SickWardrobe(Wardrobe):
    def apply(self):
        super().apply()
        self.character.show_stage(self.worn["stage"])


class GreyingSick(Villager):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "GreyingSick")
        self.title = "Sick with the Greying"
        self.set_stature(0.94)
        self.set_general_speed(0.7)
        self.cast = AshCast()
        self.turned_to_stone = False
        complexions = {"1": (0.97, 1.06, 1.16), "2": (1.06, 1.20, 1.36), "3": (0.92, 1.00, 1.08), "4": (1.00, 1.13, 1.24)}
        faces = {face: [f"Head.{face}", f"Hair.{face}"] for face in complexions}
        stages = {"patches": [], "crusted": ["Crust"], "half stone": ["Crust", "HeadCrust.{face}"], "statue": ["Crust", "HeadCrust.{face}"]}
        tints = {
            "face": {face: {"BodySkin": tone} for face, tone in complexions.items()},
            "shift": {"linen": {"SickLinen": (1.0, 1.0, 1.0)}, "ash grey": {"SickLinen": (0.62, 0.66, 0.74)}, "brown": {"SickLinen": (0.58, 0.44, 0.32)}},
        }
        self.wardrobe = SickWardrobe(self, {"face": faces, "stage": stages}, tints)

    def show_stage(self, stage):
        statue = stage == "statue"
        if statue:
            self.cast.cover(self.actor)
        elif self.turned_to_stone:
            self.cast.uncover(self.actor)
        self.turned_to_stone = statue

    def lie(self, pose):
        self.dead = True
        self.current_clip = pose
        for clip in self.clips:
            self.weights[clip] = 1.0 if clip == pose else 0.0
            self.actor.setControlEffect(clip, self.weights[clip])
        self.control(pose).pose(0)

    def advance(self, dt):
        super().advance(0.0 if self.turned_to_stone else dt)
        if self.turned_to_stone:
            self.actor.stop()
