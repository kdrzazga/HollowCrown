# Characters

Characters are built by Python scripts in Blender and shown by Panda3D. The two sides share only files: GLB models and a `.motions.json` with clip lengths, speeds and events.

```text
common/modelling   runs inside Blender
common/runtime     runs in the game (Panda3D)
AldrenVey          one folder per character
```

## Build-time classes

| Class | Purpose |
|---|---|
| `HumanoidBuilder` | Template: sculpt, rig, record motions, save, export |
| `SwordsmanBuilder` | Adds a weapon, its sheath, and the armed, draw and sheathe motions |
| `AldrenVeyBuilder` | Aldren's head, outfit, cape and longsword |
| `Skeleton` → `HumanoidSkeleton` | 27 shared bones, including fingers and hand grips |
| `Pose` | Forward kinematics plus arm and leg reaching |
| `Motion` → `Idle`, `Gait`, `DrawSword`, `SheatheSword` | One movement each |
| `Gait` → `Walk`, `Run` | The same step logic with different numbers |
| `Armed` | Wraps any motion and puts the sword in the right hand |
| `Stance` | One full fighting pose: sword, blade angle, hips, feet, left arm |
| `Guard` | The fighting stance used as the armed idle |
| `FightMove` → `Thrust`, `Cut`, `Lunge`, `Feint`, `Block`, `Riposte`, `Dodge` | A list of stances on a timeline, starting and ending in guard |
| `SheathedWeapon` → `Longsword` | Weapon and sheath geometry |
| `Cape` | Cape bones and cloth simulation |
| `MaterialLibrary`, `MeshBuilder` | Shared materials and mesh tools |

## Runtime classes

| Class | Purpose |
|---|---|
| `Character` | Loads the model, blends clips, exposes joints |
| `Humanoid` | Idle, walk and run |
| `Swordsman` | Draws, sheathes and fights; moves the weapon between sockets |
| `AldrenVey` | Points to his files |
| `CharacterViewer` → `SwordsmanViewer` | Test application for any character |

## How motions are shared

Motions are calculated on each character's own skeleton, not copied as recorded rotations. Feet and hands aim at targets, so a shorter or taller character still plants the feet and reaches the sword. Stride lengths are fixed numbers in `Walk` and `Run`; a much smaller character should use a subclass with shorter steps.

The cape is simulated once per clip during the build, against the legs, arms and skirt. The part that rests on the sheath follows the sheath. Characters without a cape skip this step.

## Fight moves

`swordsman.perform("thrust")` starts a move. During another move it is queued; with the sword sheathed, he draws first.

Each move lists its windows in `.motions.json`, as frames at 30 per second. `swordsman.open_windows` returns the ones open now, so combat rules can ask whether a move is hitting, blocking, parrying or evading. Dodges also carry a travel distance: `swordsman.step` is the movement for the current frame, in the character's own space.

To add a move, subclass `FightMove` with a list of `(frame, stance)` pairs and add it to `fight_moves()`.

## Adding a character

1. Make a folder with a build script containing a subclass of `HumanoidBuilder` or `SwordsmanBuilder`, and implement `sculpt`.
2. Run it in Blender:

   ```text
   blender -b --factory-startup -P characters/AldrenVey/build_aldren.py
   ```

3. Add a small runtime class and a viewer script, as in `AldrenVey/aldren.py` and `AldrenVey/viewer.py`.

Building overwrites that character's `.blend`, `.glb` and `.motions.json` files.
