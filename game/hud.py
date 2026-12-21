from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode

from game.belt_bar import BeltBar


class Hud:
    def __init__(self, app, font):
        self.app, self.font = app, font
        self.width, self.height, self.border = 0.62, 0.035, 0.006
        self.margin = 0.06
        self.frame = DirectFrame(
            parent=app.a2dBottomLeft,
            pos=(self.margin, 0, self.margin),
            frameColor=(0.04, 0.03, 0.04, 0.75),
            frameSize=(-self.border, self.width + self.border, -self.border, self.height + self.border),
        )
        self.fill = DirectFrame(parent=self.frame, frameColor=(0.55, 0.06, 0.10, 1), frameSize=(0, self.width, 0, self.height))
        self.prompt = OnscreenText(parent=app.a2dBottomCenter, pos=(0, 0.32), scale=0.065, font=font, fg=(1, 1, 1, 1), align=TextNode.ACenter, mayChange=True)
        self.tally = OnscreenText(parent=self.frame, pos=(0, self.height + 0.025), scale=0.05, font=font, fg=(1, 1, 1, 1), align=TextNode.ALeft, mayChange=True)
        self.experience = OnscreenText(parent=self.frame, pos=(self.width, self.height + 0.025), scale=0.05, font=font, fg=(0.93, 0.76, 0.42, 1), align=TextNode.ARight, mayChange=True)
        self.silver = OnscreenText(parent=self.frame, pos=(self.width, self.height + 0.085), scale=0.05, font=font, fg=(0.80, 0.84, 0.90, 1), align=TextNode.ARight, mayChange=True)
        self.aim = DirectFrame(parent=app.aspect2d, frameColor=(0, 0, 0, 0))
        self.aim_marks = self.aim.attachNewNode("aim-marks")
        self.draw_aim()
        self.bars = []
        self.hide()

    def draw_aim(self):
        long, thin, gap = 0.016, 0.0016, 0.010
        for x, z, half_width, half_height in ((gap + long / 2, 0, long / 2, thin), (-gap - long / 2, 0, long / 2, thin), (0, gap + long / 2, thin, long / 2), (0, -gap - long / 2, thin, long / 2)):
            DirectFrame(parent=self.aim_marks, pos=(x, 0, z), frameColor=(1, 1, 1, 0.85), frameSize=(-half_width, half_width, -half_height, half_height))
        self.aim_marks.hide()

    def show_aim(self, visible):
        if visible:
            self.aim_marks.show()
        else:
            self.aim_marks.hide()

    def show_tally(self, text):
        if self.tally.getText() != text:
            self.tally.setText(text)

    def show_experience(self, points):
        text = f"{points} XP"
        if self.experience.getText() != text:
            self.experience.setText(text)

    def show_silver(self, silver):
        text = f"{silver} silver" if silver else ""
        if self.silver.getText() != text:
            self.silver.setText(text)

    def show_belt(self, belt):
        bar = BeltBar(self.app, self.font, belt)
        bar.hide()
        self.bars.append(bar)

    def refresh(self):
        for bar in self.bars:
            bar.refresh()

    def show_health(self, share):
        self.fill.setSx(max(0.0001, share))

    def show_prompt(self, text):
        if self.prompt.getText() != text:
            self.prompt.setText(text)

    @property
    def parts(self):
        return self.frame, self.prompt, self.aim, *self.bars

    def show(self):
        for part in self.parts:
            part.show()

    def hide(self):
        for part in self.parts:
            part.hide()

    def remove(self):
        for bar in self.bars:
            bar.remove()
        self.aim.destroy()
        self.tally.destroy()
        self.experience.destroy()
        self.frame.destroy()
        self.prompt.destroy()
