from AldrenVey.aldren import AldrenVey
from BrotherIlsen.ilsen import BrotherIlsen
from CaelanVey.caelan import CaelanVey
from Churchman.churchman import Churchman
from CrownSoldier.crown_soldier import CrownSoldier
from CrucibleBrother.brother import CrucibleBrother
from DockGuard.dock_guard import DockGuard
from DukeOfCorvain.duke import DukeOfCorvain
from Fisherwoman.fisherwoman import Fisherwoman
from GildedHandEnvoy.envoy import GildedHandEnvoy
from GreyingSick.greying_sick import GreyingSick
from GuardDog.guard_dog import GuardDog
from GunnarHollis.gunnar import GunnarHollis
from LanternWarden.lantern_warden import LanternWarden
from MaraVenn.mara import MaraVenn
from MaskedLady.masked_lady import MaskedLady
from MaskedLord.masked_lord import MaskedLord
from MasterOduvar.oduvar import MasterOduvar
from PhilosophicalDrunk.drunk import PhilosophicalDrunk
from RebelInformant.informant import RebelInformant
from SynodMember.synod import SynodMember
from TessalyRuhn.tessaly import TessalyRuhn
from Townsman.townsman import Townsman
from Townswoman.townswoman import Townswoman
from UnboundRebel.unbound_rebel import UnboundRebel
from walking_choir import WalkingChoir


class FreedBrother(CrucibleBrother):
    def __init__(self, loader, parent):
        super().__init__(loader, parent)
        self.stand_free()


class ManyGraftWarden(LanternWarden):
    def perform(self, move):
        if move in self.grafts:
            self.wardrobe.wear(graft=move)
        super().perform(move)


class CrustedVictim(GreyingSick):
    def __init__(self, loader, parent):
        super().__init__(loader, parent)
        self.wardrobe.wear(face="2", stage="half stone")


class ShortChurchman(Churchman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent)
        self.title = "Short churchman"
        self.set_height("short")
        self.wardrobe.wear(face="2", hat="tonsure", rank="priest")


class MiddleChurchman(Churchman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent)
        self.title = "Middle churchman"
        self.set_height("middle")
        self.wardrobe.wear(face="3", hat="skullcap", rank="canon")


class TallChurchman(Churchman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent)
        self.title = "Tall churchman"
        self.set_height("tall")
        self.wardrobe.wear(face="1", hat="mitre", rank="inquisitor")


class Step:
    def __init__(self, move, distance, damage=None, defends=False, missile=None, push=None):
        self.move = move
        self.distance = distance
        self.damage = damage or {}
        self.defends = defends
        self.missile = missile
        self.push = push


def dodges(distance):
    return [Step(move, distance, defends=True) for move in ("dodge_left", "dodge_right", "dodge_back")]


def blade_steps(extra_reach=0.0, light=25, heavy=45):
    return [
        Step("thrust", 1.55 + extra_reach, {"hit": light}),
        Step("cut", 1.35 + extra_reach, {"hit": light}),
        Step("lunge", 1.92 + extra_reach, {"hit": heavy}),
        Step("feint", 1.70 + extra_reach, {"hit": light}),
        Step("block", 1.40, defends=True),
        Step("riposte", 1.66 + extra_reach, {"hit": light}, defends=True),
        *dodges(1.55),
    ]


def knife_steps():
    return [
        Step("throw", 2.60, missile="throwing_knife", damage={"missile": 22}),
        Step("slash", 0.88, {"hit": 15}),
        Step("stab", 1.15, {"hit": 15}),
        Step("flurry", 0.92, {"hit": 15, "second_hit": 15, "third_hit": 15}),
        Step("disarm", 0.92, {"disarm": 8}, defends=True),
        *dodges(1.30),
        Step("refuse", 1.40),
    ]


def crossbow_steps():
    return [
        Step("call_out", 1.90),
        Step("shoot", 3.40, missile="bolt", damage={"missile": 55}),
        Step("reload", 3.40),
    ]


def shield_steps():
    return [*blade_steps(-0.08), Step("shield_bash", 1.00, {"shove": 8}, push=0.50)]


def graft_steps():
    return [
        Step("ironhand", 1.25, {"shove": 40}, push=0.90),
        Step("wardweave", 1.60, defends=True),
        Step("stormstride", 4.15, {"hit": 45}),
    ]


