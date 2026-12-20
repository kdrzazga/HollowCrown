class Deeds:
    def __init__(self, experience, battle, hero):
        self.experience = experience
        self.battle = battle
        self.hero = hero
        self.kill_points = 1
        self.unarmed_points = 74
        self.counted = {enemy for enemy in battle.enemies if not enemy.alive}

    def advance(self):
        for enemy in self.battle.enemies:
            if not enemy.alive and enemy not in self.counted:
                self.counted.add(enemy)
                self.experience.earn("Enemies killed ({})", self.kill_points)

    def judge_weapons(self):
        if self.battle.rebels and not any(fighter.attacked for fighter in (self.hero, *self.battle.allies)):
            self.experience.earn("No weapons used", self.unarmed_points)
