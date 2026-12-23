from panda3d.core import Point3

from game.bystander import Bystander
from game.plot import Plot


class Lane:
    def __init__(self, aside, clockwise):
        west, east, south, north = -25.7 - 0.6 * aside, 57.0 + aside, -31.6 - aside, 35.6 + aside
        corners = [Point3(west, south, 0), Point3(west, north, 0), Point3(east, north, 0), Point3(east, south, 0)]
        self.corners = corners if clockwise else corners[::-1]

    def start(self, share):
        lengths = [(self.corners[(index + 1) % 4] - corner).length() for index, corner in enumerate(self.corners)]
        walked = share * sum(lengths)
        for index, length in enumerate(lengths):
            if walked <= length:
                corner, following = self.corners[index], self.corners[(index + 1) % 4]
                return corner + (following - corner) * (walked / length), (index + 1) % 4
            walked -= length
        return self.corners[0], 1


class Citizen(Bystander):
    def __init__(self, character, lane, share, level, lighting):
        place, self.next_corner = lane.start(share)
        self.lane = lane
        marker = level.root.attachNewNode("citizen")
        marker.setPos(place)
        marker.lookAt(level.root, lane.corners[self.next_corner])
        super().__init__(character, marker, level, lighting)
        self.arrival, self.elbow_room, self.frightening_distance = 0.8, 1.1, 8.0
        self.appear()
        self.obstacle.stash()

    def walk(self, dt, hero):
        if self.distance_to(self.lane.corners[self.next_corner]) < self.arrival:
            self.next_corner = (self.next_corner + 1) % 4
        near = self.distance_to(hero.place)
        if hero.threatening and near < self.frightening_distance:
            if self.character.gesture != "cower":
                self.character.perform("cower")
            self.advance(dt)
        elif near < self.elbow_room:
            self.move("idle")
            self.advance(dt, hero.place)
        elif self.character.gesture:
            self.advance(dt)
        else:
            self.move("walk")
            self.advance(dt, self.lane.corners[self.next_corner])


class Citizens(Plot):
    def __init__(self, people, hero):
        self.people, self.hero = people, hero

    def advance(self, dt, intent):
        for person in self.people:
            person.walk(dt, self.hero)

    def remove(self):
        for person in self.people:
            person.remove()
