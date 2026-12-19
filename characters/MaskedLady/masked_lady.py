from pathlib import Path

from common.runtime.masquerade import MaskedNoble


class MaskedLady(MaskedNoble):
    def __init__(self, loader, parent):
        faces = {face: [f"Head.{face}", f"Hair.{face}", f"Updo.{face}"] for face in "12"}
        super().__init__(loader, parent, Path(__file__).resolve().parent, "MaskedLady", faces, {})
        self.title = "Masked lady"
        self.set_stature(0.92)
        self.set_general_speed(0.85)

    def dye(self, main, trim):
        return {"NobleDamask": main, "NobleSilk": trim}
