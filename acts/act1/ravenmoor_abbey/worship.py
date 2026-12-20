from panda3d.core import Vec3

from game.conversation import Line
from game.plot import Plot
from game.usable import Usable
from game.voice import Voice


class Worship(Plot):
    def __init__(self, mission, monks, remark):
        self.monks = monks
        self.remark = remark
        self.voice = Voice(mission.app.loader)
        self.answer = Line("Churchman", "", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")
        self.disturbed = False
        self.delay_between, self.since_start = 1.6, 0.0
        self.usables = [self.create_usable(monk) for monk in monks]
        for monk in monks:
            monk.appear()

    def create_usable(self, monk):
        usable = Usable("E     speak to the churchman", monk.place + Vec3(0, 0, 1.2), self.disturb)
        usable.reach = 2.4
        usable.clickable = True
        return usable

    def disturb(self):
        self.disturbed = True
        self.voice.speak(self.answer)

    def advance(self, dt, intent):
        self.since_start += dt
        for number, monk in enumerate(self.monks):
            if not monk.character.gesture and self.since_start > number * self.delay_between:
                monk.character.perform("pray")
            monk.advance(dt)
        for usable in self.usables:
            usable.available = not self.disturbed and not self.remark.speaking

    def show(self):
        self.voice.resume()

    def hide(self):
        self.voice.pause()

    def remove(self):
        self.voice.stop()
        for monk in self.monks:
            monk.remove()
