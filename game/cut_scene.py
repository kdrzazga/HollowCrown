from panda3d.core import Quat, Vec3

from game.controls import Intent
from game.conversation import Conversation
from game.plot import Plot


class Shot:
    def __init__(self, eye, aim, beside_player=False):
        self.eye, self.aim = Vec3(*eye), Vec3(*aim)
        self.beside_player = beside_player

    def placed(self, player):
        if not self.beside_player:
            return self.eye, self.aim
        turn = Quat()
        turn.setHpr((player.heading, 0, 0))
        body = player.body.getPos()
        return body + turn.xform(self.eye), body + turn.xform(self.aim)


class CutScene(Plot):
    def __init__(self, mission, lines, shots, actors, ready, walk_end=None):
        self.mission = mission
        self.lines = list(lines)
        self.shots = list(shots)
        self.actors = actors
        self.ready = ready
        self.walk_end = walk_end
        self.walk_reach = 1.0
        self.conversation = None
        self.started, self.finished = False, False
        self.after = []

    @property
    def holds_player(self):
        return self.started and not self.finished

    @property
    def speaker_place(self):
        return self.mission.player.body.getPos()

    @property
    def camera_shot(self):
        index = min(self.conversation.spoken, len(self.shots) - 1) if self.conversation else 0
        return self.shots[index].placed(self.mission.player)

    def advance(self, dt, intent):
        if not self.started:
            if self.ready():
                self.start()
            return
        if self.finished:
            return
        for actor in self.actors.values():
            actor.advance(dt)
        spoken = self.conversation.spoken
        self.conversation.advance(dt, intent.actions)
        if self.conversation.spoken != spoken:
            self.perform()
        if self.conversation.finished:
            self.finish()

    def start(self):
        self.started = True
        self.mission.announce("")
        self.mission.hud.hide()
        for actor in self.actors.values():
            actor.appear()
        self.conversation = Conversation(self.mission.app, self.mission.caption.font, self.lines)
        self.perform()

    def perform(self):
        line = self.conversation.line
        actor = self.actors.get(line.speaker) if line else None
        if line and line.gesture and actor:
            actor.character.perform(line.gesture)

    def finish(self):
        self.finished = True
        self.conversation.remove()
        self.conversation = None
        self.mission.hud.show()
        for actor in self.actors.values():
            actor.leave()
        for step in self.after:
            step()

    def player_intent(self, intent):
        if not self.holds_player:
            return intent
        return Intent(forward=1, quiet=True) if self.still_walking else Intent()

    @property
    def still_walking(self):
        return self.walk_end is not None and (self.walk_end - self.mission.player.body.getPos()).getXy().length() > self.walk_reach

    def show(self):
        if self.conversation:
            self.conversation.show()

    def hide(self):
        if self.conversation:
            self.conversation.hide()

    def remove(self):
        if self.conversation:
            self.conversation.remove()
            self.conversation = None
        for actor in self.actors.values():
            actor.remove()
