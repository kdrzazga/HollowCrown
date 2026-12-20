from game.blaze import Blaze, Flame


class AbbeyFire:
    def __init__(self, level):
        self.level = level
        self.blaze = Blaze(level, self.places("Flame"), self.places("Blaze"))
        self.rubble = level.part("Solid_Collapse")
        self.rubble_solids = level.solids_of("Solid_Collapse")
        self.doorway = level.marker("Collapse").getPos(level.root)
        self.detour_reach = 2.0
        self.burning = False
        self.rubble.hide()
        self.rubble_solids.stash()

    def ignite(self, place, battle):
        self.blaze.flames.append(Flame(place))
        self.break_out(battle)

    def places(self, kind):
        markers = sorted(self.level.markers(kind), key=lambda marker: int(marker.getName().split("_")[-1]))
        return [marker.getPos(self.level.root) for marker in markers]

    def break_out(self, battle):
        if self.burning:
            return
        self.burning = True
        self.blaze.break_out()
        self.rubble.show()
        self.rubble_solids.unstash()
        battle.plan_detours(self.doorway, self.detour_reach, [])
        battle.take_detours()

    def advance(self, dt, eyes):
        self.blaze.advance(dt, eyes)

    def burn(self, dt, people):
        self.blaze.burn(dt, people)

    def remove(self):
        self.blaze.remove()
