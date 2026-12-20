from game.conversation import Line
from game.orders import Storm
from game.talk import TalkPlot


class Assault(TalkPlot):
    def __init__(self, mission, warden, soldiers, gate):
        super().__init__(mission, warden)
        self.squad = [warden, *soldiers]
        self.gate = gate
        self.talking_distance = 4.5
        self.knight, self.warden_name = "Ser Aldren Vey", "Lantern Warden"
        self.brother = "Yes, he was talking to my brother, Caelan"
        self.nobody = "No, no idea."
        self.contacts = {self.brother: "caelan", self.nobody: "unknown"}
        self.replies = {
            self.brother: "Caelan Vey and the spy of Unbounded. Interesting!",
            self.nobody: "It would be weird if he acted alone.",
        }
        self.stage = self.wait_for_knight

    @property
    def company(self):
        return self.squad

    @property
    def camera_turn(self):
        return 20.0

    def opening_lines(self):
        return [
            Line(self.warden_name, "We heard Koobah was involved in conspiracy"),
            Line(self.knight, "Yes"),
            Line(self.warden_name, "Did you saw this Koobah talking to anyone before this action?"),
        ]

    def closing_lines(self, answer):
        return [
            Line(self.knight, answer),
            Line(self.warden_name, self.replies[answer]),
            Line(self.warden_name, "Anyway, we are at the abbey now. Our intelligence says, the leader of Unbounded is hiding here. Probably he took monks as hostages."),
            Line(self.warden_name, "We need to be careful. Your orders are to kill any Unbounded at sight, like usual. We will support you."),
            Line(self.warden_name, "We will go thru the main gate. Cover us, using your crossbow."),
        ]

    def wait_for_knight(self, dt, intent):
        if self.mission.letter.open:
            return
        if self.mission.app.story.get("koobah_contact"):
            self.storm()
        elif self.ready_to_talk:
            self.begin(self.opening_lines(), self.contacts)
            self.stage = self.ask

    def attend(self, dt):
        for person in self.squad:
            person.attend(dt, self.mission.player.body.getPos())

    def ask(self, dt, intent):
        self.attend(dt)
        answer = self.converse(dt, intent)
        if answer:
            self.mission.app.story["koobah_contact"] = self.contacts[answer]
            self.begin(self.closing_lines(answer))
            self.stage = self.give_orders

    def give_orders(self, dt, intent):
        self.attend(dt)
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.mission.tell(self.mission.help_text, self.mission.help_seconds)
            self.storm()

    def storm(self):
        for person, place in zip(self.squad, self.gate):
            person.take_order(Storm(place))
        self.stage = self.watch_assault

    def watch_assault(self, dt, intent):
        if any(person.alive for person in self.squad):
            return
        if self.mission.hero.alive:
            self.mission.tell("The gate is mined. There must be another way into the abbey.")
        self.stage = self.rest
