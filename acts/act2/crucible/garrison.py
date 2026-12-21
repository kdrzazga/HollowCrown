from game.enemy import Sentry


class Garrison(Sentry):
    def notices(self, stranger, sight):
        if not stranger.alive or self.distance_to(stranger.place) > self.seeing_distance:
            return False
        return abs(self.bearing(stranger.place)) < self.seeing_half_angle and sight.sees(self.place, stranger.place)


class CloseSoldier(Garrison):
    def __init__(self, character, marker, level):
        super().__init__(character, marker, level)
        self.full_health = self.health = 90.0
        self.seeing_distance, self.seeing_half_angle = 18.0, 110.0
        self.tracking_distance = 80.0
        self.attack_rest, self.extra_rest = 1.3, 0.4
        self.running_distance = 1.5
        self.blocking_chance = 0.55
