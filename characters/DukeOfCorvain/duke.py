from pathlib import Path

from common.runtime.character import Swordsman


class DukeOfCorvain(Swordsman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "DukeOfCorvain")
        self.title = "The Duke of Corvain"
        self.set_stature(1.02)
        self.set_general_speed(0.9)
        self.masked = True
        self.toggle_mask()

    def toggle_mask(self):
        self.masked = not self.masked
        shown, hidden = ("FaceMask", "BeltMask") if self.masked else ("BeltMask", "FaceMask")
        self.mesh(shown).show()
        self.mesh(hidden).hide()
