from game.conversation import Line
from game.plot import Plot


class WorkshopLines:
    def __init__(self):
        self.smith = "Master Oduvar"
        self.question = "I want to buy your services."

    def terms(self):
        return [
            Line(self.smith, "Five silver buys one measure of ley-iron. Four measures wake a graft. Training your arm costs less.", "name_price", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.smith, "And for a man the Order wants dead, a Warden's cuirass and a helmet, taken off men who don't need them. And a two-handed axe that splits a shield like kindling. They cost what they're worth.", "test_tools", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.smith, "No silver? The dead of this town carry some, and they never argue. Tessaly pays for errands too.", "laugh", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.smith, "Now, sit. Let us see what we can do for you.", "test_tools", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]


class Workshop(Plot):
    def __init__(self, mission, contact, strengthening):
        self.mission, self.contact = mission, contact
        self.lines = WorkshopLines()
        self.point_price = 5
        self.awaited = False
        contact.topics[self.lines.question] = self.lines.terms()
        contact.consequences[self.lines.question] = self.expect
        contact.partings.add(self.lines.question)
        self.finish_errand = contact.consequences.get(strengthening)
        if self.finish_errand:
            contact.consequences[strengthening] = self.strengthen
            contact.partings.add(strengthening)

    def expect(self):
        self.awaited = True

    def strengthen(self):
        self.finish_errand()
        self.expect()

    def advance(self, dt, intent):
        if self.awaited and not self.contact.holds_player:
            self.awaited = False
            self.mission.leave = self.open

    def open(self):
        self.mission.leave = None
        self.mission.pause()
        self.mission.app.stats.open_for_service(self.mission.purse, self.point_price, self.close)

    def close(self):
        self.mission.apply_sheet()
        self.mission.resume()
