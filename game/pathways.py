import copy
import heapq


class Pathways:
    def __init__(self, level, sight, tall, kind="Way"):
        self.sight = sight
        self.tall = tall
        self.farthest_link = 14.0
        self.entries, self.candidates = 6, sight.ways_searched
        self.arrived = -1
        self.places = [marker.getPos(level.root) for marker in level.markers(kind)]
        self.links = {index: [] for index in range(len(self.places))}
        for first in self.links:
            for second in range(first + 1, len(self.places)):
                self.link(first, second)

    def link(self, first, second):
        start, end = self.places[first], self.places[second]
        length = (end - start).length()
        if length < self.farthest_link and self.sight.walkable(start, end, self.tall):
            self.links[first].append((second, length))
            self.links[second].append((first, length))

    def rebuilt_around(self, center, reach, new_places):
        rebuilt = copy.copy(self)
        rebuilt.places = list(self.places)
        rebuilt.links = {index: list(links) for index, links in self.links.items()}
        rebuilt.change_around(center, reach, new_places)
        return rebuilt

    def change_around(self, center, reach, new_places):
        for first, links in self.links.items():
            self.links[first] = [(second, length) for second, length in links if not self.passes(first, second, center, reach) or self.sight.walkable(self.places[first], self.places[second], self.tall)]
        for place in new_places:
            self.places.append(place)
            added = len(self.places) - 1
            self.links[added] = []
            for other in range(added):
                self.link(other, added)

    def passes(self, first, second, center, reach):
        start, path = self.places[first], self.places[second] - self.places[first]
        share = max(0.0, min(1.0, (center - start).dot(path) / path.lengthSquared()))
        return (start + path * share - center).length() < reach

    def reachable_from(self, place):
        nearest = sorted(range(len(self.places)), key=lambda index: (self.places[index] - place).length())[:self.candidates]
        return self.first_fitting(place, nearest, self.sight.walkable) or self.first_fitting(place, nearest, self.sight.squeezable)

    def first_fitting(self, place, nearest, fits):
        reachable = {}
        for index in nearest:
            if fits(place, self.places[index], self.tall):
                reachable[index] = (self.places[index] - place).length()
            if len(reachable) == self.entries:
                break
        return reachable

    def route(self, start, end):
        exits = self.reachable_from(end)
        waiting = [(length, index, (index,)) for index, length in self.reachable_from(start).items()]
        heapq.heapify(waiting)
        visited = set()
        while waiting:
            length, index, path = heapq.heappop(waiting)
            if index == self.arrived:
                return [self.places[step] for step in path]
            if index in visited:
                continue
            visited.add(index)
            if index in exits:
                heapq.heappush(waiting, (length + exits[index], self.arrived, path))
            for following, distance in self.links[index]:
                if following not in visited:
                    heapq.heappush(waiting, (length + distance, following, (*path, following)))
        return []
