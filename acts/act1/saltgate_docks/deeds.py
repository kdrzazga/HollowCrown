class Deeds:
    def __init__(self, experience, battle, trap, hero):
        self.experience = experience
        self.battle = battle
        self.trap = trap
        self.hero = hero
        self.kill_points = 1
        self.trap_points = 20
        self.slaughter_size, self.slaughter_points = 5, 2
        self.dogs_points = 20
        self.unarmed_points = 74
        self.counted = {enemy for enemy in battle.enemies if not enemy.alive}
        self.caged_dogs = [dog for dog in battle.dogs if not dog.shut_in]
        self.trap_judged, self.dogs_judged = False, False

    def advance(self):
        self.count_kills()
        if self.trap.landed and not self.trap_judged:
            self.trap_judged = True
            self.judge_trap()
        if not self.dogs_judged and self.dogs_attacked_rebel():
            self.dogs_judged = True
            self.experience.earn("Dogs set on rebels", self.dogs_points)

    def count_kills(self):
        for enemy in self.battle.enemies:
            if not enemy.alive and enemy not in self.counted:
                self.counted.add(enemy)
                self.experience.earn("Enemies killed ({})", self.kill_points)

    def judge_trap(self):
        crushed = len(self.trap.crushed.intersection(self.battle.enemies))
        if crushed:
            self.experience.earn("Crate trap", self.trap_points)
        if crushed >= self.slaughter_size:
            self.experience.earn("Crushed at once ({})", self.slaughter_points, crushed)

    def judge_weapons(self):
        if not self.hero.attacked:
            self.experience.earn("No weapons used", self.unarmed_points)

    def dogs_attacked_rebel(self):
        return any(not dog.attacked.isdisjoint(self.battle.rebels) for dog in self.caged_dogs)
