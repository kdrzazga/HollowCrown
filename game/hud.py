from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode


class Hud:
    def __init__(self, app, font):
        self.width, self.height, self.border = 0.62, 0.035, 0.006
        self.margin = 0.06
        self.frame = DirectFrame(
            parent=app.a2dBottomLeft,
            pos=(self.margin, 0, self.margin),
            frameColor=(0.04, 0.03, 0.04, 0.75),
            frameSize=(-self.border, self.width + self.border, -self.border, self.height + self.border),
        )
        self.fill = DirectFrame(parent=self.frame, frameColor=(0.55, 0.06, 0.10, 1), frameSize=(0, self.width, 0, self.height))
        self.prompt = OnscreenText(parent=app.a2dBottomCenter, pos=(0, 0.30), scale=0.065, font=font, fg=(1, 1, 1, 1), align=TextNode.ACenter, mayChange=True)
        self.hide()

    def show_health(self, share):
        self.fill.setSx(max(0.0001, share))

    def show_prompt(self, text):
        if self.prompt.getText() != text:
            self.prompt.setText(text)

    def show(self):
        self.frame.show()
        self.prompt.show()

    def hide(self):
        self.frame.hide()
        self.prompt.hide()

    def remove(self):
        self.frame.destroy()
        self.prompt.destroy()
