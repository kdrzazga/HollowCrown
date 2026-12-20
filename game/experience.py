class Reward:
    def __init__(self, deed):
        self.deed = deed
        self.times, self.points = 0, 0

    def add(self, times, points):
        self.times += times
        self.points += points


class Experience:
    def __init__(self, gained_before):
        self.gained_before = gained_before
        self.rewards = {}

    def earn(self, deed, points, times=1):
        self.rewards.setdefault(deed, Reward(deed)).add(times, points * times)

    @property
    def gained(self):
        return sum(reward.points for reward in self.rewards.values())

    @property
    def total(self):
        return self.gained_before + self.gained

    def summary(self):
        lines = [f"{reward.deed.format(reward.times)}: {reward.points:+d}" for reward in self.rewards.values()]
        return [*lines, "", f"Gained: {self.gained} XP", f"Total: {self.total} XP"]
