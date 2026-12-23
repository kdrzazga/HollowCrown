import random
from pathlib import Path

from acts.act3.deepvault.advocates import BellTalk, EnvoyTalk
from acts.act3.deepvault.descent import Descent
from acts.act3.deepvault.choir import ChoirPresence, ChoirTalk, HeartTalk
from acts.act3.deepvault.finale import Finale, FirstWords
from acts.act3.deepvault.veil_gate import VeilGate
from acts.act3.grey_capital.mine_gate import GateBars, GateGuard
from acts.act3.grey_capital.the_dead import AshStatue
from game.bystander import Bystander
from game.cast import CrucibleBrother, GildedHandEnvoy, GreyingSick, LanternWarden, SynodMember
from game.field_mission import FieldMission
from game.plot import Storyline
from game.stairway import Stairway


class Deepvault(FieldMission):
    def __init__(self, app):
        self.message = "Deepvault, the first ley-iron mine. The bones of the dead god lie at the bottom, and something down there knows Aldren's name."
        self.objectives = ["Follow the old road down into the mine.", "Get past the Synod's gate.", "Go down to the bones.", "Decide what becomes of Varn."]
        super().__init__(app, Path(__file__).resolve().parent / "Deepvault.glb", self.message, self.objectives)

    def prepare_place(self):
        self.drowning_height = -12.0
        self.sky = 0.012, 0.015, 0.024, 1
        self.app.setBackgroundColor(*self.sky)
        self.fog.setColor(*self.sky[:3])
        self.hero.receive_crossbow()
        self.chance = random.Random(41)
        self.ley_colour = 2.2, 5.2, 12.0
        self.descent = Descent(self)
        self.shine_ley(1.0)
        self.bars = GateBars(self.level)
        for bounds in self.level.model.findAllMatches("**/Solid_Bounds_*"):
            bounds.hide()
        self.near_choir, self.deep = 58.0, -3.0
        self.adit_points, self.found_adit = 30, False
        self.statues = self.raise_statues()

    def shine_ley(self, strength):
        for lantern in self.lighting.lanterns:
            if lantern.getName().startswith("Light_Ley"):
                lantern.node().setColor((*(strength * tone for tone in self.ley_colour), 1))

    def with_open_ways(self, work):
        return self.bars.without(lambda: super(Deepvault, self).with_open_ways(work))

    def raise_statues(self):
        poses = ("cower", 0.5), ("beg", 0.45), ("look_at_hands", 0.5), ("petrify", 0.62)
        statues = []
        for number, marker in enumerate(self.level.markers("Statue")):
            miner = GreyingSick(self.loader, self.level.root)
            miner.wardrobe.wear(face=self.chance.choice("1234"))
            statues.append(AshStatue(miner, marker, self.level, self.lighting))
            statues[-1].stand(*poses[number % len(poses)])
        return statues

    def create_enemies(self):
        level, root = self.level, self.level.root
        self.battle.stairway = Stairway(level.marker("StairTop").getPos(root), level.marker("StairFoot").getPos(root))
        self.battle.stairway.half_width = 1.9
        self.descent.settle_dogs()
        self.guards = []
        for marker in level.markers("Guard"):
            guard = GateGuard(LanternWarden(self.loader, root), marker, level)
            self.battle.settle(guard, self.battle.rebels)
            guard.character.wardrobe.wear(headgear="lantern helm")
            guard.full_health = guard.health = 110.0
            self.guards.append(guard)

    def person(self, character, marker):
        person = Bystander(character, self.level.marker(marker), self.level, self.lighting)
        person.appear()
        return person

    def create_plot(self):
        root, story = self.level.root, self.app.story
        seat = SynodMember(self.loader, root)
        seat.wardrobe.wear(office="mines")
        self.gate = VeilGate(self, self.person(seat, "Seat"), self.guards, self.bars)
        self.presence = ChoirPresence(self.app, self.level.marker("Choir"), self.level, self.lighting)
        bell = BellTalk.bell_of(story)
        self.envoy = self.person(GildedHandEnvoy(self.loader, root), "Envoy")
        self.bell = self.person(bell.person(self.loader, root), "Bell")
        self.brothers = [self.create_brother(f"Brother_{number}") for number in range(1, 4)] if story.get("brothers_freed", 0) >= 3 else []
        people = {"The Choir": self.presence, "Envoy of the Gilded Hand": self.envoy}
        self.first_words = FirstWords(self)
        self.choir_talk, self.heart_talk = ChoirTalk(self, self.presence), HeartTalk(self, self.presence)
        self.envoy_talk, self.bell_talk = EnvoyTalk(self, self.envoy), BellTalk(self, self.bell, bell)
        self.finale = Finale(self, people, bell.lines.speaker)
        return Storyline([self.gate, self.first_words, self.choir_talk, self.heart_talk, self.envoy_talk, self.bell_talk, self.finale])

    def create_brother(self, marker):
        brother = CrucibleBrother(self.loader, self.level.root)
        brother.stand_free()
        return self.person(brother, marker)

    def create_usables(self):
        return [*self.gate.usables, *(talk.usable for talk in (self.choir_talk, self.heart_talk, self.envoy_talk, self.bell_talk))]

    def advance_place(self, dt):
        self.descent.advance()
        place = self.hero.place
        if not self.found_adit and place.x > 46.0 and not self.bars.rising:
            self.found_adit = True
            self.experience.earn("Through the old adit", self.adit_points)
        if place.x < self.near_choir:
            return
        choir_scenes = self.choir_talk, self.heart_talk, self.finale
        self.presence.advance(dt, self.plot.holder in choir_scenes)
        for person in (self.envoy, self.bell, *self.brothers):
            person.advance(dt, place if person.distance_to(place) < 6.0 else None)

    @property
    def tally(self):
        if self.first_words.finished:
            return "Choose: the door of bone, the door of brass, or the heart"
        if self.hero.place.z < self.deep:
            return "Follow the bones"
        if self.hero.place.x > 45.0 or self.bars.rising:
            return "Go down to the bones"
        if self.hero.place.x < self.descent.mouth:
            return "Go down to Deepvault"
        return "Get past the Synod's gate"

    def stop(self):
        for person in (*self.statues, self.envoy, self.bell, *self.brothers, self.presence):
            person.remove()
        super().stop()
