# Characters

Characters are built by Python scripts in Blender and shown by Panda3D. The two sides share only files: GLB models and a `.motions.json` with clip lengths, speeds and events.

```text
common/modelling   runs inside Blender
common/runtime     runs in the game (Panda3D)
AldrenVey          one folder per character
DockGuard
UnboundRebel
Fisherwoman
CaelanVey
MaraVenn
GunnarHollis
BrotherIlsen
TessalyRuhn
MasterOduvar
DukeOfCorvain
Townsman
Townswoman
RebelInformant
PhilosophicalDrunk
SynodMember
GildedHandEnvoy
CrucibleBrother
TheChoir
CrownSoldier
LanternWarden
GreyingSick
MaskedLord
MaskedLady
Churchman
GuardDog
```

## Build-time classes

| Class | Purpose |
|---|---|
| `HumanoidBuilder` | Template: sculpt, rig, record motions, save, export |
| `FighterBuilder` | Adds a weapon and exports it as its own model |
| `SwordsmanBuilder` | A fighter with a sheath, and the armed, draw and sheathe motions |
| `ClubmanBuilder` | A fighter whose club never leaves his hand: carrying, guard and club moves |
| `KnifeFighterBuilder` | A swordsman with a dagger, knife moves and a separate throwing knife model |
| `CrossbowHunterBuilder` | A swordsman who also carries a crossbow on the back; exports the crossbow and a bolt |
| `AldrenVeyBuilder` | Aldren's head, outfit, cape and longsword |
| `DockGuardBuilder` | Five heads, two kinds of headgear, the guard's outfit and an arming sword |
| `CrownSoldierBuilder` | Five heads, nasal helm and coif, mail, surcoat and a shield, which has its own file, `round_shield.py` |
| `LanternWardenBuilder` | Five heads and plate armour; `warden_outfit.py` holds the clothes, `lantern.py` the helm and hip lantern, `grafts.py` the three sets of graft lines |
| `UnboundRebelBuilder` | Five heads, hood and headscarf, torn clothes, painted grime |
| `FisherwomanBuilder` | Extends `HumanoidBuilder` directly: no weapon, stooped gaits and gestures |
| `CaelanVeyBuilder` | Aldren's head and outfit classes, aged, stripped and scarred |
| `MaraVennBuilder` | Brass jaw and throat plates, mail, half-cape, longsword and crossbow |
| `GunnarHollisBuilder` | Plate armour and the iron arm, which has its own file, `iron_arm.py` |
| `BrotherIlsenBuilder` | Robe, map tubes, blindfold and a staff that is part of the model |
| `TessalyRuhnBuilder` | Short cape, pouches, a ring of seals and a pass she can draw |
| `MasterOduvarBuilder` | Apron, lens rig and the tool arm, which has its own file, `tool_arm.py` |
| `HumanoidBuilder` → `SynodMemberBuilder`, `GildedHandEnvoyBuilder`, `CrucibleBrotherBuilder` | Villagers with one fixed body; the brother's builder also exports `Vat.glb` |
| `TownsfolkOutfit` → `RobedOutfit` | Floor-length robes and wide sleeves, in `robes.py` |
| `TownsfolkBuilder` → `TownsmanBuilder`, `TownswomanBuilder` | Five heads, headgear and a layer over the clothes; shared parts are in `townsfolk.py` |
| `GreyingSickBuilder`, `ChurchmanBuilder`, `MaskedLordBuilder`, `MaskedLadyBuilder` | Villagers with swappable heads; `ash.py` paints the Greying, `masks.py` fits each mask to each face |
| `GuardDogBuilder` | Extends `HumanoidBuilder` with its own skeleton and body, `HoundSkeleton` and `HoundBody`, in `hound.py` |
| `HeadSculpt` → `AldrenHead` | Face, hair, eyes and ears |
| `HeadSculpt` → `VariedHead` → `GuardHead`, `RebelHead`, `OldBerrinHead`, `MaraHead`, `GunnarHead`, `IlsenHead`, `TessalyHead`, `OduvarHead`, `DukeHead` | Heads with their own bone structure: skull size, jowls, eyes, nose, mouth, brow, beard, moustache |
| `DistinctFace` → `LongNose`, `BigEyes`, `LongFace`, `SquareHead`, `EggHead` | Five strong head shapes in `faces.py`. Put one before an NPC's own head class, for example `class BreacherHead(SquareHead, Cropped, SoldierHead)`, and give it colours with `colour(skin, hair, iris)` |
| `Receding`, `RoughFringe`, `Cropped`, `LongLocks` | Hairlines to combine with any of those shapes |
| `AldrenHead` + `VariedHead` → `CaelanHead` | Aldren's face with a beard, age lines and torn-out graft lines |
| `AldrenOutfit` → `CaelanOutfit` | Same cut as Aldren's clothes, with one bare arm |
| `Outfit` → `AldrenOutfit`, `GuardOutfit`, `RebelOutfit`, `FisherOutfit` | Shared hands, legs, boots, belts and sheath hangers |
| `Skeleton` → `HumanoidSkeleton` | 27 shared bones, including fingers and hand grips |
| `Pose` | Forward kinematics plus arm and leg reaching |
| `Motion` → `Idle`, `Gait`, `DrawSword`, `SheatheSword` | One movement each |
| `Gait` → `Walk`, `Run` | The same step logic with different numbers |
| `Armed` | Wraps any motion and puts the sword in the right hand |
| `Stance` | One full fighting pose: sword, blade angle, hips, feet, left arm |
| `Guard` | The fighting stance used as the armed idle |
| `FightMove` → `Thrust`, `Cut`, `Lunge`, `Feint`, `Block`, `Riposte`, `Dodge` | A list of stances on a timeline, starting and ending in guard |
| `ArcMove` → `Cut`, `Swing`, `Smash` | Moves whose weapon travels along a tilted arc |
| `ClubMove` → `Jab`, `ClubBlock`; `ClubDodge` | Moves that start and end in the club guard, in `clubplay.py` |
| `Attitude` | A calm pose: how the back bends, and where each hand rests relative to the chest |
| `StoopedWalk`, `StoopedHurry`, `Standing` | Gaits and idle that keep an attitude, in `gestures.py` |
| `Gesture` → `AskQuestion`, `LeaveKnife`, `OfferWrists`, `GiveThanks` | A list of attitudes on a timeline, starting and ending calm |
| `WardenStance`, `WardenMove`, `WardenDraw` | Aldren's own grips for the sword moves, in `wardenplay.py`, with natural wrists in both hands |
| `KnifeMove` → `Slash`, `Stab`, `Flurry`; `LeftHandMove` → `ThrowKnife`, `Disarm`, `Refuse` | Dagger moves, in `knifeplay.py`; the second group also places the left hand |
| `CrossbowStance` → `Shoot`, `Reload`, `TakeCrossbow`, `StowCrossbow` | Crossbow poses and moves, in `crossbowplay.py` |
| `HeavyStance`, `HeavyMove` → `Slam`, `Sweep`, `BreakThrough`, `IronBlock`, `Overload` | Iron arm moves, in `heavyplay.py` |
| `Piston`, `VentHatch` | Followers: machine parts that are posed after the body in every clip |
| `BlindAttitude`, `BlindWalk`, `ReadRunes`, `TouchGraft`, `Listen`, `OfferMap`, `Warn` | Staff gaits and gestures, in `blindplay.py` |
| `TraderAttitude`, `QuickWalk`, `QuickRun`, `CountFavours`, `ShowPass`, `ShowSeals`, `Shrug`, `CheckStreet` | Tessaly's gaits and gestures, in `dealplay.py` |
| `SealRing` | Follower: a ring that swings from the belt, or from the left hand while it is held |
| `SmithAttitude`, `SmithWalk`, `Inspect`, `TestTools`, `Operate`, `NamePrice`, `Laugh` | Oduvar's gaits and gestures, in `graftplay.py` |
| `ToolHead` | Follower: opens the clamp, spins the saw, slides the needle and lowers the lenses |
| `ShieldStance`, `ShieldMove` → `ShieldBlock`, `ShieldBash` and the sword moves with a shield; `SwordAndShield`, `ShieldCarried`, `ShieldDraw` | Sword and shield motions, in `shieldplay.py` |
| `GraftStance`, `GraftMove` → `Ironhand`, `Wardweave`, `Stormstride` | Graft moves, in `graftwork.py`; the stance also places the left palm |
| `Salute` | The Duke's salute, in `courtplay.py` |
| `FolkAttitude`, `FolkWalk`, `FolkRun`, `Talk`, `GiveDirections`, `Cough`, `Beg`, `Cower` | The townsfolk's gaits and gestures, in `crowdplay.py`; `FolkAttitude` can also crouch |
| `synodplay.py`, `envoyplay.py`, `vatplay.py` | Gestures of the Synod, the envoy and the brothers |
| `sickplay.py`, `churchplay.py`, `masqueplay.py` | Gestures of the sick, the churchmen and the nobles |
| `HoundStance`, `HoundGait`, `HoundMove` | The dog's poses, gaits and moves, in `houndplay.py` |
| `DrapeBones` | Follower: two bones that follow the upper arms but not their twist, so shawls and hoods do not wring |
| `TravellingMotion` → `FightMove`, `Fall` | Motions that move the character from his place |
| `Fall` → `Knockdown`, `Death` | Falls, in `fallplay.py`. They start from the character's own guard and follow a `Course` |
| `Course` → `Backward`, `Forward`; `Sideways` | The key poses of one direction: falling, winded, lifeless, rising. `EmptyHandedBackward` and the two `Shielded…` courses change only the arms; `Sideways` is the dog's, in `houndfall.py` |
| `BodyState`, `BodyShape`, `Ground` | In `ground.py`: one complete pose that can be blended, the body measured from its own mesh, and the rule that nothing sinks into the floor |
| `SheathedWeapon` → `Longsword` → `ArmingSword`, `Dagger` | Weapon and sheath geometry |
| `Club` | Club geometry, modelled in the right hand |
| `Crossbow`, `Bolt` | Crossbow geometry, with separate parts for the drawn string, the loose string and the loaded bolt |
| `Cape` | Cape bones and cloth simulation |
| `MaterialLibrary`, `MeshBuilder` | Shared materials and mesh tools |

