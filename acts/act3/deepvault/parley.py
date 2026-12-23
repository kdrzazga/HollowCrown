from panda3d.core import Vec3

from game.talk import TalkPlot
from game.usable import Usable


class Parley(TalkPlot):
    def __init__(self, mission, partner, prompt, place=None):
        super().__init__(mission, partner)
        self.met = False
        self.replies, self.consequence = {}, None
        self.usable = Usable(prompt, place or partner.place + Vec3(0, 0, 1.2), self.open_talk)
        self.usable.reach = 2.8

    def greeting(self):
        raise NotImplementedError

    def answers(self):
        raise NotImplementedError

    def open_talk(self):
        self.offer(self.greeting())
        self.met = True

    def offer(self, lines, replies=None):
        self.replies = replies or self.answers()
        self.begin(lines, list(self.replies))
        self.stage = self.decide

    def decide(self, dt, intent):
        choice = self.converse(dt, intent)
        if choice:
            lines, self.consequence = self.replies[choice]
            self.begin(lines)
            self.stage = self.finish

    def finish(self, dt, intent):
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.stage = self.rest
            self.usable.available = True
            if self.consequence:
                self.consequence()
