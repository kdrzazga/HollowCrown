from pathlib import Path

from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import Filename, TextNode, TextProperties, TextPropertiesManager, TransparencyAttrib


class Letter:
    def __init__(self, app, font, message, objectives):
        self.height = 1.70
        self.width = 1.34
        self.margin = 0.19
        self.text_top = 0.55
        self.text_scale = 0.088
        self.initial_scale = 1.9
        self.ink = (0.17, 0.10, 0.06, 1)
        self.red_ink = (0.46, 0.06, 0.07, 1)
        self.closing_text = "Click or press E to begin"
        self.closing_actions = {"strike", "use", "jump"}
        self.open = True

        picture = Path(__file__).resolve().parent / "resources" / "parchment.png"
        self.sheet = DirectFrame(
            parent=app.aspect2d,
            frameColor=(1, 1, 1, 1),
            frameSize=(-self.width / 2, self.width / 2, -self.height / 2, self.height / 2),
            frameTexture=app.loader.loadTexture(Filename.fromOsSpecific(str(picture))),
        )
        self.sheet.setTransparency(TransparencyAttrib.MAlpha)
        self.prepare_styles()
        self.writing = OnscreenText(
            parent=self.sheet,
            text=self.compose(message, objectives),
            pos=(self.margin - self.width / 2, self.text_top),
            scale=self.text_scale,
            font=font,
            fg=self.ink,
            align=TextNode.ALeft,
            wordwrap=(self.width - 2 * self.margin) / self.text_scale,
        )
        self.closing = OnscreenText(parent=self.sheet, text=self.closing_text, pos=(0, -self.height / 2 - 0.07), scale=0.055, font=font, fg=(1, 1, 1, 1), align=TextNode.ACenter)
        self.hide()

    def prepare_styles(self):
        styles = TextPropertiesManager.getGlobalPtr()
        initial = TextProperties()
        initial.setTextColor(*self.red_ink)
        initial.setTextScale(self.initial_scale)
        styles.setProperties("letter-initial", initial)
        heading = TextProperties()
        heading.setTextColor(*self.red_ink)
        styles.setProperties("letter-heading", heading)

    @staticmethod
    def styled(style, text):
        return f"\1{style}\1{text}\2"

    def compose(self, message, objectives):
        opening = self.styled("letter-initial", message[0]) + message[1:]
        return "\n".join((opening, "", self.styled("letter-heading", "OBJECTIVES:"), "", *objectives))

    def closed_by(self, actions):
        if self.open and self.closing_actions.intersection(actions):
            self.open = False
            self.hide()
            return True
        return False

    def show(self):
        if self.open:
            self.sheet.show()

    def hide(self):
        self.sheet.hide()

    def remove(self):
        self.sheet.destroy()
