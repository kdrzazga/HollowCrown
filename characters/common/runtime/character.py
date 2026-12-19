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

    def has_mesh(self, name):
        return not self.actor.find(f"**/{self.name}_{name}").isEmpty()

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


class Projectile:
    def __init__(self, thrower, parent, model_name, joint_name):
        self.thrower = thrower
        self.weapon = Weapon(thrower.load_model(model_name), thrower.joint_rest_matrix(joint_name))
        self.hand = thrower.socket(joint_name)
        self.flight = parent.attachNewNode(f"{model_name}-flight")
        self.speed = 13.0
        self.reach = 7.0
        self.spin = 0.0
        self.tilt = 0.0
        self.heading = Vec3(0)
        self.flown = None
        self.put_away()

    def put_away(self):
        self.flown = None
        self.weapon.attach(self.hand)
        self.weapon.model.hide()

    def hold(self):
        self.put_away()
        self.weapon.model.show()

    def release(self, start=None):
        actor, parent = self.thrower.actor, self.flight.getParent()
        actor.update()
        self.flight.setPosHpr(start or self.hand.getPos(parent), actor.getHpr(parent))
        self.flight.setP(self.flight, self.tilt)
        self.flight.setScale(self.thrower.stature)
        self.heading = actor.getQuat(parent).xform(Vec3(0, -1, 0))
        self.weapon.attach(self.flight)
        self.weapon.model.show()
        self.flown = 0.0

    def advance(self, dt):
        if self.flown is None:
            return
        step = self.speed * dt
        self.flight.setPos(self.flight.getPos() + self.heading * step)
        self.flight.setP(self.flight, -self.spin * dt)
        self.flown += step
        if self.flown > self.reach:
            self.put_away()


class Fighter(Humanoid):
    def __init__(self, loader, parent, folder, name):
        super().__init__(loader, parent, folder, name)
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
        raise ValueError(f"{self.name} cannot handle the event {event!r}")

    def finish_action(self):
        self.action = None
        self.start_queued()

    def start_queued(self):
        if self.queued_move:
            move, self.queued_move = self.queued_move, None
            self.start_action(move)


class StanceFighter(Fighter):
    def toggle_stance(self):
        self.armed = not self.armed

    def perform(self, move):
        super().perform(move)
        self.armed = True


class ArmedFighter(Fighter):
    def __init__(self, loader, parent, folder, name, weapon_name, weapon_joint):
        super().__init__(loader, parent, folder, name)
        self.weapon = Weapon(self.load_model(weapon_name), self.joint_rest_matrix(weapon_joint))
        self.sockets = {}

    def handle_event(self, event):
        if event in self.sockets:
            self.weapon.attach(self.sockets[event])
        else:
            super().handle_event(event)


class BladeFighter(ArmedFighter):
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
        self.throwing_knife = Projectile(self, parent, "ThrowingKnife", "grip.L")
        self.throwing_knife.spin = 1500.0

    def handle_event(self, event):
        if event == "knife_to_hand":
            self.throwing_knife.hold()
        elif event == "knife_released":
            self.throwing_knife.release()
        else:
            super().handle_event(event)

    def advance(self, dt):
        super().advance(dt)
        self.throwing_knife.advance(dt)


class CrossbowHunter(Swordsman):
    def __init__(self, loader, parent, folder, name):
        super().__init__(loader, parent, folder, name)
        self.crossbow = Weapon(self.load_model("Crossbow"), self.joint_rest_matrix("crossbow"))
        self.crossbow_sockets = {"crossbow_to_hand": self.sockets["sword_to_hand"], "crossbow_to_back": self.socket("crossbow")}
        self.crossbow.attach(self.crossbow_sockets["crossbow_to_back"])
        self.crossbow_parts = {part: self.crossbow.model.find(f"**/Crossbow_{part}") for part in ("Spanned", "Loose", "Bolt")}
        self.bolt = Projectile(self, parent, "Bolt", "grip.L")
        self.bolt.tilt = 90.0
        self.crossbow_moves = ("shoot", "reload", "take_crossbow", "stow_crossbow")
        self.crossbow_in_hand = False
        self.spanned = True
        self.loaded = True
        self.show_crossbow_state()

    def show_crossbow_state(self):
        for part, visible in (("Spanned", self.spanned), ("Loose", not self.spanned), ("Bolt", self.loaded)):
            if visible:
                self.crossbow_parts[part].show()
            else:
                self.crossbow_parts[part].hide()

    def gait_clip(self):
        return f"{self.gait}_crossbow" if self.crossbow_in_hand else super().gait_clip()

    def toggle_sword(self):
        self.request("sheathe" if self.armed else "draw")

    def toggle_crossbow(self):
        self.request("stow_crossbow" if self.crossbow_in_hand else "take_crossbow")

    def perform(self, move):
        self.check_move(move)
        self.request(move)

    def request(self, action):
        self.queued_move = action
        if not self.action:
            self.start_queued()

    def preparation(self, action):
        if action in self.crossbow_moves:
            if self.armed:
                return "sheathe"
            if not self.crossbow_in_hand and action in ("shoot", "reload"):
                return "take_crossbow"
            if action == "shoot" and not self.loaded:
                return "reload"
        elif self.crossbow_in_hand:
            return "stow_crossbow"
        elif not self.armed and action in self.fight_moves:
            return "draw"
        return None

    def already_done(self, action):
        return {
            "draw": self.armed, "sheathe": not self.armed, "take_crossbow": self.crossbow_in_hand,
            "stow_crossbow": not self.crossbow_in_hand, "reload": self.loaded,
        }.get(action, False)

    def start_queued(self):
        if not self.queued_move:
            return
        if self.already_done(self.queued_move):
            self.queued_move = None
            return
        step = self.preparation(self.queued_move)
        if not step:
            step, self.queued_move = self.queued_move, None
        self.start_action(step)

    def finish_action(self):
        if self.action in ("take_crossbow", "stow_crossbow"):
            self.crossbow_in_hand = self.action == "take_crossbow"
        super().finish_action()

    def handle_event(self, event):
        if event in self.crossbow_sockets:
            self.crossbow.attach(self.crossbow_sockets[event])
        elif event == "bolt_released":
            self.shoot_bolt()
        elif event == "string_drawn":
            self.spanned = True
        elif event == "bolt_to_hand":
            self.bolt.hold()
        elif event == "bolt_loaded":
            self.bolt.put_away()
            self.loaded = True
        else:
            super().handle_event(event)
        self.show_crossbow_state()

    def shoot_bolt(self):
        self.actor.update()
        nearest, farthest = self.crossbow_parts["Bolt"].getTightBounds(self.actor.getParent())
        self.bolt.release((nearest + farthest) / 2)
        self.spanned = self.loaded = False

    def advance(self, dt):
        super().advance(dt)
        self.bolt.advance(dt)


class Clubman(ArmedFighter, StanceFighter):
    def __init__(self, loader, parent, folder, name):
        super().__init__(loader, parent, folder, name, "Club", "grip.R")
        self.weapon.attach(self.socket("grip.R"))
