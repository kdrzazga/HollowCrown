# Act II.3 - The Night of Masks

The third mission of Act II. The Duke of Corvain keeps the roster of the Synod in his study, and tonight he holds a masked ball.

Start it with `main.py w 6` (cuirass, helmet, axe, two bombs, Koobah alive), or press Tab and type:

- `level2.3 option A`: Koobah survived the Crucible.
- `level2.3 option B`: he did not.

- `level2.3 option C`: the fisherwoman was freed, no Koobah.

The Ninth Bell is Caelan in option A, Mara Venn in B and Brother Ilsen in C.

## The opening

Tessaly hands Aldren a mask in the street (`briefing.py`). She cannot forge an invitation. If Koobah is alive he says he will be inside, carrying wine. `story["masks_briefing_seen"]` makes the scene play once.

## The disguise (`masquerade.py`)

The mask is a belt item that Aldren puts on and takes off. It hides his helmet while he wears it.

- Masked, with no weapon in hand, nobody inside the grounds bothers him.
- Unmasked, or with a weapon in hand, every guard who sees him attacks and the bell rings.
- In the garden the mask does not help: guests do not walk among the hedges. The terrace is safe.
- A bomb anywhere raises the alarm.
- The alarm sends every guard after him, opens the inner doors except the study, brings the Duke down to fight, and makes the guests and cooks cower.

## The ways in

| Way | What happens |
|---|---|
| Front door | Always shut. The steward asks for the invitation. |
| Garden wall | Iron bars close the gap between the forecourt and the garden, so the wall is the only way in from the street. A crate, a parked wagon and another crate on it (`wagon.py`) in the south street, a soft heap inside, four garden guards among the hedges, then the terrace doors into the ballroom. It also works as a way out: small crate, heap, tall crate, wall. |
| Rear door | Koobah opens it from inside. Without him it is barred, and only Strong Arms breaks it. From inside, Aldren lifts the bar himself. |

The rear door leads to the short hall:

- The kitchen is next door. Two cooks are always there, and one screams 0.8 seconds after Aldren steps in.
- E pushes one end of the wardrobe aside. Behind it a dark passage 1.4 m high, lit only at its two ends, leads to the back of another wardrobe, in an empty royal bedroom. The bedroom door opens on the hall, and the hall leads to the ballroom.

## The guests

- **Overheard talks** (`eavesdropping.py`): three pairs hold a secret. Aldren hears them from 1.9 to 5 m away in the ballroom. Closer than that they fall silent, and beyond 6.5 m he loses them; the talk goes on from the same line when he comes back. Each gives 20 points and a story key: `knows_study_key` (fourth couple, by the terrace doors), `knows_gilded_hand` (the envoy and the Synod member near the feast), `knows_ninth_bell` (eighth couple).
- **Chit-chat** (`chit_chat.py`): E talks to any of the sixteen dancing guests while Aldren is masked. Each has an opening and two questions, and an answered question disappears. The graft Truthsight marks lies in both.

## The Duke (`duke.py`)

He comes into the ballroom with two bodyguards after the third overheard talk, or, armed and angry, after the alarm. He walks between four groups of guests and stays 16 seconds with each. The study key hangs on his belt.

| Way to the study | What happens |
|---|---|
| Steal the key | E from behind him. One bodyguard looks back for 4 seconds in every 11. If the Duke or a bodyguard sees it, Aldren keeps the key but the alarm rings. The prompt warns when someone is watching. |
| Bargain | E from the front. Needs the overheard talk about the Gilded Hand. Asking for the roster instead calls the guards. |
| Kill him | The key can be taken from his body. |
| Break the door | Strong Arms only. Any guard within 12 m hears it, and one stands in the hall beside the door. |

## The study and the ending (`study.py`, `ninth_bell.py`)

Reading the roster on the desk brings the Ninth Bell from behind the curtain: Caelan if he lives, otherwise Brother Ilsen if the fisherwoman was freed, otherwise Mara Venn. After the scene Aldren leaves the palace grounds by any way, and the mission ends. Story keys: `synod_roster`, `ninth_bell` (`caelan`, `ilsen`, `mara`), `duke` (`dead`, `bargained`, `robbed`, `untouched`).

## The paintings

Matejko's Battle of Grunwald hangs in the hall at its real size, 9.87 x 4.26 m. The ceiling and the two bedroom paintings are described under Files.

## The feast and the road

The far end of the ballroom holds a table with a roast pig, wine, and eight meals that heal: chicken, bread and blood sausage (`feast.py`).

A road runs all the way round the palace. Seven citizens walk it (`citizens.py`), stop when Aldren stands in their way, and cower when he has a weapon in hand near them.

## Experience

| Deed | Points |
|---|---|
| Over the garden wall | 20 |
| Secret passage found | 30 |
| Inside the ball, and nobody noticed | 40 |
| Each talk overheard (three) | 20 |
| Study key picked from the Duke's belt, unseen | 40 |
| The Duke's silence bought | 30 |
| Study key taken from the Duke's body | 10 |
| Study door broken | 15 |
| The Synod's roster taken | 50 |
| The Ninth Bell unmasked | 30 |
| The palace never knew (no alarm) | 40 |

## Files

| File | What it holds |
|---|---|
| `build_night_of_masks.py` | The level; run it in Blender |
| `ballroom.py`, `feast.py`, `royal_bedroom.py` | The two show rooms |
| `resources/` | The ceiling painting (used twice along the vault) and the three framed paintings |
| `palace_doors.py` | Doors, handles and the swinging wardrobes |
| `guards.py`, `guests.py`, `citizens.py` | Guards, dancing couples, cooks, people on the road |
| `eavesdropping.py`, `chit_chat.py` | What the guests say |
| `duke.py`, `study.py`, `ninth_bell.py` | The Duke, his study, the roster and the ending |

The ornaments and textures are in `game/modelling/ornaments.py` and `palace_materials.py`, the bell in `game/build_bell_sound.py`, the mask in `characters/AldrenVey/build_mask.py`.
