from panda3d.core import AmbientLight, DirectionalLight, PointLight


class LevelLighting:
    def __init__(self, level):
        self.level = level
        self.lanterns_per_object = 4
        self.lantern_color = (9.0, 5.4, 2.4, 1)
        self.lantern_attenuation = (1, 0, 0.35)
        self.ambient = self.create(AmbientLight("night-sky"), (0.38, 0.43, 0.55, 1))
        self.moon = self.create(DirectionalLight("moon"), (0.95, 1.10, 1.45, 1))
        self.moon.setHpr(-35, -48, 0)
        self.lanterns = [self.create_lantern(marker) for marker in level.markers("Light")]
        self.room_lamps = {marker.getName(): self.create_lantern(marker) for marker in level.markers("HouseLight")}
        self.chosen = {}
        level.root.setLight(self.ambient)
        for part in level.parts():
            low, high = part.getTightBounds(level.root)
            self.light(part, (low + high) / 2)

    def create(self, light, color):
        light.setColor(color)
        return self.level.root.attachNewNode(light)

    def create_lantern(self, marker):
        lantern = PointLight(marker.getName())
        lantern.setAttenuation(self.lantern_attenuation)
        node = self.create(lantern, self.lantern_color)
        node.setPos(marker.getPos(self.level.root))
        return node

    def light_room(self, name, items):
        lamp = self.room_lamps[name]
        self.lanterns.append(lamp)
        for item in items:
            for part in item.findAllMatches("**/+GeomNode"):
                part.clearLight()
                part.setLight(lamp)

    def light(self, item, place):
        nearest = sorted(self.lanterns, key=lambda lantern: (lantern.getPos() - place).length())[:self.lanterns_per_object]
        chosen = {lantern.getName() for lantern in nearest}
        if self.chosen.get(item) == chosen:
            return
        self.chosen[item] = chosen
        item.clearLight()
        item.setLight(self.moon)
        for lantern in nearest:
            item.setLight(lantern)
