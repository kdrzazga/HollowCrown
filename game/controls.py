from panda3d.core import KeyboardButton, ModifierButtons, MouseButton, WindowProperties


class Intent:
    def __init__(self, forward=0, aside=0, quiet=False, crouched=False, turn=0.0, tilt=0.0, actions=(), guarding=False):
        self.forward = forward
        self.aside = aside
        self.quiet = quiet
        self.crouched = crouched
        self.turn = turn
        self.tilt = tilt
        self.actions = actions
        self.guarding = guarding


class FirstPersonControls:
    def __init__(self, app):
        self.app = app
        self.degrees_per_pixel = 0.09
        key = KeyboardButton.asciiKey
        self.forward_keys = key("w"), KeyboardButton.up()
        self.backward_keys = key("s"), KeyboardButton.down()
        self.left_keys = key("a"), KeyboardButton.left()
        self.right_keys = key("d"), KeyboardButton.right()
        self.quiet_keys = (KeyboardButton.shift(),)
        self.crouch_keys = KeyboardButton.control(), key("c")
        self.guard_keys = (MouseButton.three(),)
        self.action_keys = {"mouse1": "strike", "f": "lunge", "g": "feint", "q": "riposte", "x": "dodge", "space": "jump", "e": "use"}
        self.action_keys.update({str(slot): f"weapon {slot}" for slot in range(1, 10)})
        self.requested = []
        self.captured = False
        self.settled = False
        self.ignore_modifiers()

    def ignore_modifiers(self):
        for thrower in self.app.buttonThrowers or []:
            thrower.node().setModifierButtons(ModifierButtons())

    def capture(self):
        self.captured = True
        self.settled = False
        self.requested.clear()
        for key, action in self.action_keys.items():
            self.app.accept(key, self.requested.append, [action])
        self.show_pointer(False)

    def release(self):
        self.captured = False
        for key in self.action_keys:
            self.app.ignore(key)
        self.show_pointer(True)

    def show_pointer(self, visible):
        properties = WindowProperties()
        properties.setCursorHidden(not visible)
        self.app.win.requestProperties(properties)

    @property
    def window_active(self):
        return self.app.win.getProperties().getForeground()

    def read(self):
        turn, tilt = self.read_pointer()
        actions = tuple(self.requested)
        self.requested.clear()
        return Intent(
            forward=self.held(self.forward_keys) - self.held(self.backward_keys),
            aside=self.held(self.right_keys) - self.held(self.left_keys),
            quiet=self.held(self.quiet_keys),
            crouched=self.held(self.crouch_keys),
            turn=turn,
            tilt=tilt,
            actions=actions,
            guarding=self.held(self.guard_keys),
        )

    def held(self, keys):
        return any(self.app.mouseWatcherNode.isButtonDown(key) for key in keys)

    def read_pointer(self):
        window = self.app.win
        middle_x, middle_y = window.getXSize() // 2, window.getYSize() // 2
        pointer = window.getPointer(0)
        across, down = pointer.getX() - middle_x, pointer.getY() - middle_y
        if not window.movePointer(0, middle_x, middle_y):
            return 0.0, 0.0
        if not self.settled:
            self.settled = True
            return 0.0, 0.0
        return -across * self.degrees_per_pixel, -down * self.degrees_per_pixel
