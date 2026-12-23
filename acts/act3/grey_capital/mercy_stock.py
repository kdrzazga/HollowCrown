from game.belt import BeltItem


class MercyStock:
    def __init__(self, mission):
        self.mission = mission
        self.doses = 0
        self.numbers = "No", "One", "Two", "Three", "Four", "Five", "Six"

    @staticmethod
    def spoken(count):
        return f"{count} dose{'' if count == 'One' or count == 'one' else 's'} of Mercy"

    @property
    def words(self):
        return self.spoken(self.numbers[self.doses])

    def add(self, count):
        self.doses += count
        belt = self.mission.hero.belt
        if not belt.carries("Mercy"):
            belt.add(BeltItem("Mercy", "mercy.png", use=self.drink, count=lambda: self.doses))

    def spend(self, count):
        self.doses -= count
        if not self.doses:
            self.mission.hero.belt.remove("Mercy")

    def drink(self):
        mission = self.mission
        if not self.doses or not mission.hero.alive or mission.plot.holds_player:
            return
        if not mission.poisoned_well.sick:
            mission.tell("Aldren is not sick. Somebody else needs it more.", 4.0)
            return
        self.spend(1)
        mission.poisoned_well.cure()
        mission.tell("Aldren drinks a dose of Mercy. The sickness is gone.", 5.0)
