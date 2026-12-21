from game.conversation import Line
from game.orders import Storm
from game.talk import TalkPlot



class Squad:
    def __init__(self, members, foes):
        self.members = members
        self.foes = foes
        self.close_enough = 0.8
        self.longest_wait = 8.0
        self.waited = 0.0
        self.charging = False

    @property
    def target(self):
        return next((foe for foe in self.foes if foe.alive), None)

    @property
    def ready(self):
        alive = [member for member in self.members if member.alive]
        return all(member.distance_to(member.order.rally) < self.close_enough and not member.character.action for member in alive)

    def advance(self, dt):
        if self.charging or self.target:
            return
        self.waited += dt
        self.charging = self.ready or self.waited > self.longest_wait


class Assault(TalkPlot):
    def __init__(self, mission, warden, soldiers, marksman, foes, gate, rally):
        super().__init__(mission, warden)
        self.squad = Squad([warden, *soldiers], foes)
        self.marksman = marksman
        self.gate, self.rally = gate, rally
        self.talking_distance = 4.5
        self.knight, self.warden_name, self.marksman_name = "Ser Aldren Vey", "Lantern Warden", "Ser Mara Venn"
        self.brother = "Yes, he was talking to my brother, Caelan"
        self.nobody = "No, no idea."
        self.contacts = {self.brother: "caelan", self.nobody: "unknown"}
        self.replies = {
            self.brother: Line(self.warden_name, "Caelan Vey and the spy of Unbounded. Interesting!", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.nobody: Line(self.warden_name, "It would be weird if he acted alone.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        }
        self.recordings = {self.brother: "acts/act1/ravenmoor_abbey/resources/disturb.mp3", self.nobody: "acts/act1/ravenmoor_abbey/resources/disturb.mp3"}
        self.stage = self.wait_for_knight

    @property
    def company(self):
        return [*self.squad.members, self.marksman]

    @property
    def camera_turn(self):
        return 20.0

    def opening_lines(self):
        return [
            Line(self.warden_name, "We heard Koobah was involved in conspiracy", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Yes", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.warden_name, "Did you saw this Koobah talking to anyone before this action?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def closing_lines(self, answer):
        return [
            Line(self.knight, answer, mp3=self.recordings[answer]),
            self.replies[answer],
            Line(self.warden_name, "Anyway, we are at the abbey now. Our intelligence says, the leader of Unbounded is hiding here. Probably he took monks as hostages.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.warden_name, "We need to be careful. Your orders are to kill any Unbounded at sight, like usual. We will support you.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.warden_name, "We will go thru the main gate. Cover us, using your crossbow.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.marksman_name, "I'll stay back. I don't walk into gates.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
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
        for person in self.squad.members:
            person.attend(dt, self.mission.player.body.getPos())
        self.marksman.attend(self.mission.player.body.getPos())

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
        self.marksman.support()
        for person, rally, place in zip(self.squad.members, self.rally, self.gate):
            person.take_order(Storm(self.squad, rally, place))
        self.stage = self.watch_assault

    def watch_assault(self, dt, intent):
        self.squad.advance(dt)
        if any(person.alive for person in self.squad.members):
            return
        if self.mission.hero.alive:
            self.mission.tell("The gate is mined. There must be another way into the abbey.")
        self.stage = self.rest