## Runtime classes

| Class | Purpose |
|---|---|
| `Character` | Loads the model, blends clips, exposes joints |
| `Humanoid` | Idle, walk and run |
| `Humanoid` → `Villager` | Does not fight; `perform("ask")` plays a gesture, then returns to idle |
| `Fighter` | Performs fight moves, reports open hit windows; needs no weapon |
| `Fighter` → `ArmedFighter` | Holds a weapon and moves it between sockets |
| `Fighter` → `StanceFighter` | Switches a fighting stance on and off |
| `DroppedWeapon` | A weapon that falls from the hand and comes to lie flat on the ground |
| `Projectile` | Something thrown or shot: held in a hand, released, flies, disappears |
| `ArmedFighter` → `BladeFighter` → `Swordsman` | Draws and sheathes; moves the blade between sockets |
| `BladeFighter` → `KnifeFighter` | Uses a dagger; takes a throwing knife in the left hand and lets it fly |
| `Swordsman` → `CrossbowHunter` | Changes between sword and crossbow on its own, and reloads before shooting if the crossbow is empty |
| `ArmedFighter` + `StanceFighter` → `Clubman` | Always holds his club; holds it raised at his side, with or without the fighting stance |
| `Wardrobe` | Shows the chosen face and headgear, and tints the livery |
| `AldrenVey`, `DockGuard`, `UnboundRebel`, `Fisherwoman`, `CaelanVey`, `MaraVenn`, `BrotherIlsen`, `TessalyRuhn`, `MasterOduvar` | Point to their files; the guard and the rebel also list their wardrobes |
| `Swordsman` → `CrownSoldier`, `LanternWarden` | Swordsmen with wardrobes. The Warden also wears one graft: `use_graft()` performs its move, and another graft's move raises `ValueError` |
| `Townsman` → `RebelInformant`, `PhilosophicalDrunk` | The Townsman with a fixed look; the drunk also sways |
| `Villager` → `GreyingSick`, `Churchman`, `MaskedNoble` → `MaskedLord`, `MaskedLady` | Villagers with wardrobes. The `statue` stage freezes a sick person; `Churchman.set_height("short")` changes the height |
| `StanceFighter` → `GuardDog` | A fighter without a weapon |
| `Choir` | Seven light models cast in ley-iron that move and speak together |
| `LowDetailLoader` | Loads `<Name>.low.glb` where there is one, in `low_detail.py` |
| `Villager` → `Townsfolk` → `Townswoman` | Villagers with a wardrobe and five shared dye colours |
| `Townsfolk` + `KnifeCarrier` → `ArmedTownsfolk` → `Townsman` | A townsman who gestures like a villager and fights with a dagger from his belt |
| `StanceFighter` → `GunnarHollis` | Stays on one knee after an overload until he gets a new gait |
| `CharacterViewer` → `FighterViewer` → `SwordsmanViewer`, `KnifeFighterViewer`, `ClubmanViewer`, `CrossbowHunterViewer`, `HeavyFighterViewer` | Test application for any character |
| `CharacterViewer` → `VillagerViewer` | Test application for a character with gestures |
| `WardrobeSwordsmanViewer` → `ShieldFighterViewer`, `GraftFighterViewer` | Add a key for the shield bash or for the graft |
| `WardrobeControls` | Adds the keys that change a look to either viewer |

