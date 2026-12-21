# Act II.2 - The Crucible

The second mission of Act II. The Archive's register in Lower Esk carries the seal of the Great Archive, and the Great Archive lies beneath the Grand Cathedral. So far the mission has the cathedral close and the opening scenes; the laboratory under the cathedral is still to be built.

Start it with `main.py w 5`, or press Tab and type `level2.2 option A`, `B` or `C` (the three variants below). `add silver <pieces>` in the console adds silver to the purse.

## The opening

1. Aldren walks out of Ilsen's tunnel into the cathedral close and talks to himself: every seal on the register points to the Grand Cathedral (`support.py`, `SupportLines.arrival`).
2. Then help is waiting in the graveyard. Who comes depends on Act I:
   - Caelan saved and hiding (`story["caelan"] == "alive"`): Koobah and 5 Unbound, sent by Caelan.
   - Otherwise, the fisherwoman let go (`story["fisherwoman"] == "freed"`): Koobah and 5 Unbound, sent by her.
   - Otherwise no Koobah: 8 Unbound offer their clubs for 16 silver. The choice opens after the objectives letter. Without the silver, or after "Not now.", they wait in the graveyard, and Aldren can talk to their captain with E again.
3. The objectives letter follows. Koobah and the Unbound then follow Aldren and fight beside him (`game/companion.py`, `StayClose`). The HUD counts how many are still standing.

`story["crucible_support"]` records `caelan`, `fisherwoman` or `hired`, and `story["crucible_arrival_seen"]` makes the scenes play once.

## Koobah and the Unbound

| | Health | Blows |
|---|---|---|
| Unbound | 45 | swing 20, smash 28, jab 14 |
| Koobah | 135 | slash 60, stab 84, flurry 42 |

Koobah is three times as strong as an Unbound. He fights with a knife and cannot block or be knocked down.

Aldren can give Koobah his crossbow, and only Koobah: walk up to him and press E (`game/lent_crossbow.py`). The crossbow leaves Aldren's belt. Koobah then shoots enemies 3 to 35 m away that he can see, a 45-damage bolt every 2.6 seconds, and draws his knife when they come closer. When he dies, the crossbow falls beside him, and Aldren takes it back with E. He has no crossbow motions, so he holds it at his chest.

## The level

`build_crucible.py` makes the close: the tunnel mouth in the west wall, the graveyard, the cathedral with two towers, buttresses and a locked crypt door on the south side (`CryptDoor`), lamps and `Way_*` markers. Build it after changes:

    blender -b --factory-startup --python-exit-code 1 -P acts/act2/crucible/build_crucible.py

All voiced lines use the stub `acts/act1/ravenmoor_abbey/resources/disturb.mp3`.
