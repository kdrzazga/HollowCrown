from game.conversation import Line
from game.orders import GoAway, LeadTheWay, StayClose
from game.talk import TalkPlot


class Briefing(TalkPlot):
    def __init__(self, mission, soldier, stages, way_out):
        super().__init__(mission, soldier)
        self.talking_distance = 2.8
        self.knight, self.soldier_name = "Ser Aldren Vey", "Crown Soldier"
        self.lead = "You go forward. I'm behind you, helping with my crossbow."
        self.together = "Sure, let's fight side by side. Two swords against rebels."
        self.alone = "I don't need help. Dismiss, soldier!"
        self.orders = {self.lead: LeadTheWay(stages), self.together: StayClose(), self.alone: GoAway(way_out)}
        self.rewards = {self.lead: ("Crown soldier sent ahead", 20), self.together: ("Crown soldier at your side", 10)}
        self.order = None
        self.stage = self.wait_for_knight

    def opening_lines(self):
        return [
            Line(self.soldier_name, "Sir! I was assigned to help you with your task."),
            Line(self.soldier_name, "I'm awaiting your orders!"),
        ]

    def wait_for_knight(self, dt, intent):
        if not self.partner.alive:
            self.stage = self.rest
        elif self.ready_to_talk:
            self.begin(self.opening_lines(), self.orders)
            self.stage = self.talk

    def talk(self, dt, intent):
        self.partner.attend(dt, self.mission.player.body.getPos())
        choice = self.converse(dt, intent)
        if choice:
            self.order = choice
            self.begin([Line(self.knight, choice)])
            self.stage = self.send_off

    def send_off(self, dt, intent):
        self.partner.attend(dt, self.mission.player.body.getPos())
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.partner.take_order(self.orders[self.order])
            if self.order in self.rewards:
                self.mission.experience.earn(*self.rewards[self.order])
            self.stage = self.watch_soldier

    def watch_soldier(self, dt, intent):
        if not self.partner.alive:
            self.mission.tell("The Crown soldier has fallen.")
            self.stage = self.rest
