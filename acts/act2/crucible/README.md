# Act II.2 - The Crucible

The second mission of Act II. The Archive's register in Lower Esk carries the seal of the Great Archive, and the Great Archive lies beneath the Grand Cathedral. Under the cathedral lies the Crucible, the Synod's laboratory of glass vats.

Start it with `main.py w 5` (Aldren then starts with the cuirass, the helmet and the two-handed axe from Oduvar's forge), or press Tab and type `level2.2 option A`, `B` or `C` (the three variants below). `add silver <pieces>` in the console adds silver to the purse.

## The opening

1. Aldren walks out of Ilsen's tunnel into the cathedral close and talks to himself: every seal on the register points to the Grand Cathedral (`support.py`, `SupportLines.arrival`).
2. Then help is waiting in the graveyard. Who comes depends on Act I:
   - Caelan saved and hiding (`story["caelan"] == "alive"`): Koobah and 5 Unbound, sent by Caelan.
   - Otherwise, the fisherwoman let go (`story["fisherwoman"] == "freed"`): Koobah and 5 Unbound, sent by her.
   - Otherwise no Koobah: 16 Unbound offer their clubs for 16 silver. Once hired they march in three squads of five (`BandSquad`, `KeepFormation` in `game/orders.py`), spaced out behind Aldren; when one squad starts fighting, every Unbound not in a fight himself runs to ring that enemy from all sides. In the narrows (`narrows` in `crucible.py`: the chapel door, the chapel, the stairs and the corridor) they stop marching abreast and follow Aldren's own footsteps two by two, pair after pair (`BandColumn`). The sixteenth is the rearguard. The choice opens after the objectives letter. Without the silver, or after "Not now.", they wait in the graveyard, and Aldren can talk to their captain with E again.
3. The objectives letter follows. Koobah and the Unbound then follow Aldren and fight beside him (`game/companion.py`, `StayClose`). The HUD counts how many are still standing.

`story["crucible_support"]` records `caelan`, `fisherwoman` or `hired`, and `story["crucible_arrival_seen"]` makes the scenes play once.

## Koobah and the Unbound

| | Health | Blows |
|---|---|---|
| Unbound | 45 | swing 20, smash 28, jab 14 |
| Koobah | 135 | slash 60, stab 84, flurry 42 |

Koobah is three times as strong as an Unbound. He fights with a knife and cannot block or be knocked down.

Aldren can give Koobah his crossbow, and only Koobah: walk up to him and press E (`game/lent_crossbow.py`). The crossbow leaves Aldren's belt. Koobah then hunts on his own: he picks the nearest enemy he can see within 40 m (alarmed or not), walks up to 20 m with a clear line, and shoots a 45-damage bolt every 2.6 seconds. He draws his knife when an enemy comes within 3 m, and he never strays more than 30 m from Aldren. When he dies, the crossbow falls beside him, and Aldren takes it back with E. He has no crossbow motions, so he holds it at his chest.

## The close

Seventeen Crown soldiers stand guard in the close (`CloseSoldier_*`, `garrison.py`): six on the south side, seven on the north side and four behind the apse. They are aggressive: 90 health, they see 18 m in a wide arc, chase up to 80 m, strike faster and block more often. They stand in five squads (`CloseSoldier_<squad>_<n>`): south-west (3), south-middle (3), north-west (4), north-east (3) and behind the apse (4). When one soldier is alarmed, his squad comes; the others keep their posts until they see Aldren or his companions themselves. Up to three attack Aldren at once. They and the Lantern Wardens below (`garrison.py`) attack anyone they see: Aldren, Koobah and the Unbound alike.

## The crypt chapel

A chapel stands against the south wall of the nave. Its west door (`Solid_CryptDoor`) is locked, and a churchman keeps the key (`laboratory.py`, `Doorkeeper`). Ways in:

| Way | Experience | What happens |
|---|---|---|
| Pay 20 silver | 10 | He lets Aldren in and walks away. |
| Koobah vouches (only while Koobah is alive and with Aldren) | 20 | Koobah threatens to tell the Duke's men about the carts of the dead. |
| Threaten him | 5 | He opens the door and runs, and the Lantern Wardens below are alarmed. |
| Break the door (Strong Arms graft) | 15 | Press E at the door. |

`story["crucible_door"]` remembers an opened door. Inside, stairs go down 6 m to the laboratory.

## The laboratory

- A corridor leads from the foot of the stairs into the vat hall under the nave. Three Lantern Wardens guard it (`LabWarden_*`, 110 health), and two Synod alchemists cower when fighting starts.
- A fire pipe (`entrance_trap.py`, the catacombs' fire jet from Lower Esk) guards the mouth of the hall, on the west wall where the corridor opens into it. It has no button: the first time one of the Unbound steps into the mouth, it burns for 5 seconds and kills everyone in the flames, whoever is caught in them. Aldren and Koobah can cross without setting it off, but burn like anyone else if they stand in the flames. It never fires again. When Aldren walks into the corridor below the stairs, the Unbound (not Koobah) charge ahead on their own to the hall mouth, set the trap off and burn. Survivors fall back in behind Aldren once the fire dies. In the hired variant (no Koobah) the sixteenth Unbound is a rearguard (`RearguardCompanion`): he keeps 4 m behind Aldren, never fights and cannot be hurt until the charge, so somebody is always left to take the trap.
- Walking into the hall plays a short scene: Aldren sees that every man in the glass has his face.
- Twenty vats stand in two rows. Eight hold brothers (`Brother_*`, `characters/CrucibleBrother`): press E at a vat to drain it, and the brother breaks free (+15 each). The other twelve vats are empty.
- At the west end of the aisle lies a broken vat with a brass plate: Vessel C, Caelan's (+10).
- The register lies on the desk at the north end (+40). It names Caelan the first vessel and Aldren the fourteenth.
- Two alchemic bombs stand on the same desk (`game/bombs.py`). They get one belt slot with a count; its key throws one where Aldren looks. A blast does 135 damage, as much as three crossbow bolts, to everyone within 4.5 m whom it can reach, Aldren and his companions included. Unused bombs are kept in `story["bombs"]` for the next mission.
- If Koobah is alive when the mission is completed, `story["koobah_companion"]` is set and `game/road_companion.py` puts him beside Aldren at the start of the next mission, and of every one after it that he survives.
- After reading the register, leave the chapel by its door to complete the mission. `story["crucible_truth"]` and `story["brothers_freed"]` are saved for the secret ending, which needs at least three freed brothers.

## The level

`build_crucible.py` makes the close, the crypt chapel and the laboratory: the tunnel mouth in the west wall, the graveyard, the cathedral with two towers, buttresses and a locked crypt door on the south side (`CryptDoor`), lamps and `Way_*` markers. Build it after changes:

    blender -b --factory-startup --python-exit-code 1 -P acts/act2/crucible/build_crucible.py

All voiced lines use the stub `acts/act1/ravenmoor_abbey/resources/disturb.mp3`.