## How motions are shared

Motions are calculated on each character's own skeleton, not copied as recorded rotations. Feet and hands aim at targets, so a shorter or taller character still plants the feet and reaches the sword. Stride lengths are fixed numbers in `Walk` and `Run`; a much smaller character should use a subclass with shorter steps.

The cape is simulated once per clip during the build, against the legs, arms and skirt. The part that rests on the sheath follows the sheath. Characters without a cape skip this step.

## Fight moves

`swordsman.perform("thrust")` starts a move. During another move it is queued; with the sword sheathed, he draws first.

Each move lists its windows in `.motions.json`, as frames at 30 per second. `swordsman.open_windows` returns the ones open now, so combat rules can ask whether a move is hitting, blocking, parrying or evading. Dodges also carry a travel distance: `swordsman.step` is the movement for the current frame, in the character's own space.

To add a move, subclass `FightMove` with a list of `(frame, stance)` pairs and add it to `fight_moves()`, or to `club_moves()` for a club.

## Crouching

`CrouchIdle` and `CrouchWalk` in `sneakplay.py` give the gaits `crouch_idle` and `crouch_walk`. Only Aldren has them so far; any other humanoid gets them when his builder adds both to `create_motions`.

## Jumping

`Jump` in `leaps.py` gives the gait `jump`, a pose held while the character is in the air. Only Aldren has it so far.

