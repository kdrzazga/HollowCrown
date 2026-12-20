# Act I.3: Ravenmoor Abbey, plan

Steps 1 to 4 are done: the mission follows the Tollhouse, the map can be walked through, the Unbound guard it and the infirmary is occupied. Everything marked *(proposal)* goes beyond the scenario, and **Q1** to **Q7** are the decisions at the end.

## From the scenario

- Aldren is ordered to kill the Unbound leader, who turns out to be Caelan.
- In the burning abbey Caelan, who has torn out his own grafts, tells him: "Every graft has a kill-rune, little brother. The Order can stop your heart with one word. They just activated mine."
- Aldren chooses between bringing Caelan in and helping him escape. Either way, the Order fires the kill-rune in front of him.
- A fast, clever player can find a hidden way to save Caelan. It is hard and changes Act III.
- Aldren deserts. His own kill-rune is activated, but it doesn't work. Nobody knows why.

## Course of the mission

1. **The moor** (done). Aldren starts on the path, 40 m from the gate, with sword and crossbow. A Lantern Warden and two Crown soldiers ask him about Koobah; he names Caelan or says he knows nothing. Then they storm the main gate, and a mine kills them.
2. **Into the abbey.** The main gate stays mined and kills anyone who tries it. Two ways are left:
   - the old drain north of the path: under the graveyard into the crypt, unseen
   - the breach in the south wall: through the kitchen yard, the refectory and the infirmary
   In the crypt lie three victims of the Greying, and two churchmen pray over them (done).
3. **What the Unbound do here** (done). The infirmary is full of people sick with the Greying, and the stolen Mercy stands beside their beds. They do not fight. Aldren sees where the elixir from the docks was going.
4. **The church.** Caelan waits at the altar. He does not draw a weapon against Aldren.
5. **The fire** *(proposal, Q1)*. It breaks out when the talk starts and closes the way back through the nave.
6. **The choice.** Bring Caelan in, or help him escape.
7. **The kill-rune.** The Order fires it on the way out, whichever the player chose.
8. **The hidden rescue** *(proposal, Q2)*. A cell behind the crates in the crypt. If Aldren knows about it and gets Caelan there in time, the word does not reach him.
9. **The end.** Aldren's own kill-rune is spoken and nothing happens. He is a deserter, and Act I ends.

## Map

```text
 north
 +---------------+-----------------------------------------------+
 |               |  graveyard   [tower]   orchard                |
 |               |              +---------------------------+    |
 |  drain =======|== under ====>|  CHURCH     loft    altar |    |
 |               |              |  crypt below, hidden cell |    |
 |               |              +---+-------------------+---+-+  |
 | [start] -path-+ GATE         |   cloister walk       | lib- | |
 |               |   forecourt  +-->   garth, well      | rary | |
 |   moor        |              |                       +------+ |
 |               |              |                       |chaptr| |
 |               |              +-----------+-----------+------+ |
 |               |              | refectory | infirmary |        |
 |               |              +-----------+-----------+        |
 |               |                kitchen yard                   |
 |               +---------------------[breach]------------------+
 |                     moor                                      |
 +---------------------------------------------------------------+
```

- The church has four entrances on the ground (west door, cloister, library, orchard), one from the tower to the loft and one from the crypt.
- The loft runs along the west and north side, 4 m up, and looks down on the altar: the place for crossbowmen, or for Aldren.
- The fallen beams and the fire are only on the south side and beside the altar. The fire does not hurt yet.

## What is ready and what is missing

| Need | State |
|---|---|
| Rebels, dogs, food, talks, choices, XP, letters | Ready, from the first two missions |
| Caelan as the rebel leader | Model ready: torn-out grafts, ragged cloak, dagger and knives, `refuse` and `disarm` |
| People sick with the Greying | Model ready |
| Koobah, who comes back here | Model ready |
| Fire that hurts, spreads and closes a way | Missing |
| Caelan walking with Aldren | `Ally` from the Tollhouse can be the base |
| Death by the kill-rune | Missing animation |
| Whether Caelan lived, for Acts II and III | `app.story` can keep it |
| What Aldren told the Warden about Koobah | Kept in `app.story["koobah_contact"]`: `caelan` or `unknown`. Nothing uses it yet |

## Steps

1. **Third mission in a row** (done). The Tollhouse leads to the abbey. `main.py w 3` makes New Game start with 1.3.
2. **The map** (done) as a grey-box in `acts/act1/ravenmoor_abbey`, with the paths for enemies. Until step 5, searching the altar completes the mission.
3. **The Unbound** (done): 18 rebels and 3 dogs on the moor, in the forecourt, the kitchen yard, the refectory, the cloister, the library and the church. One guards the drain, nobody the crypt.
4. **The infirmary** (done): five people in bed, two sick on their feet, two carers, and the Mercy from the docks.
5. **Caelan at the altar:** the talk and the choice.
6. **The fire.**
7. **The kill-rune:** the animation, the flight or the arrest, Aldren's own rune.
8. **The hidden rescue.**
9. **Objectives, XP, balance.**

## Decisions

| | Proposal |
|---|---|
| **Q1. Who sets the fire?** | Crown soldiers, on the Order's command, while Aldren is inside. Nobody told him |
| **Q2. How can Caelan be saved?** | The crypt cell was lined with lead by monks who feared ley-iron. A page in the library tells of it. From the start of the talk Aldren has about 90 seconds to bring Caelan there |
| **Q3. How many enemies?** | Built: 18 rebels and 3 dogs, spread so that the drain meets the fewest |
| **Q4. Can the sick be killed?** | Built: they can be killed, for -10 XP each. The Non-lethal pillar stays meaningful |
| **Q5. Koobah** | He stands by Caelan in the church and runs when the fire starts |
| **Q6. Who fires the kill-rune?** | A voice, unseen. Ser Gunnar Hollis arrives only after Caelan has fallen, and leads into Act II |
| **Q7. XP** | As before: 1 for a kill, 74 without weapons. Also 30 for saving Caelan |
