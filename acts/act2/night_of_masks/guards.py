from acts.act2.crucible.garrison import Garrison


class PalaceGuard(Garrison):
    def __init__(self, character, marker, level, masquerade):
        super().__init__(character, marker, level)
        self.masquerade = masquerade
        self.full_health = self.health = 90.0
        self.seeing_distance, self.seeing_half_angle = 14.0, 80.0

    def suspects(self, stranger):
        return self.masquerade.gives_himself_away(stranger)

    def notices(self, stranger, sight):
        return self.suspects(stranger) and super().notices(stranger, sight)


class GardenGuard(PalaceGuard):
    def __init__(self, character, marker, level, masquerade):
        super().__init__(character, marker, level, masquerade)
        self.full_health = self.health = 70.0
        self.seeing_distance, self.seeing_half_angle = 9.0, 65.0

    def suspects(self, stranger):
        return self.masquerade.in_garden(stranger.place) or super().suspects(stranger)
