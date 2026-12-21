import math

from panda3d.core import Vec3


class Order:
    @property
    def storming(self):
        return False

    @property
    def headlong(self):
        return False

    def goal(self, ally, hero, battle):
        return None

    def picks(self, foes):
        return []


class StayClose(Order):
    def __init__(self):
        self.aside = 1.4
        self.near = 2.2

    def goal(self, ally, hero, battle):
        place = hero.place
        if ally.distance_to(place) < self.near and abs(ally.place.z - place.z) < 1.0:
            return None
        turn = math.radians(hero.facing)
        beside = place + Vec3(math.cos(turn), math.sin(turn), 0) * self.aside
        return beside if battle.sight.walkable(place, beside, True) else place

    def picks(self, foes):
        return [foe for foe in foes if foe.alarmed]


class LeadTheWay(Order):
    def __init__(self, stages):
        self.stages = list(stages)
        self.reached = 0.9
        self.farthest_ahead = 9.0
        self.next_stage = 0
        self.afterwards = StayClose()

    def goal(self, ally, hero, battle):
        self.skip_passed(hero)
        while self.next_stage < len(self.stages) and self.is_at(ally, self.stages[self.next_stage]):
            self.next_stage += 1
        if self.next_stage == len(self.stages):
            return self.afterwards.goal(ally, hero, battle)
        if (ally.place - hero.place).length() > self.farthest_ahead:
            return None if self.leads(ally, hero) else self.stages[self.next_stage]
        return self.stages[self.next_stage]

    def is_at(self, person, stage):
        return (person.place - stage).length() < self.reached

    def leads(self, ally, hero):
        stage = self.stages[self.next_stage]
        return (ally.place - stage).length() < (hero.place - stage).length()

    def skip_passed(self, hero):
        for index in range(self.next_stage, len(self.stages)):
            if self.is_at(hero, self.stages[index]):
                self.next_stage = index + 1
                return

    def picks(self, foes):
        return foes


class Storm(Order):
    def __init__(self, squad, rally, place):
        self.squad = squad
        self.rally, self.place = rally, place

    @property
    def storming(self):
        return True

    @property
    def headlong(self):
        return self.squad.charging

    def goal(self, ally, hero, battle):
        target = self.squad.target
        if target:
            return target.place
        return self.place if self.squad.charging else self.rally

    def picks(self, foes):
        return [foe for foe in foes if foe is self.squad.target]


class GoAway(Order):
    def __init__(self, way_out):
        self.way_out = way_out
        self.reached = 0.9
        self.out_of_sight = 36.0

    def goal(self, ally, hero, battle):
        if (ally.place - self.way_out).length() < self.reached or ally.distance_to(hero.place) > self.out_of_sight:
            ally.leave()
            return None
        return self.way_out
