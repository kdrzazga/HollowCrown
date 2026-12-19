from AldrenVey.aldren import AldrenVey
from BrotherIlsen.ilsen import BrotherIlsen
from CaelanVey.caelan import CaelanVey
from CrucibleBrother.brother import CrucibleBrother
from DockGuard.dock_guard import DockGuard
from DukeOfCorvain.duke import DukeOfCorvain
from Fisherwoman.fisherwoman import Fisherwoman
from GildedHandEnvoy.envoy import GildedHandEnvoy
from GunnarHollis.gunnar import GunnarHollis
from MaraVenn.mara import MaraVenn
from MasterOduvar.oduvar import MasterOduvar
from PhilosophicalDrunk.drunk import PhilosophicalDrunk
from RebelInformant.informant import RebelInformant
from SynodMember.synod import SynodMember
from TessalyRuhn.tessaly import TessalyRuhn
from Townsman.townsman import Townsman
from Townswoman.townswoman import Townswoman
from walking_choir import WalkingChoir


class FreedBrother(CrucibleBrother):
    def __init__(self, loader, parent):
        super().__init__(loader, parent)
        self.stand_free()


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


def create_roster():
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
        (Townsman, gesture_steps(0.80, {"talk": {}, "give_directions": {}, "cough": {}, "beg": {}, "cower": {}})),
        (SynodMember, gesture_steps(0.85, {"decree": {54: 10}, "speak_rune": {52: 40}, "bless": {}, "whisper": {}, "cower": {}})),
        (RebelInformant, gesture_steps(0.80, {"give_directions": {}, "talk": {}, "cough": {}, "cower": {}, "beg": {}})),
        (GildedHandEnvoy, gesture_steps(0.85, {"bow": {}, "talk": {}, "offer_bargain": {}, "weigh_price": {}, "refuse": {14: 5}})),
        (Townswoman, gesture_steps(0.80, {"talk": {}, "cower": {}, "give_directions": {}, "beg": {}, "cough": {}})),
        (FreedBrother, gesture_steps(0.85, {"look_at_hands": {}, "see_own_face": {}, "talk": {}, "beg": {}, "cower": {}})),
        (PhilosophicalDrunk, gesture_steps(0.80, {"talk": {}, "give_directions": {}, "cough": {}, "beg": {}, "cower": {}})),
        (WalkingChoir, gesture_steps(1.10, {"talk": {38: 15, 76: 25}, "beg": {}, "cower": {}})),
    ]
