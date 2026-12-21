class Purse:
    def __init__(self, story):
        self.story = story
        self.silver = story.get("silver", 0)

    def add(self, silver):
        self.silver += silver

    def can_pay(self, price):
        return self.silver >= price

    def pay(self, price):
        self.silver -= price
        self.bank()

    def bank(self):
        self.story["silver"] = self.silver
