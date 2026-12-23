# Act III.2 - Deepvault

The last mission. Aldren goes down into the first ley-iron mine, meets the Choir and decides the fate of Varn.

Start it with `main.py w 8`; the training screen opens first, with 1000 XP. Or press Tab and type:

- `level3.2 option A`: Caelan lives and three brothers are free, so the secret ending is open.
- `level3.2 option B`: Caelan is dead, the fisherwoman was freed, so Brother Ilsen is the Ninth Bell.
- `level3.2 option C`: Caelan is dead, she was arrested, so Mara Venn is the Ninth Bell.

## The long descent (`descent.py`)

The level starts at the old mine doors. A corridor of 200 metres leads down to the mine, 8 metres deeper, about a minute at a run. Four torches light it, 50 metres apart, and between them it is black. A dog sleeps under the second and the fourth torch and wakes when Aldren comes within 13 metres.

If Aldren dies after he reached the mine, he starts again at the mine's entrance (story key `descent_walked`).

## The Synod's gate (`veil_gate.py`)

Five Lantern Wardens and the eighth seat of the Synod hold the gate. They want Aldren alive, so they don't attack until he draws a weapon near them, refuses to kneel, keeps his weapons or turns the winch.

| Way | What happens |
|---|---|
| Talk | Needs the Synod's roster, or Tongue. Then the eighth seat tells Aldren to kneel and lay down his sword, axe, crossbow and bombs. He keeps his armour, and the bars rise. If he refuses, it is a fight. |
| Fight | Beat the Wardens, then make the eighth seat open the gate, or turn the winch. |
| Winch | Turn it at once and hold out while the bars rise. |
| Old adit | A low hole in the north wall of the entrance tunnel. Crouch. It comes out behind the gate. |

## The three chambers (`choir.py`, `advocates.py`, `finale.py`)

The bone gallery ends at a crossroads, where the Choir speaks for the first time. Each choice has its own chamber, open in any order:

- **South, the door of bone**: the Choir, in a circle of stones.
- **North, the door of brass**: the envoy of the Gilded Hand, in a half-bricked vault with chests of gold.
- **East, the door of ley-iron**: the heart, the god's skull and the Ninth Bell.

| Ending | How |
|---|---|
| The Crown of a Thousand Voices | Tell the Choir to take you |
| The Breaking | Ask the Ninth Bell how to break the heart, take the pickaxe, and strike the heart |
| The Gilded Throne | Give Deepvault to the envoy of the Gilded Hand |
| The Nameless One (secret) | Ask the Choir to give itself to everyone. Needs Caelan alive and three freed brothers |

The last page lists what became of the people Aldren met.

## Experience

| Deed | Points |
|---|---|
| The eighth seat gave way | 40 |
| The Veil's guard broken | 20 |
| Through the old adit | 30 |
| Any ending | 100 |

Story key: `ending` (`crown`, `breaking`, `throne`, `nameless`).

`build_deepvault.py` builds the level; run it in Blender. `rock.py` makes the rough rock: `Decor_Rock_*` is what the player sees, and the flat `Solid_Bounds_*` behind it, hidden in the game, is what stops him.
