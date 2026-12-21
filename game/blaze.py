from panda3d.core import Vec3

from game.explosion import Effect, Puff


class Flame:
    def __init__(self, place):
        self.place = place
        self.radius = 0.75
        self.lowest, self.highest = -0.8, 1.6
        self.until_puff = 0.0

    def touches(self, place):
        offset = place - self.place
        return self.lowest < offset.z < self.highest and offset.getXy().length() < self.radius

    def lies_between(self, start, end):
        path = end - start
        length = path.getXy().lengthSquared()
        share = max(0.0, min(1.0, (self.place - start).getXy().dot(path.getXy()) / length)) if length else 0.0
        return self.touches(start + path * share)


class Blaze(Effect):
    def __init__(self, level, burning, catching):
        super().__init__(level, (0, 0, 0), "blaze", 31)
        self.flames = [Flame(place) for place in burning]
        self.waiting = [Flame(place) for place in catching]
        self.spreading = False
        self.spreading_interval, self.until_next = 2.0, 0.0
        self.burn_damage, self.burn_interval, self.until_burn = 8.0, 0.3, 0.0
        self.shown_flames, self.visible_distance = 12, 45.0
        self.choosing_interval, self.until_choice = 0.4, 0.0
        self.puff_interval, self.smoke_share = 0.075, 0.14
        self.nearest = []
        self.fire = [self.create_fire(number) for number in range(120)]
        self.smoke = [self.create_smoke() for _ in range(30)]

    def create_fire(self, number):
        color = ((1.0, 0.42, 0.10, 0.75), (1.0, 0.62, 0.20, 0.70), (1.0, 0.82, 0.42, 0.55))[number % 3]
        return Puff(self.floating("flame", True), color, (0, 0, 0), (0, 0, 0), (0.95, 0.18), 1.0, delay=-1.0)

    def create_smoke(self):
        return Puff(self.floating("smoke", False), (0.07, 0.07, 0.08, 0.40), (0, 0, 0), (0, 0, 0), (0.6, 2.4), 1.0, delay=-1.0)

    def break_out(self):
        self.spreading = True

    def lies_between(self, start, end):
        return any(flame.lies_between(start, end) for flame in self.flames)

    def advance(self, dt, eyes):
        if self.spreading and self.waiting:
            self.until_next -= dt
            if self.until_next <= 0:
                self.until_next = self.spreading_interval
                self.flames.append(self.waiting.pop(0))
        self.until_choice -= dt
        if self.until_choice <= 0:
            self.until_choice = self.choosing_interval
            near = [flame for flame in self.flames if (flame.place - eyes).length() < self.visible_distance]
            self.nearest = sorted(near, key=lambda flame: (flame.place - eyes).length())[:self.shown_flames]
        for flame in self.nearest:
            self.feed(flame, dt)
        for puff in (*self.fire, *self.smoke):
            puff.advance(dt)

    def feed(self, flame, dt):
        flame.until_puff -= dt
        if flame.until_puff > 0:
            return
        flame.until_puff = self.puff_interval
        chance = self.chance
        aside = Vec3(chance.uniform(-0.4, 0.4), chance.uniform(-0.4, 0.4), chance.uniform(0.1, 0.3))
        smoking = chance.random() < self.smoke_share
        puff = next((puff for puff in (self.smoke if smoking else self.fire) if puff.finished), None)
        if puff and smoking:
            puff.launch(flame.place + aside + Vec3(0, 0, 1.2), Vec3(0, 0, chance.uniform(0.9, 1.5)), chance.uniform(1.6, 2.4))
        elif puff:
            puff.launch(flame.place + aside, Vec3(-aside.x * 0.8, -aside.y * 0.8, chance.uniform(1.3, 2.4)), chance.uniform(0.45, 0.85))

    def burn(self, dt, people):
        self.until_burn -= dt
        if self.until_burn > 0:
            return
        self.until_burn = self.burn_interval
        for person in people:
            flame = next((flame for flame in self.flames if flame.touches(person.place)), None)
            if flame and person.alive:
                person.lose_health(self.burn_damage, flame)
