from direct.gui.OnscreenText import OnscreenText
from direct.interval.IntervalGlobal import Func, Sequence, Wait
from panda3d.core import Filename, MovieAudio, SamplerState, TextNode


class SpokenPart:
    def __init__(self, loader, sound_path, text=""):
        path = Filename.fromOsSpecific(str(sound_path))
        self.sound = loader.loadSfx(path)
        self.text = text
        self.seconds = MovieAudio.get(path).open().length()


class Caption:
    def __init__(self, app, font_path):
        self.app = app
        self.scale = 0.072
        self.side_margin = 0.06
        self.top_margin = 0.08
        self.sharpness = 80
        self.font = app.loader.loadFont(Filename.fromOsSpecific(str(font_path)).getFullpath())
        if self.font.getPixelsPerUnit() != self.sharpness:
            self.prepare_font()
        self.label = OnscreenText(
            parent=app.a2dTopCenter,
            pos=(0, -self.top_margin),
            scale=self.scale,
            font=self.font,
            fg=(1, 1, 1, 1),
            align=TextNode.ACenter,
            mayChange=True,
        )
        self.fit_to_window()
        app.accept("aspectRatioChanged", self.fit_to_window)

    def prepare_font(self):
        self.font.setPixelsPerUnit(self.sharpness)
        self.font.setPageSize(512, 512)
        self.font.setTextureMargin(8)
        self.font.setMinfilter(SamplerState.FT_linear_mipmap_linear)

    def fit_to_window(self):
        width = self.app.a2dRight - self.app.a2dLeft - 2 * self.side_margin
        self.label.setWordwrap(width / self.scale)

    def show(self, text, background=None):
        words = self.label.textNode
        if background:
            words.setCardColor(*background)
            words.setCardAsMargin(0.5, 0.5, 0.25, 0.25)
            words.setCardDecal(True)
        else:
            words.clearCard()
        self.label.setText(text)

    def clear(self):
        self.label.textNode.clearCard()
        self.label.setText("")

    def remove(self):
        self.app.ignore("aspectRatioChanged")
        self.label.destroy()


class Narration:
    def __init__(self, logo, caption, opening, parts):
        self.logo = logo
        self.caption = caption
        self.opening = opening
        self.parts = parts
        self.pause = 1.0
        self.sequence = Sequence(*self.opening_steps(), *self.spoken_steps())

    def opening_steps(self):
        return [Func(self.logo.show), *self.play_steps(self.opening), Func(self.logo.hide)]

    def spoken_steps(self):
        steps = []
        for part in self.parts:
            if steps:
                steps.append(Wait(self.pause))
            steps += self.play_steps(part)
        return steps

    def play_steps(self, part):
        return [Func(self.caption.show, part.text), Func(part.sound.play), Wait(part.seconds), Func(self.caption.clear)]

    def start(self):
        self.sequence.start()

    def stop(self):
        self.sequence.pause()
        self.logo.hide()
        self.caption.clear()
        for part in (self.opening, *self.parts):
            part.sound.stop()
