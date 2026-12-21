import math


class Usable:
    def __init__(self, text, place, use=None):
        self.text = text
        self.place = place
        self.use = use
        self.reach = 1.6
        self.half_angle = 50.0
        self.highest, self.lowest = 2.0, 0.0
        self.available = True
        self.clickable = False

    @property
    def prompt(self):
        return self.text

    def in_reach(self, player, sight):
        offset = self.place - player.body.getPos()
        if not self.available or offset.getXy().length() > self.reach or not self.lowest < offset.z < self.highest:
            return False
        if abs(self.turn_towards(player, offset)) > self.half_angle:
            return False
        return sight.clear(player.eyes, self.place)

    @staticmethod
    def turn_towards(player, offset):
        wanted = math.degrees(math.atan2(-offset.x, offset.y))
        return (wanted - player.heading + 180) % 360 - 180

    def awkwardness(self, player):
        offset = self.place - player.body.getPos()
        return offset.getXy().length() + abs(self.turn_towards(player, offset)) / self.half_angle

    def take(self):
        self.available = False
        self.use()


class Food(Usable):
    def __init__(self, name, healing, model, place, hero):
        super().__init__(f"E     eat the {name}     +{healing}", place)
        self.name = name
        self.healing = healing
        self.model = model
        self.hero = hero

    @property
    def prompt(self):
        return self.text if self.hero.hurt else f"You are not hurt, so leave the {self.name} for later"

    def take(self):
        if self.hero.hurt:
            self.available = False
            self.hero.eat(self.healing)
            self.model.hide()


class LockedDoor(Usable):
    def __init__(self, house, hero):
        super().__init__("E     unlock the door", house.keyhole)
        self.house = house
        self.hero = hero

    @property
    def prompt(self):
        if self.hero.character.keys_in_hand:
            return self.text
        if self.hero.strong_arms:
            return "E     break the door"
        key = self.hero.belt.key_of("keys")
        return f"{key}     take the keys in hand" if key else "The door is locked"

    def in_reach(self, player, sight):
        return not self.house.opened and super().in_reach(player, sight)

    def take(self):
        if self.hero.strong_arms and not self.hero.character.keys_in_hand:
            self.open()
            return
        self.hero.character.use_keys(self.open)

    def open(self):
        if self.available and not self.house.opened:
            self.available = False
            self.house.open()