## Falls

Every builder adds falls on its own to any character that has an `idle_armed` guard. The game calls three methods:

- `fighter.knock_down(from_behind=False)`: he falls, gets up and returns to his guard.
- `fighter.die(from_behind=False)`: he drops his weapon and stays down. `fighter.dead` is then true.
- `fighter.revive()`: he lives again and gets his weapon back, for tests and loading a game.

`fighter.falling` is true from the blow until he stands. `step` carries the movement of the fall, as it does for dodges.

The poses are written once for all humans. Belly, armour, shield and scabbard need no settings, because `Ground` measures the character's mesh and lays him on it. For another kind of body, give its skeleton `limbs()` and `skull()` and write a `Course`, as the dog does.

## Looks

One model holds every swappable part as a separate mesh, such as `DockGuard_Head.2`. `guard.wardrobe.wear(face="2", headgear="coif", livery="moss")` shows the right ones and hides the rest. `wear_random(random)` picks a look for a crowd.

A club is round, so its grip can be turned freely in the hand. When adding a club move, choose `edge`, `elbow` and `slant` so the wrist stays within about 40° of bend. Setting `forearm_twist` on the skeleton, as the rebel does with 0.5, lets the forearm take that share of the twist, like a real arm.

Lighter characters set `self.mesh.detail` below 1 and call `simplify` on sculpted parts. Broader ones pass a `shoulder_shift` to `HumanoidSkeleton`, and fat ones set `self.girth` so the sword arm goes around the belly. `set_stature(0.90)` on the runtime class makes a character shorter and scales his walking speed to match.

`set_general_speed(0.65)` on the runtime class sets how fast a character does everything: gaits, drawing, fight moves and dodges. Aldren is 1. Hit windows follow on their own, because they are tied to animation frames.

Give every head its own `cheekbone_form` (how far it sticks out, distance from the middle, height, width, depth) and `cheek_span` (how much the face widens there). The blush follows the cheekbones. Heads that leave them alone all get the same cheeks.

If a face pokes through the shared coif, build a coif on that head and name it after the face, for example `Coif.5`. `Wardrobe` uses it for that face and `Coif` for the others.

## Adding a character

1. Make a folder with a build script containing a subclass of `HumanoidBuilder`, `SwordsmanBuilder` or `ClubmanBuilder`, and implement `sculpt`. For someone who does not fight, use `HumanoidBuilder` and return `stooped_motions()` or your own list from `create_motions`.
2. Run it in Blender:

   ```text
   blender -b --factory-startup -P characters/AldrenVey/build_aldren.py
   ```

3. Add a small runtime class and a viewer script, as in `AldrenVey/aldren.py` and `AldrenVey/viewer.py`.

Building overwrites that character's `.blend`, `.glb` and `.motions.json` files.

## Light models for crowds

`<Name>.low.glb` is a copy of the character with about 30,000 triangles (35,000 for those with five faces) and 512-pixel textures. The line battle demo uses these; the viewers use the full models. After rebuilding a character, make its light model again:

```text
blender -b --factory-startup -P characters/common/modelling/build_low_detail.py -- characters/AldrenVey/AldrenVey.blend
```
