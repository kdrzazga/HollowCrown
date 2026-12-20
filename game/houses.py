from panda3d.core import Vec3


class House:
    def __init__(self, level, lighting, marker):
        self.level = level
        self.lighting = lighting
        self.number = marker.getName().split("_")[1]
        self.keyhole = level.root.getRelativePoint(marker, Vec3(0, 0.12, 1.05))
        self.hinge_aside = 0.59
        self.opened_angle = 100.0
        self.swing_speed = 150.0
        self.angle = 0.0
        self.opened = False
        self.on_open = None

        self.door_name = f"Solid_Door_{self.number}"
        self.hinge = level.root.attachNewNode("hinge")
        self.hinge.setPosHpr(level.root.getRelativePoint(marker, Vec3(self.hinge_aside, 0, 0)), marker.getHpr(level.root))
        self.closed_heading = self.hinge.getH()
        level.part(self.door_name).wrtReparentTo(self.hinge)
        self.door_solids = level.solids.attachNewNode("door")
        level.solids_of(self.door_name).reparentTo(self.door_solids)
        self.inside = [level.part(f"Solid_Room_{self.number}"), *level.model.findAllMatches(f"**/Decor_Food_*_{self.number}_*")]
        for item in self.inside:
            item.hide()

    def open(self):
        self.opened = True
        self.door_solids.stash()
        self.lighting.light_room(f"HouseLight_{self.number}", self.inside)
        for item in self.inside:
            item.show()
        if self.on_open:
            self.on_open(self.number)

    def advance(self, dt):
        if self.opened and self.angle < self.opened_angle:
            self.angle = min(self.opened_angle, self.angle + self.swing_speed * dt)
            self.hinge.setH(self.closed_heading + self.angle)


class Street:
    def __init__(self, level, lighting):
        self.houses = sorted((House(level, lighting, marker) for marker in level.markers("Door")), key=lambda house: int(house.number))

    def without_doors(self, work):
        for house in self.houses:
            house.door_solids.stash()
        result = work()
        for house in self.houses:
            house.door_solids.unstash()
        return result

    def advance(self, dt):
        for house in self.houses:
            house.advance(dt)