def iron_arm_steps():
    return [
        Step("sweep", 1.18, {"hit": 40}),
        Step("slam", 1.12, {"hit": 70}),
        Step("block", 1.20, defends=True),
        Step("break_through", 2.45, {"break": 60}, push=1.10),
        Step("overload", 1.60),
    ]


def gesture_steps(distance, gestures):
    return [Step(gesture, distance, damage) for gesture, damage in gestures.items()]


def hound_steps(gestures):
    cowering = Step("cower", 1.82, defends=True)
    steps = gesture_steps(1.40, gestures)
    half = len(steps) // 2
    return [cowering, *steps[:half], cowering, *steps[half:]]


def create_hound_roster():
    return [
        (CrustedVictim, hound_steps({"beg": {}, "cough": {}, "look_at_hands": {}, "petrify": {70: 12}})),
        (MaskedLord, hound_steps({"bow": {}, "titter": {}, "talk": {}, "dance": {}})),
        (MaskedLady, hound_steps({"curtsey": {}, "whisper": {}, "titter": {}, "dance": {}})),
        (ShortChurchman, hound_steps({"pray": {}, "preach": {58: 8, 76: 8}, "bless": {}})),
        (MiddleChurchman, hound_steps({"preach": {58: 8, 76: 8}, "give_mercy": {}, "pray": {}})),
        (TallChurchman, hound_steps({"bless": {}, "give_mercy": {}, "preach": {58: 8, 76: 8}})),
    ]


def create_roster():
    against_rebels = [(character_class, steps, UnboundRebel) for character_class, steps in create_rebel_roster()]
    return against_rebels + [(character_class, steps, GuardDog) for character_class, steps in create_hound_roster()]


def create_rebel_roster():
    return [
        (MaraVenn, [*blade_steps(0.06), *crossbow_steps()]),
        (Fisherwoman, gesture_steps(0.72, {"ask": {50: 3}, "leave_knife": {}, "offer_wrists": {}, "thank": {}})),
        (DockGuard, blade_steps(-0.15)),
        (TessalyRuhn, gesture_steps(0.70, {"count_favours": {}, "show_pass": {}, "show_seals": {64: 6}, "shrug": {}, "check_street": {}})),
        (CaelanVey, knife_steps()),
        (AldrenVey, blade_steps()),
        (DukeOfCorvain, [Step("salute", 2.10), *blade_steps(0.10, 22, 40)]),
        (BrotherIlsen, gesture_steps(0.70, {"read_runes": {}, "touch_graft": {}, "listen": {}, "offer_map": {}, "warn": {18: 8}})),
        (GunnarHollis, iron_arm_steps()),
        (MasterOduvar, gesture_steps(0.72, {"inspect": {}, "test_tools": {82: 12}, "operate": {60: 10, 84: 10}, "name_price": {}, "laugh": {}})),
        (CrownSoldier, shield_steps()),
        (ManyGraftWarden, [*blade_steps(0.05), *graft_steps()]),
        (Townsman, gesture_steps(0.80, {"talk": {}, "give_directions": {}, "cough": {}, "beg": {}, "cower": {}})),
        (SynodMember, gesture_steps(0.85, {"decree": {54: 10}, "speak_rune": {52: 40}, "bless": {}, "whisper": {}, "cower": {}})),
        (RebelInformant, gesture_steps(0.80, {"give_directions": {}, "talk": {}, "cough": {}, "cower": {}, "beg": {}})),
        (GildedHandEnvoy, gesture_steps(0.85, {"bow": {}, "talk": {}, "offer_bargain": {}, "weigh_price": {}, "refuse": {14: 5}})),
        (Townswoman, gesture_steps(0.80, {"talk": {}, "cower": {}, "give_directions": {}, "beg": {}, "cough": {}})),
        (FreedBrother, gesture_steps(0.85, {"look_at_hands": {}, "see_own_face": {}, "talk": {}, "beg": {}, "cower": {}})),
        (PhilosophicalDrunk, gesture_steps(0.80, {"talk": {}, "give_directions": {}, "cough": {}, "beg": {}, "cower": {}})),
        (WalkingChoir, gesture_steps(1.10, {"talk": {38: 15, 76: 25}, "beg": {}, "cower": {}})),
    ]
