from pathlib import Path

from panda3d.core import LMatrix4, NodePath, Point3, Vec3

from common.runtime.character import CrossbowHunter


class AldrenVey(CrossbowHunter):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "AldrenVey")
        self.title = "Ser Aldren Vey"
        self.set_general_speed(1.0)
        self.crossbow.model.hide()
        self.crossbow_handle = Point3(-0.120, 0.272, 1.450)
        self.crossbow_barrel, self.crossbow_up = Vec3(-0.10, 0.05, -1.0), Vec3(-0.10, -1.0, 0.0)
        self.key_grip = Point3(-0.312, -0.112, 0.868)
        self.keys = None
        self.keys_in_hand = False
        self.wants_keys = False
        self.unlock = None
        self.blade = "sword"
        self.two_handed = "axe", "pickaxe"
        self.armour_parts = {"cuirass": "Breastplate", "helmet": "NasalHelm"}
        for part in self.armour_parts.values():
            if self.has_mesh(part):
                self.mesh(part).hide()
        self.worn_armour = set()
        self.mask, self.masked, self.face_hidden = None, False, False

    def wear(self, piece):
        self.worn_armour.add(piece)
        part = self.armour_parts[piece]
        if self.has_mesh(part):
            self.mesh(part).show()
        self.show_headgear()

    def wear_mask(self, masked):
        if not self.mask:
            self.mask = self.load_model("Mask")
            rest = self.joint_rest_matrix("head")
            rest.invertInPlace()
            self.mask.reparentTo(self.socket("head"))
            self.mask.setMat(rest)
        self.masked = masked
        self.show_headgear()

    def hide_face(self, hidden):
        self.face_hidden = hidden
        self.show_headgear()

    def show_headgear(self):
        helmet = self.armour_parts["helmet"]
        shown = not self.face_hidden
        if self.has_mesh(helmet):
            self.set_shown(self.mesh(helmet), shown and "helmet" in self.worn_armour and not self.masked)
        if self.mask:
            self.set_shown(self.mask, shown and self.masked)

    @staticmethod
    def set_shown(part, shown):
        if shown:
            part.show()
        else:
            part.hide()

    def axe_clip(self, clip):
        axe_clip = f"axe_{clip}"
        return axe_clip if self.blade in self.two_handed and axe_clip in self.clips else clip

    def start_action(self, action):
        super().start_action(self.axe_clip(action))

    def finish_action(self):
        if self.action in ("axe_draw", "axe_sheathe"):
            self.armed = self.action == "axe_draw"
        super().finish_action()

    def gait_clip(self):
        keys_clip = f"{self.gait}_keys"
        if self.keys_in_hand and keys_clip in self.clips:
            return keys_clip
        clip = super().gait_clip()
        axe_clip = clip.replace("_armed", "_axe")
        return axe_clip if self.blade in self.two_handed and clip.endswith("_armed") and axe_clip in self.clips else clip

    def receive_crossbow(self):
        self.crossbow.model.show()

    def spare_crossbow(self):
        barrel = self.crossbow_barrel.normalized()
        up = (self.crossbow_up - barrel * self.crossbow_up.dot(barrel)).normalized()
        level = self.placed(barrel.cross(up), barrel, up, self.crossbow_handle)
        level.invertInPlace()
        crossbow = NodePath("spare-crossbow")
        model = self.load_model("Crossbow")
        model.find("**/Crossbow_Loose").hide()
        model.reparentTo(crossbow)
        model.setMat(level)
        return crossbow

    @staticmethod
    def placed(right, forward, up, place):
        return LMatrix4(*right, 0, *forward, 0, *up, 0, *place, 1)

    def receive_keys(self, model, ring):
        pivot = ring.attachNewNode("key-ring")
        model.wrtReparentTo(pivot)
        for part in model.findAllMatches("**/+GeomNode"):
            part.clearLight()
        rest = self.joint_rest_matrix("grip.R")
        rest.invertInPlace()
        self.keys = pivot
        self.keys.reparentTo(self.hand)
        self.keys.setMat(self.placed(Vec3(0, 0, 1), Vec3(1, 0, 0), Vec3(0, 1, 0), self.key_grip) * rest)
        self.keys.hide()

    def toggle_keys(self):
        if self.keys_in_hand or self.wants_keys:
            self.put_keys_away()
        elif not self.falling:
            self.queued_move = None
            self.wants_keys = True

    def put_keys_away(self):
        self.keys_in_hand = self.wants_keys = False
        self.unlock = None
        if self.keys:
            self.keys.hide()

    def put_everything_away(self):
        self.put_keys_away()
        if self.armed:
            self.request("sheathe")
        elif self.crossbow_in_hand:
            self.request("stow_crossbow")

    def use_keys(self, unlock):
        if self.keys_in_hand and not self.action:
            self.unlock = unlock
            self.start_action("use_keys")

    def request(self, action):
        self.put_keys_away()
        super().request(action)

    def interrupt(self):
        super().interrupt()
        if self.keys_in_hand or self.wants_keys:
            self.put_keys_away()

    def handle_event(self, event):
        if event != "key_turned":
            super().handle_event(event)
        elif self.unlock:
            self.unlock()
            self.unlock = None

    def advance(self, dt):
        if self.wants_keys and not self.action:
            self.take_keys()
        super().advance(dt)

    def take_keys(self):
        if self.armed:
            self.start_action("sheathe")
        elif self.crossbow_in_hand:
            self.start_action("stow_crossbow")
        else:
            self.wants_keys = False
            self.keys_in_hand = True
            self.keys.show()
