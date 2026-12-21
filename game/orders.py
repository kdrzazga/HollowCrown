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


class StayBehind(Order):
    def __init__(self):
        self.behind = 4.0
        self.near = 1.5

    def goal(self, ally, hero, battle):
        turn = math.radians(hero.facing + 90)
        spot = hero.place - Vec3(math.cos(turn), math.sin(turn), 0) * self.behind
        spot = spot if battle.sight.walkable(hero.place, spot, True) else hero.place
        return None if ally.distance_to(spot) < self.near and abs(ally.place.z - spot.z) < 1.0 else spot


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


class BandSquad:
    def __init__(self, members):
        self.members = list(members)

    @property
    def fighting(self):
        return any(member.alive and member.rival for member in self.members)

    def foes(self):
        return [member.rival for member in self.members if member.alive and member.rival and member.rival.alive]


class BandColumn:
    def __init__(self, narrows):
        self.narrows = narrows
        self.trail = []
        self.crumb_spacing, self.longest_trail = 0.4, 120
        self.lead, self.pair_spacing, self.pair_width = 2.2, 1.6, 0.9

    def is_narrow(self, place):
        return any(west < place.x < east and south < place.y < north for (west, east), (south, north) in self.narrows)

    def follow(self, hero):
        place = hero.place
        if not self.trail or (self.trail[-1] - place).length() > self.crumb_spacing:
            self.trail.append(Vec3(place))
            del self.trail[:-self.longest_trail]

    def spot(self, rank, file):
        if len(self.trail) < 2:
            return None
        wanted = self.lead + rank * self.pair_spacing
        walked = 0.0
        for index in range(len(self.trail) - 1, 0, -1):
            ahead, behind = self.trail[index], self.trail[index - 1]
            step = (ahead - behind).length()
            if walked + step >= wanted:
                direction = ahead - behind
                direction.z = 0
                direction.normalize()
                aside = Vec3(direction.y, -direction.x, 0)
                point = ahead + (behind - ahead) * ((wanted - walked) / max(step, 0.001))
                return point + aside * ((file - 0.5) * self.pair_width)
            walked += step
        return Vec3(self.trail[0])


class KeepFormation(Order):
    def __init__(self, squads, squad, slot, column):
        self.squads, self.squad, self.slot, self.column = squads, squad, slot, column
        self.squad_spacing, self.file_spacing, self.rank_spacing = 4.5, 1.8, 2.0
        self.behind, self.ring_radius, self.near = 3.0, 2.6, 1.2

    def goal(self, ally, hero, battle):
        if ally.rival:
            return None
        self.column.follow(hero)
        quarry = self.quarry(ally)
        spot = self.ring_spot(quarry, battle) if quarry else self.marching_spot(hero, battle)
        return None if ally.distance_to(spot) < self.near and abs(ally.place.z - spot.z) < 1.0 else spot

    def quarry(self, ally):
        foes = [foe for squad in self.squads for foe in squad.foes()]
        return min(foes, key=lambda foe: ally.distance_to(foe.place), default=None)

    def ring_spot(self, quarry, battle):
        count = sum(len(squad.members) for squad in self.squads)
        place = self.squads.index(self.squad) * len(self.squad.members) + self.slot
        turn = 2 * math.pi * place / max(1, count)
        spot = quarry.place + Vec3(math.cos(turn), math.sin(turn), 0) * self.ring_radius
        return spot if battle.sight.walkable(quarry.place, spot, True) else quarry.place

    def marching_spot(self, hero, battle):
        if self.column.is_narrow(hero.place) or self.column.is_narrow(self.squad.members[self.slot].place):
            rank, file = divmod(self.squads.index(self.squad) * len(self.squad.members) + self.slot, 2)
            spot = self.column.spot(rank, file)
            if spot is not None:
                return spot
        return self.formation_spot(hero, battle)

    def formation_spot(self, hero, battle):
        facing = math.radians(hero.facing + 90)
        ahead = Vec3(math.cos(facing), math.sin(facing), 0)
        aside = Vec3(ahead.y, -ahead.x, 0)
        column = self.squads.index(self.squad) - (len(self.squads) - 1) / 2
        rank, file = divmod(self.slot, 2)
        lateral = column * self.squad_spacing + (file - 0.5) * self.file_spacing
        spot = hero.place - ahead * (self.behind + rank * self.rank_spacing) + aside * lateral
        return spot if battle.sight.walkable(hero.place, spot, True) else hero.place

    def picks(self, foes):
        return [foe for foe in foes if foe.alarmed]
