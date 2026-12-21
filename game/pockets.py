from panda3d.core import Vec3

from game.usable import Usable


class Pockets(Usable):
    def __init__(self, person, silver, mission):
        super().__init__("E     search the body", Vec3(0), self.empty)
        self.person, self.silver, self.mission = person, silver, mission
        self.reach = 2.0

    def in_reach(self, player, sight):
        if not self.available or not self.person.character.dead:
            return False
        self.place = self.person.place + Vec3(0, 0, 0.35)
        return super().in_reach(player, sight)

    def empty(self):
        self.mission.purse.add(self.silver)
        self.mission.tell(f"{self.silver} silver", 2.5)
