from game.conversation import Line
from game.plot import Plot


class ErrandLines:
    def __init__(self, contact_name, offer, reminder, report, closing):
        self.knight, self.contact_name = "Ser Aldren Vey", contact_name
        self.offer, self.reminder, self.report, self.closing = offer, reminder, report, closing

    def ask(self, text, mp3=None):
        return Line(self.knight, text, mp3=mp3)

    def answer(self, text, gesture=None, lie=False, mp3=None):
        return Line(self.contact_name, text, gesture, mp3=mp3, lie=lie)


class Errand(Plot):
    def __init__(self, mission, contact, story_key, deed, lines):
        self.mission = mission
        self.contact = contact
        self.story_key, self.deed = story_key, deed
        self.lines = lines
        self.accepted, self.solved = False, False
        self.reading_seconds = 11.0
        self.stage = self.rest
        if self.outcome:
            self.replace_topic(lines.offer, lines.closing, lines.after(self.outcome))

    @property
    def outcome(self):
        return self.mission.app.story.get(self.story_key)

    @property
    def usables(self):
        return []

    @property
    def tracker(self):
        return ""

    def propose(self, *endings):
        contact, lines = self.contact, self.lines
        contact.topics[lines.offer] = lines.offered()
        contact.consequences[lines.offer] = self.accept
        contact.decisions[lines.report] = [choice for choice, *_ in endings]
        for choice, reply, outcome, points in endings:
            contact.replies[choice] = reply
            contact.consequences[choice] = lambda outcome=outcome, points=points: self.finish(outcome, points)

    def replace_topic(self, old, new, lines):
        self.contact.topics = {new if question == old else question: lines if question == old else answer for question, answer in self.contact.topics.items()}

    def accept(self):
        self.accepted = True
        self.replace_topic(self.lines.offer, self.lines.reminder, self.lines.reminded())

    def solve(self):
        self.solved = True
        self.replace_topic(self.lines.reminder if self.accepted else self.lines.offer, self.lines.report, self.lines.reported())

    def finish(self, outcome, points):
        mission = self.mission
        mission.app.story[self.story_key] = outcome
        mission.experience.earn(self.deed, points)
        mission.app.experience = mission.experience.total
        mission.purse.bank()
        self.replace_topic(self.lines.report, self.lines.closing, self.lines.after(outcome))

    def advance(self, dt, intent):
        self.stage(dt)

    def rest(self, dt):
        return
