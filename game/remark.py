from game.plot import Plot
from game.voice import Voice


class Remark(Plot):
    def __init__(self, mission, line, noticed):
        self.mission = mission
        self.line = line
        self.noticed = noticed
        self.voice = Voice(mission.app.loader)
        self.breath = 0.8
        self.since_start = 0.0
        self.stage = self.wait

    @property
    def speaking(self):
        return self.stage == self.speak

    def advance(self, dt, intent):
        self.stage(dt)

    def wait(self, dt):
        if self.mission.hero.alive and self.noticed():
            self.mission.announce(self.line.text)
            self.voice.speak(self.line)
            self.stage = self.speak

    def speak(self, dt):
        self.since_start += dt
        if self.since_start > self.line.duration + self.breath or not self.mission.hero.alive:
            self.voice.stop()
            self.clear_caption()
            self.stage = self.rest

    def clear_caption(self):
        caption = self.mission.caption
        if caption.label.getText() == self.line.text:
            caption.clear()

    def rest(self, dt):
        return

    def show(self):
        self.voice.resume()

    def hide(self):
        self.voice.pause()

    def remove(self):
        self.voice.stop()
