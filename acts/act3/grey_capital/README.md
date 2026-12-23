# Act III.1 - The Grey Capital

The first mission of Act III. The Synod has poisoned the wells of the capital with the Greying. Aldren crosses the dying city to the Mine Gate, on the road to Deepvault.

Start it with `main.py w 7`. The training screen opens first, with 1000 XP to convert into Ley points. Or press Tab and type:

- `level3.1 option A`: the fisherwoman was freed, Koobah came with Aldren, Aldren has the roster.
- `level3.1 option B`: she was arrested, Koobah died earlier, Aldren has the roster.

Coming from mission 2.3, the training screen opens between the acts by itself.

## The city

- **Koobah's farewell** (`farewell.py`): if he came this far, he shows his grey hand, Aldren promises an end to the Greying, and he leaves through the cellar door.
- **The dead** (`the_dead.py`): twelve people turned to ash statues, fourteen bodies, four dead dogs.
- **The well**: a man warns Aldren that the Greying is in the well, and turns to stone in front of him.
- **Drinking** (`poisoned_well.py`): Aldren can drink from that well. He gets sick and loses 1 health every 3 seconds until he dies. A dose of Mercy cures him: press its belt key, or ask for one in the shelter if he gave his Mercy away. The fisherwoman's rescue cures him too.
- **The burners**: two Crown soldiers in the east of the square attack on sight.
- **The clean well** (`poisoners.py`): in the yard north of the square an inquisitor and three Lantern Wardens guard a cart. On it lie a sealed order and a case with six doses of Mercy (`mercy_stock.py`), which go to the belt. Aldren can cover the well before they poison it.
- **The shelter** (`shelter.py`): the open door on the north side of the west street. The host explains the ways out, and takes the Mercy for the sick.

## The ways out

| Way | What happens |
|---|---|
| Persuade the captain (`mine_gate.py`) | Show him the sealed order, or the roster if Tongue is trained. The garrison opens the gate and calls off all patrols (`patrol.py`): they stop chasing Aldren unless he attacks them. |
| Storm the gate | Five soldiers. They fight when Aldren draws a weapon near them, threatens the captain or turns the winch. The bars take about 6 seconds to rise far enough. |
| The tanners' lane (`ash.py`) | From the south side of the square, under the wall. The ash costs 3 health every 1.2 seconds. Ashward halves it at rank 1 and stops it at rank 2. |

## Gunnar (`gunnar.py`)

Both ways out lead to the mine road, where Gunnar waits. He and Koobah can be seen through the bars of the gate. If Koobah came along, Gunnar kills him in front of Aldren. The mission cannot end while Gunnar lives.

- **Fight him**: 260 health, 45 damage with the slam, 30 with the sweep. Heavy blows don't knock him down.
- **Lure him**: rotten boards cover an old shaft south of the road. They hold Aldren. They break as soon as Gunnar steps on them, and the fall kills him. Afterwards the hole is open, and it kills Aldren too.

## The fisherwoman's debt

If Aldren freed her in I.1 she keeps the shelter. The first time he would die in this mission, he wakes in the shelter with 60% of his health instead, and his enemies go back to their posts. It works once per attempt.

## Experience

| Deed | Points |
|---|---|
| The Synod's order found | 25 |
| Mercy taken from the poisoners | 10 |
| A clean well saved | 30 |
| Mercy given to the sick | 50 |
| The garrison persuaded | 40 |
| The Mine Gate stormed | 20 |
| Out by the tanners' lane | 30 |
| Gunnar lured onto the rotten boards | 30 |
| Out of the dying city | 40 |

Story keys: `mercy_given`, `mercy_kept`, `well_saved`, `garrison` (`persuaded`, `dead`), `fisherwoman_debt` (`paid`), `gunnar` (`shaft`, `slain`), `koobah` (`killed by Gunnar`).

`build_grey_capital.py` builds the level; run it in Blender.
