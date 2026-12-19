import json
from pathlib import Path

from direct.actor.Actor import Actor
from panda3d.core import Filename, LMatrix4, Vec3


class Character:
    def __init__(self, loader, parent, folder, name):
        self.loader = loader
        self.name = name
        self.folder = Path(folder)
        self.part = "modelRoot"
        self.fade_time = 0.22
        self.stature = 1.0
        self.general_speed = 1.0
        self.clips = json.loads((self.folder / f"{name}.motions.json").read_text(encoding="utf-8"))
        self.actor = self.load_actor(name)
        self.actor.reparentTo(parent)
        self.actor.setBlend(animBlend=True, frameBlend=True)
        self.weights = {clip: 0.0 for clip in self.clips}
        self.current_clip = None
        self.step = Vec3(0)

    def load_model(self, name):
        path = self.folder / f"{name}.glb"
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing; run the character's build script in Blender")
        return self.loader.loadModel(Filename.fromOsSpecific(str(path)))

    def load_actor(self, name):
        model = self.load_model(name)
        bundles = {node.node().getBundle().getName(): node for node in model.findAllMatches("**/+AnimBundleNode")}
        missing = set(self.clips) - set(bundles)
        if missing:
            raise ValueError(f"{name}.glb has no clips named {sorted(missing)}; rebuild the character")
        actor = Actor()
        actor.loadModel(model, copy=False, autoBindAnims=False)
        actor.loadAnims({clip: bundles[clip] for clip in self.clips})
        return actor

    def mesh(self, name):
        found = self.actor.find(f"**/{self.name}_{name}")
        if found.isEmpty():
            raise ValueError(f"{self.name} has no part named {name!r}")
        return found

    def set_stature(self, stature):
        self.stature = stature
        self.actor.setScale(stature)

    def set_general_speed(self, general_speed):
        if general_speed <= 0:
            raise ValueError(f"general_speed must be above 0, got {general_speed}")
        self.general_speed = general_speed
        for clip in self.clips:
            self.control(clip).setPlayRate(general_speed)

    def control(self, clip):
        return self.actor.getAnimControl(clip)

    def last_frame(self, clip):
        return self.clips[clip]["frames"] - 1

    def start_clip(self, clip, keep_phase=False, restart=False):
        if clip == self.current_clip and not restart:
            return
        control, last = self.control(clip), self.last_frame(clip)
        if not self.clips[clip]["loops"]:
            control.play(0, last)
        elif keep_phase and self.current_clip:
            phase = self.control(self.current_clip).getFrame() / self.clips[self.current_clip]["frames"]
            control.pose(int(phase * self.clips[clip]["frames"]) % (last + 1))
            control.loop(False, 0, last)
        else:
            control.loop(True, 0, last)
        self.current_clip = clip

    def blend_clips(self, dt):
        step = dt * self.general_speed / self.fade_time
        for clip, weight in self.weights.items():
            goal = 1.0 if clip == self.current_clip else 0.0
            self.weights[clip] = min(goal, weight + step) if weight < goal else max(goal, weight - step)
        if not any(self.weights.values()):
            self.weights[self.current_clip] = 1.0
        for clip, weight in self.weights.items():
            self.actor.setControlEffect(clip, weight)
            if weight == 0.0 and clip != self.current_clip:
                self.control(clip).stop()

    def advance(self, dt):
        self.blend_clips(dt)
        self.step = Vec3(0, -self.ground_speed * dt, 0)

    @property
    def ground_speed(self):
        total = sum(self.weights.values()) or 1.0
        return self.stature * self.general_speed * sum(weight * self.clips[clip]["speed"] for clip, weight in self.weights.items()) / total

    def joint_rest_matrix(self, joint_name):
        matrix = LMatrix4()
        self.actor.getPartBundle(self.part).findChild(joint_name).getNetTransform(matrix)
        return matrix

    def socket(self, joint_name):
        return self.actor.exposeJoint(None, self.part, joint_name)


class Humanoid(Character):
    def __init__(self, loader, parent, folder, name):
        super().__init__(loader, parent, folder, name)
        self.gaits = ("idle", "walk", "run")
        self.gait = "idle"

    def set_gait(self, gait):
        if gait not in self.gaits:
            raise ValueError(f"Unknown gait {gait!r}; expected one of {self.gaits}")
        self.gait = gait

    def gait_clip(self):
        return self.gait

    def advance(self, dt):
        self.start_clip(self.gait_clip(), keep_phase=self.gait != "idle")
        super().advance(dt)


class Villager(Humanoid):
    def __init__(self, loader, parent, folder, name):
        super().__init__(loader, parent, folder, name)
        self.gestures = [clip for clip, details in self.clips.items() if not details["loops"]]
        self.gesture = None

    def perform(self, gesture):
        if gesture not in self.gestures:
            raise ValueError(f"Unknown gesture {gesture!r}; expected one of {self.gestures}")
        self.gait = "idle"
        self.gesture = gesture
        self.start_clip(gesture, restart=True)

    def set_gait(self, gait):
        super().set_gait(gait)
        self.gesture = None

    def gait_clip(self):
        return self.gesture or super().gait_clip()

    def advance(self, dt):
        if self.gesture and not self.control(self.gesture).isPlaying():
            self.gesture = None
        super().advance(dt)


class Weapon:
    def __init__(self, model, rest_matrix):
        self.model = model
        self.offset = LMatrix4(rest_matrix)
        self.offset.invertInPlace()

    def attach(self, socket):
        self.model.reparentTo(socket)
        self.model.setMat(self.offset)


