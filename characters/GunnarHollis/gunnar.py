from pathlib import Path

from common.runtime.character import StanceFighter


class GunnarHollis(StanceFighter):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "GunnarHollis")
        self.title = "Ser Gunnar Hollis"
        self.set_stature(1.15)
        self.set_general_speed(0.45)
        self.defeated = False

    def gait_clip(self):
        return "idle_overloaded" if self.defeated else super().gait_clip()

    def set_gait(self, gait):
        super().set_gait(gait)
        self.defeated = False

    def revive(self):
        super().revive()
        self.defeated = False

    def toggle_stance(self):
        if not self.defeated:
            super().toggle_stance()

    def perform(self, move):
        if not self.defeated:
            super().perform(move)

    def finish_action(self):
        if self.action == "overload":
            self.defeated = True
            self.queued_move = None
            self.gait = "idle"
        super().finish_action()
