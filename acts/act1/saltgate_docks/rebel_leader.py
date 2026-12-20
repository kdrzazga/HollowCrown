from game.bystander import Bystander
from game.combatant import Recoil


class RebelLeader(Bystander):
    def __init__(self, character, marker, level, lighting):
        super().__init__(character, marker, level, lighting)
        self.width, self.height = 0.34, 1.60
        self.recoil = Recoil(self.actor)

    @property
    def dead(self):
        return self.character.dead

    @property
    def targets(self):
        return [self] if self.present and not self.dead else []

    def receive(self, blow, attacker):
        self.recoil.hit(blow.damage)
        self.obstacle.stash()
        self.character.die(from_behind=abs(self.bearing(attacker.place)) > 90)

    def advance(self, dt, watched=None):
        super().advance(dt, None if self.dead else watched)
        if self.present:
            self.recoil.advance(dt)
