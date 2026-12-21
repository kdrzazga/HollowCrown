from panda3d.core import Point3


class Stairway:
    def __init__(self, top, foot):
        self.top, self.foot = Point3(top), Point3(foot)
        self.along = (foot - top).getXy()
        self.length = self.along.length()
        self.along /= self.length
        self.half_width = 0.85
        self.landing_above, self.landing_below = 0.6, 0.35
        self.stride, self.runway = 1.5, 0.8
        self.lower_by, self.higher_by = 0.1, 1.0

    def progress(self, place):
        return (place - self.top).getXy().dot(self.along)

    def holds(self, place):
        progress = self.progress(place)
        aside = (place - self.top).getXy() - self.along * progress
        between = self.foot.z - 0.5 < place.z < self.top.z + 0.5
        return between and -self.landing_above < progress < self.length + self.landing_below and aside.length() < self.half_width

    def next_step(self, place, goal):
        if not self.holds(place):
            return None
        if goal.z < place.z - self.lower_by:
            return self.point(min(self.progress(place) + self.stride, self.length + self.runway))
        if goal.z > place.z + self.higher_by:
            return self.point(max(self.progress(place) - self.stride, -self.runway))
        return None

    def point(self, progress):
        share = max(0.0, min(1.0, progress / self.length))
        return Point3(self.top.x + self.along.x * progress, self.top.y + self.along.y * progress, self.top.z + (self.foot.z - self.top.z) * share)
