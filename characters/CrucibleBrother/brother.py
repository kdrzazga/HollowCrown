from pathlib import Path

from common.runtime.character import Villager


class CrucibleBrother(Villager):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "CrucibleBrother")
        self.title = "Brother from the Crucible"
        self.set_general_speed(0.7)
        self.vat = self.load_model("Vat")
        self.vat.reparentTo(parent)
        self.afloat = True
        self.next_gesture = None

    def return_to_vat(self):
        super().set_gait("idle")
        self.next_gesture = None
        self.afloat = True
        self.vat.show()

    def stand_free(self):
        self.afloat = False
        self.vat.hide()

    def break_free(self):
        if self.afloat:
            self.stand_free()
            super().perform("break_free")

    def toggle_vat(self):
        if self.afloat:
            self.break_free()
        else:
            self.return_to_vat()

    def set_gait(self, gait):
        if self.afloat:
            self.break_free()
        if self.gesture == "break_free":
            self.next_gesture = None
            self.gait = gait
        else:
            super().set_gait(gait)

    def perform(self, gesture):
        if gesture == "break_free":
            self.break_free()
            return
        if self.afloat:
            self.break_free()
        if self.gesture == "break_free":
            self.gait = "idle"
            self.next_gesture = gesture
        else:
            super().perform(gesture)

    def gait_clip(self):
        return "float" if self.afloat else super().gait_clip()

    def advance(self, dt):
        super().advance(dt)
        if self.next_gesture and not self.gesture:
            gesture, self.next_gesture = self.next_gesture, None
            super().perform(gesture)