class Fighter(Humanoid):
    def __init__(self, loader, parent, folder, name, weapon_name, weapon_joint):
        super().__init__(loader, parent, folder, name)
        self.weapon = Weapon(self.load_model(weapon_name), self.joint_rest_matrix(weapon_joint))
        self.sockets = {}
        self.fight_moves = [clip for clip, details in self.clips.items() if "windows" in details]
        self.gait_fade, self.fight_fade = self.fade_time, 0.12
        self.armed = False
        self.action = None
        self.queued_move = None
        self.pending_events = {}
        self.travelled = 0.0

    def gait_clip(self):
        armed_gait = f"{self.gait}_armed"
        return armed_gait if self.armed and armed_gait in self.clips else self.gait

    def check_move(self, move):
        if move not in self.fight_moves:
            raise ValueError(f"Unknown fight move {move!r}; expected one of {self.fight_moves}")

    def perform(self, move):
        self.check_move(move)
        if self.action:
            self.queued_move = move
        else:
            self.start_action(move)

    def start_action(self, action):
        self.action = action
        self.pending_events = dict(self.clips[action]["events"])
        self.travelled = 0.0
        self.fade_time = self.fight_fade if action in self.fight_moves else self.gait_fade
        self.start_clip(action, restart=True)

    @property
    def open_windows(self):
        if self.action not in self.fight_moves:
            return []
        frame = self.control(self.action).getFrame()
        return [window for window, (first, last) in self.clips[self.action]["windows"].items() if first <= frame <= last]

    def travel_step(self, finished):
        details = self.clips[self.action]
        if "travel" not in details:
            return Vec3(0)
        first, last = details["travel_frames"]
        progress = 1.0 if finished else (self.control(self.action).getFullFframe() - first) / (last - first)
        progress = min(1.0, max(0.0, progress))
        travelled = progress * progress * (3 - 2 * progress)
        step = Vec3(*details["travel"], 0) * self.stature * (travelled - self.travelled)
        self.travelled = travelled
        return step

    def advance(self, dt):
        if not self.action:
            super().advance(dt)
            return
        self.blend_clips(dt)
        control = self.control(self.action)
        finished = not control.isPlaying()
        self.step = Vec3(0, -self.ground_speed * dt, 0) + self.travel_step(finished)
        for event, frame in list(self.pending_events.items()):
            if finished or control.getFrame() >= frame:
                self.handle_event(event)
                del self.pending_events[event]
        if finished:
            self.finish_action()

    def handle_event(self, event):
        self.weapon.attach(self.sockets[event])

    def finish_action(self):
        self.action = None
        if self.queued_move:
            move, self.queued_move = self.queued_move, None
            self.start_action(move)


class BladeFighter(Fighter):
    def __init__(self, loader, parent, folder, name, weapon_name):
        super().__init__(loader, parent, folder, name, weapon_name, "scabbard")
        self.sockets = {"sword_to_hand": self.socket("grip.R"), "sword_to_sheath": self.socket("scabbard")}
        self.weapon.attach(self.sockets["sword_to_sheath"])

    def toggle_sword(self):
        if not self.action:
            self.start_action("sheathe" if self.armed else "draw")

    def perform(self, move):
        self.check_move(move)
        if self.action == "sheathe":
            return
        if self.armed or self.action:
            super().perform(move)
        else:
            self.queued_move = move
            self.start_action("draw")

    def finish_action(self):
        if self.action in ("draw", "sheathe"):
            self.armed = self.action == "draw"
        super().finish_action()


class Swordsman(BladeFighter):
    def __init__(self, loader, parent, folder, name):
        super().__init__(loader, parent, folder, name, "Sword")


class KnifeFighter(BladeFighter):
    def __init__(self, loader, parent, folder, name):
        super().__init__(loader, parent, folder, name, "Dagger")
        self.throwing_knife = Weapon(self.load_model("ThrowingKnife"), self.joint_rest_matrix("grip.L"))
        self.left_hand = self.socket("grip.L")
        self.throwing_knife.attach(self.left_hand)
        self.throwing_knife.model.hide()
        self.flight = parent.attachNewNode("thrown-knife")
        self.flight_speed = 13.0
        self.flight_range = 7.0
        self.flight_spin = 1500.0
        self.flown = None

    def handle_event(self, event):
        if event == "knife_to_hand":
            self.flown = None
            self.throwing_knife.attach(self.left_hand)
            self.throwing_knife.model.show()
        elif event == "knife_released":
            self.release_knife()
        else:
            super().handle_event(event)

    def release_knife(self):
        self.actor.update()
        self.flight.setPosHpr(self.left_hand.getPos(self.flight.getParent()), self.actor.getHpr(self.flight.getParent()))
        self.flight.setScale(self.stature)
        self.throwing_knife.attach(self.flight)
        self.flown = 0.0

    def advance(self, dt):
        super().advance(dt)
        if self.flown is None:
            return
        step = self.flight_speed * dt
        heading = self.actor.getQuat(self.flight.getParent()).xform(Vec3(0, -1, 0))
        self.flight.setPos(self.flight.getPos() + heading * step)
        self.flight.setP(self.flight, -self.flight_spin * dt)
        self.flown += step
        if self.flown > self.flight_range:
            self.throwing_knife.model.hide()
            self.flown = None


class Clubman(Fighter):
    def __init__(self, loader, parent, folder, name):
        super().__init__(loader, parent, folder, name, "Club", "grip.R")
        self.weapon.attach(self.socket("grip.R"))

    def toggle_stance(self):
        self.armed = not self.armed

    def perform(self, move):
        super().perform(move)
        self.armed = True
