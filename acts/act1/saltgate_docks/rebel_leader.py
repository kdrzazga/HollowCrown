from game.unarmed import Unarmed


class RebelLeader(Unarmed):
    @property
    def targets(self):
        return [self] if self.exposed else []
