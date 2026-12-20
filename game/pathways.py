import heapq


class Pathways:
    def __init__(self, level, sight, tall):
        self.sight = sight
        self.tall = tall
        self.farthest_link = 14.0
        self.entries = 6
        self.arrived = -1
        self.places = [marker.getPos(level.root) for marker in level.markers("Way")]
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

    def reachable_from(self, place):
        nearest = sorted(range(len(self.places)), key=lambda index: (self.places[index] - place).length())[:self.entries]
        return {index: (self.places[index] - place).length() for index in nearest if self.sight.walkable(place, self.places[index], self.tall)}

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
