from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode

from game.voice import Voice


class Line:
    def __init__(self, speaker, text, gesture=None, mp3=None, duration=None, lie=False):
        self.speaker = speaker
        self.text = text
        self.gesture = gesture
        self.mp3 = mp3
        self.duration = duration
        self.lie = lie


class Conversation:
    def __init__(self, app, font, lines, choices=()):
        self.lines = list(lines)
        self.choices = list(choices)
        self.voice = Voice(app.loader)
        self.truthsight = app.sheet.graft_rank("Truthsight") > 0
        self.keys = [f"belt {number}" for number in range(1, len(self.choices) + 1)]
        self.continuing_actions = {"strike", "use", "jump"}
        self.shortest_time = 0.4
        self.breath = 0.5
        self.letters_read = 18.0
        self.spoken = 0
        self.since_line, self.since_voice = 0.0, 0.0
        self.usual_choices, self.choice_height = 4, 0.08
        extra_choices = max(0, len(self.choices) - self.usual_choices)
        self.width, self.height, self.margin = 2.10, 0.52 + extra_choices * self.choice_height, 0.06
        gold, white = (0.93, 0.76, 0.42, 1), (1, 1, 1, 1)
        self.panel = DirectFrame(parent=app.a2dBottomCenter, pos=(0, 0, 0.05), frameColor=(0.04, 0.03, 0.04, 0.82), frameSize=(-self.width / 2, self.width / 2, 0, self.height))
        left = self.margin - self.width / 2
        self.name = self.write(font, (left, self.height - 0.085), 0.062, gold)
        self.words = self.write(font, (left, self.height - 0.175), 0.064, white)
        self.words.setWordwrap((self.width - 2 * self.margin) / 0.064)
        self.hint = self.write(font, (self.width / 2 - self.margin, 0.035), 0.045, gold, TextNode.ARight)
        self.say()

    def write(self, font, place, scale, color, align=TextNode.ALeft):
        return OnscreenText(parent=self.panel, text="", pos=place, scale=scale, font=font, fg=color, align=align, mayChange=True)

    @property
    def line(self):
        return self.lines[self.spoken] if self.spoken < len(self.lines) else None

    @property
    def choosing(self):
        return not self.line and bool(self.choices)

    @property
    def finished(self):
        return not self.line and not self.choices

    @property
    def spoken_out(self):
        if self.voice.sound and self.line.duration:
            return self.since_line > self.line.duration + self.breath
        return self.since_voice > self.breath and self.since_line > len(self.line.text) / self.letters_read

    def hurried(self, actions):
        return self.since_line > self.shortest_time and bool(self.continuing_actions.intersection(actions))

    def say(self):
        self.voice.speak(self.line)
        if self.line:
            lying = "     (Truthsight: a lie)" if self.truthsight and self.line.lie else ""
            self.name.setText(self.line.speaker + lying)
            self.words.setText(self.line.text)
            self.hint.setText("E     continue")
        elif self.choices:
            self.name.setText("Your choice")
            self.words.setText("\n".join(f"{number}     {choice}" for number, choice in enumerate(self.choices, 1)))
            self.hint.setText(f"Press 1 to {len(self.choices)}")

    def advance(self, dt, actions):
        self.since_line += dt
        self.since_voice = self.since_voice + dt if self.voice.finished else 0.0
        if self.choosing:
            return next((self.choices[self.keys.index(action)] for action in actions if action in self.keys), None)
        if self.line and (self.spoken_out or self.hurried(actions)):
            self.spoken += 1
            self.since_line, self.since_voice = 0.0, 0.0
            self.say()
        return None

    def show(self):
        self.panel.show()
        self.voice.resume()

    def hide(self):
        self.panel.hide()
        self.voice.pause()

    def remove(self):
        self.voice.stop()
        self.panel.destroy()
