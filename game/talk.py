from game.controls import Intent
from game.conversation import Conversation
from game.plot import Plot


class TalkPlot(Plot):
    def __init__(self, mission, partner):
        self.mission = mission
        self.partner = partner
        self.talking_distance = 2.4
        self.disarming = True
        self.needs_peace = True
        self.conversation = None
        self.stage = self.rest

    @property
    def holds_player(self):
        return self.conversation is not None

    @property
    def speaker_place(self):
        return self.partner.place

    @property
    def ready_to_talk(self):
        mission = self.mission
        near = (self.partner.place - mission.player.body.getPos()).length() < self.talking_distance
        return near and mission.hero.alive and mission.player.grounded and not (self.needs_peace and mission.battle.hero_hunted)

    def begin(self, lines, choices=()):
        if self.conversation:
            self.conversation.remove()
        if self.disarming:
            self.mission.hero.character.put_everything_away()
        self.mission.announce("")
        self.mission.hud.hide()
        self.conversation = Conversation(self.mission.app, self.mission.caption.font, lines, choices)
        self.perform()

    def perform(self):
        line = self.conversation.line
        if line and line.gesture:
            self.partner.character.perform(line.gesture)

    def converse(self, dt, intent):
        spoken = self.conversation.spoken
        choice = self.conversation.advance(dt, intent.actions)
        if self.conversation.spoken != spoken:
            self.perform()
        return choice

    def end_talk(self):
        self.conversation.remove()
        self.conversation = None
        self.mission.hud.show()

    def advance(self, dt, intent):
        self.stage(dt, intent)

    def rest(self, dt, intent):
        return

    def player_intent(self, intent):
        return Intent() if self.holds_player else intent

    def show(self):
        if self.conversation and not self.conversation.finished:
            self.conversation.show()

    def hide(self):
        if self.conversation:
            self.conversation.hide()

    def remove(self):
        if self.conversation:
            self.conversation.remove()
            self.conversation = None
