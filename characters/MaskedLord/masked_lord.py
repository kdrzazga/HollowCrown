from pathlib import Path

from common.runtime.masquerade import MaskedNoble


class MaskedLord(MaskedNoble):
    def __init__(self, loader, parent):
        faces = {face: [f"Head.{face}", f"Hair.{face}"] for face in "12"}
        hats = {"hat": {"plumed hat": ["Hat"], "bare head": []}}
        super().__init__(loader, parent, Path(__file__).resolve().parent, "MaskedLord", faces, hats)
        self.title = "Masked lord"
        self.set_stature(0.97)
        self.set_general_speed(0.85)

    def dye(self, main, trim):
        return {"NobleBrocade": main, "NobleVelvet": trim, "Hat": trim, "NobleHose": tuple(0.7 * shade for shade in trim)}
