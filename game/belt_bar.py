from pathlib import Path

from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import Filename, SamplerState, TextNode, TransparencyAttrib


class BeltSlot:
    def __init__(self, parent, loader, font, key, place, size):
        self.loader = loader
        self.pictures = Path(__file__).resolve().parent / "resources"
        self.border = 0.004
        self.plain_rim, self.active_rim = (0.30, 0.20, 0.11, 0.95), (0.90, 0.68, 0.28, 1)
        half = size / 2
        self.rim = DirectFrame(parent=parent, pos=(place, 0, half), frameColor=self.plain_rim, frameSize=(-half, half, -half, half))
        inner = half - self.border
        DirectFrame(parent=self.rim, frameColor=(0.07, 0.05, 0.04, 1), frameSize=(-inner, inner, -inner, inner))
        self.icon = DirectFrame(parent=self.rim, frameColor=(1, 1, 1, 1), frameSize=(-inner, inner, -inner, inner))
        self.icon.setTransparency(TransparencyAttrib.MAlpha)
        self.icon.hide()
        OnscreenText(parent=self.rim, text=key, pos=(-inner + 0.008, inner - 0.030), scale=0.034, font=font, fg=(0.93, 0.84, 0.62, 1), shadow=(0, 0, 0, 1), align=TextNode.ALeft)
        self.amount = OnscreenText(
            parent=self.rim, text="", pos=(inner - 0.008, -inner + 0.010), scale=0.040, font=font, fg=(1, 0.95, 0.80, 1), shadow=(0, 0, 0, 1),
            align=TextNode.ARight, mayChange=True,
        )
        self.item = None
        self.active = False

    def show(self, item):
        if item is not self.item:
            self.item = item
            self.change_picture()
        amount = item.amount if item else ""
        if amount != self.amount.getText():
            self.amount.setText(amount)
        active = bool(item and item.active)
        if active != self.active:
            self.active = active
            self.rim["frameColor"] = self.active_rim if active else self.plain_rim

    def change_picture(self):
        if not self.item:
            self.icon.hide()
            return
        texture = self.loader.loadTexture(Filename.fromOsSpecific(str(self.pictures / self.item.picture)))
        texture.setMinfilter(SamplerState.FT_linear_mipmap_linear)
        self.icon["frameTexture"] = texture
        self.icon.show()


class BeltBar:
    def __init__(self, app, font, belt):
        self.belt = belt
        self.size, self.gap = 0.118, 0.006
        self.height = 0.04
        self.frame = DirectFrame(parent=app.a2dBottomCenter, pos=(0, 0, self.height), frameColor=(0, 0, 0, 0))
        middle = (len(belt.keys) - 1) / 2
        self.slots = [BeltSlot(self.frame, app.loader, font, key, (index - middle) * (self.size + self.gap), self.size) for index, key in enumerate(belt.keys)]
        self.refresh()

    def refresh(self):
        for slot, item in zip(self.slots, self.belt.items):
            slot.show(item)

    def show(self):
        self.frame.show()

    def hide(self):
        self.frame.hide()

    def remove(self):
        self.frame.destroy()
