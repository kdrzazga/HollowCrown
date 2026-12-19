from common.runtime.character import Villager
from common.runtime.wardrobe import Wardrobe


class MaskedNoble(Villager):
    def __init__(self, loader, parent, folder, name, faces, extras):
        super().__init__(loader, parent, folder, name)
        masks = {kind: [f"Mask.{kind}.{{face}}"] for kind in ("sun", "raven", "cat", "moon")} | {"unmasked": []}
        choices = {"face": faces, "mask": masks} | extras
        self.wardrobe = Wardrobe(self, choices, {"colour": {colour: self.dye(*tones) for colour, tones in self.dyes().items()}})

    def dyes(self):
        return {
            "wine": ((0.36, 0.05, 0.08), (0.10, 0.08, 0.09)),
            "sea": ((0.06, 0.24, 0.28), (0.55, 0.42, 0.20)),
            "plum": ((0.22, 0.08, 0.28), (0.42, 0.36, 0.30)),
            "gold": ((0.62, 0.42, 0.14), (0.16, 0.05, 0.06)),
            "night": ((0.06, 0.07, 0.14), (0.34, 0.36, 0.42)),
        }

    def dye(self, main, trim):
        raise NotImplementedError
