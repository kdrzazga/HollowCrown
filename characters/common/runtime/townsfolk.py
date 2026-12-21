from common.runtime.character import KnifeCarrier, Villager
from common.runtime.wardrobe import Wardrobe


class Townsfolk(Villager):
    def __init__(self, loader, parent, folder, name, headgear, layers, complexions):
        super().__init__(loader, parent, folder, name)
        choices = {
            "face": {face: [f"Head.{face}"] for face in complexions},
            "headgear": headgear,
            "layer": layers,
        }
        tints = {
            "face": {face: {"BodySkin": tone} for face, tone in complexions.items()},
            "colour": {colour: self.dye(*tones) for colour, tones in self.dyes().items()},
        }
        self.wardrobe = Wardrobe(self, choices, tints)

    def dyes(self):
        return {
            "moss": ((0.16, 0.19, 0.09), (0.38, 0.30, 0.16), (0.13, 0.10, 0.07)),
            "rust": ((0.36, 0.12, 0.06), (0.58, 0.45, 0.27), (0.15, 0.13, 0.11)),
            "slate": ((0.12, 0.17, 0.25), (0.34, 0.36, 0.38), (0.11, 0.09, 0.07)),
            "ochre": ((0.50, 0.30, 0.09), (0.21, 0.11, 0.06), (0.14, 0.13, 0.12)),
            "undyed": ((0.58, 0.50, 0.38), (0.27, 0.20, 0.13), (0.21, 0.17, 0.13)),
        }

    def dye(self, main, trim, legs):
        return {"DyedWool": main, "SecondWool": trim, "FolkTrousers": legs}


class ArmedTownsfolk(Townsfolk, KnifeCarrier):
    def __init__(self, loader, parent, folder, name, headgear, layers, complexions):
        super().__init__(loader, parent, folder, name, headgear, layers, complexions)
        self.gestures = [clip for clip in self.gestures if clip not in (*self.fight_moves, "draw", "sheathe")]

    def perform(self, move):
        if move in self.fight_moves:
            self.gesture = None
            KnifeCarrier.perform(self, move)
        elif not self.action:
            Townsfolk.perform(self, move)

    def die(self, from_behind=False):
        self.gesture = None
        KnifeCarrier.die(self, from_behind)

    def gait_clip(self):
        return self.gesture or KnifeCarrier.gait_clip(self)

    def advance(self, dt):
        if self.gesture and not self.control(self.gesture).isPlaying():
            self.gesture = None
        KnifeCarrier.advance(self, dt)
