class Training:
    def __init__(self, name, effect):
        self.name = name
        self.effect = effect
        self.rank = 0


class GraftOption:
    def __init__(self, name, effect):
        self.name = name
        self.effect = effect


class GraftSlot:
    def __init__(self, name, first, second):
        self.name = name
        self.options = (first, second)
        self.chosen = None
        self.rank = 0

    @property
    def awake(self):
        return self.chosen is not None


class ArmourPiece:
    def __init__(self, name, price, effect):
        self.name = name
        self.key = name.lower()
        self.price = price
        self.effect = effect
        self.worn = False


class CharacterSheet:
    def __init__(self):
        self.experience_per_point = 25
        self.converted_experience = 0
        self.ley_points = 0
        self.highest_training = 5
        self.waking_cost, self.strengthening_cost, self.highest_graft = 4, 3, 2
        self.health_per_vigor = 20.0
        self.damage_share_per_rank = 0.15
        self.noticing_share_per_rank = 0.08
        self.trainings = {
            "Blade": Training("Blade", "Sword blows hit harder"),
            "Crossbow": Training("Crossbow", "Bolts hit harder"),
            "Shadow": Training("Shadow", "Enemies notice you from closer"),
            "Vigor": Training("Vigor", "More health"),
            "Tongue": Training("Tongue", "More ways to talk people round"),
        }
        self.cuirass = ArmourPiece("Cuirass", 45, "-25% damage taken")
        self.helmet = ArmourPiece("Helmet", 30, "+30 health")
        self.axe = ArmourPiece("Axe", 60, "Two-handed, 1.75x sword damage")
        self.cuirass_share, self.helmet_health = 0.75, 30.0
        self.grafts = [
            GraftSlot("Eyes", GraftOption("Soulsight", "Z: see enemies through walls"), GraftOption("Truthsight", "Spot lies in dialogue")),
            GraftSlot("Arms", GraftOption("Ironhand", "Break locked doors"), GraftOption("Wardweave", "Deflect arrows")),
            GraftSlot("Legs", GraftOption("Stormstride", "Faster sprint"), GraftOption("Featherfall", "No damage from falls")),
            GraftSlot("Skin", GraftOption("Shadowskin", "Invisibility in darkness"), GraftOption("Ashward", "Resistance to the Greying")),
            GraftSlot("Skull", GraftOption("Echo", "Hear thoughts"), GraftOption("Dominion", "R: an enemy fights for you")),
        ]

    def convert(self, experience):
        points = (experience - self.converted_experience) // self.experience_per_point
        if points > 0:
            self.ley_points += points
            self.converted_experience += points * self.experience_per_point

    def training_cost(self, training):
        return training.rank + 1

    def can_train(self, training):
        return training.rank < self.highest_training and self.ley_points >= self.training_cost(training)

    def train(self, training):
        if self.can_train(training):
            self.ley_points -= self.training_cost(training)
            training.rank += 1

    def can_wake(self, slot):
        return not slot.awake and self.ley_points >= self.waking_cost

    def wake(self, slot, option):
        if self.can_wake(slot):
            self.ley_points -= self.waking_cost
            slot.chosen, slot.rank = option, 1

    def can_strengthen(self, slot):
        return slot.awake and slot.rank < self.highest_graft and self.ley_points >= self.strengthening_cost

    def strengthen(self, slot):
        if self.can_strengthen(slot):
            self.ley_points -= self.strengthening_cost
            slot.rank += 1

    def graft_rank(self, option_name):
        return next((slot.rank for slot in self.grafts if slot.awake and slot.chosen.name == option_name), 0)

    def rank(self, name):
        return self.trainings[name].rank

    @property
    def full_health(self):
        return 100.0 + self.health_per_vigor * self.rank("Vigor") + (self.helmet_health if self.helmet.worn else 0.0)

    @property
    def armour(self):
        return [self.cuirass, self.helmet]

    @property
    def wares(self):
        return [*self.armour, self.axe]

    @property
    def armour_share(self):
        return self.cuirass_share if self.cuirass.worn else 1.0

    def buy(self, piece, purse):
        if not piece.worn and purse.can_pay(piece.price):
            piece.worn = True
            purse.pay(piece.price)
            gear = purse.story.setdefault("gear", [])
            if piece.key not in gear:
                gear.append(piece.key)

    def remember_gear(self, story):
        for piece in self.wares:
            piece.worn = piece.worn or piece.key in story.get("gear", [])

    @property
    def blade_share(self):
        return 1.0 + self.damage_share_per_rank * self.rank("Blade")

    @property
    def crossbow_share(self):
        return 1.0 + self.damage_share_per_rank * self.rank("Crossbow")

    @property
    def noticing_share(self):
        return 1.0 - self.noticing_share_per_rank * self.rank("Shadow")
