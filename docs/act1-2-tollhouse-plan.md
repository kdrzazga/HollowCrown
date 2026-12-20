# Act I.2: The Tollhouse, plan

Everything but Caelan's Warden dress (step 4) and the final balance (step 9) is done. *(proposal)* marks what was added to the brief, and **Q1** to **Q8** point to the decisions at the end.

## Course of the mission

1. **Arrival.** Aldren meets his older brother Caelan on the toll road, and they talk. The player cannot leave before the talk is over.
2. **Koobah.** When Aldren walks away, a stranger comes up to Caelan. "Hello, Koobah." Aldren can see and hear this, but does not know that Koobah is the rebel informant.
3. **The Crown soldier.** He waits in front of the entrance and asks for orders (see below).
4. **The building.** Aldren enters through its only entrance. From then on Caelan is gone from the map, and Koobah is in the last room.
5. **Clearing.** Connected houses full of rebels, one after another.
6. **The last room.** Koobah is alone there. A short talk, he shouts for the guards, and two rebels and a dock guard come in through the outside door (**Q3**).
7. **The keys.** They lie in the last room and open the Tollhouse.
8. **The Tollhouse.** A separate building. It holds the ledger from the scenario: the Mercy was bound for a noble estate of about 40 people, in quantities that could treat a city (**Q2**).

## Map

```text
 north
   +-------------- toll road, with the barrier and the river bridge -------------+
   |                                                                             |
   |   [Caelan]                                               +-------------+    |
   |   [start]                                                |  TOLLHOUSE  |    |
   |      |                                                   |  locked,    |    |
   |      | about 35 m, the building is in sight              |  ledger     |    |
   |      v                                                   +------+------+    |
   |   +--------+---------+----------+---------+-----------+         |           |
   |   | 1      | 2       | 3        | 4       | 5         |         |           |
   |   | shop   | cooper  | open     | store   | last room |  outside door       |
   |   | (only  | upstairs| yard     | with    | Koobah,   +====>  back yard     |
   |   |  way in| gallery |          | cellar  | keys      |  locked until the   |
   |   |        |         |          |         |           |  guards come in     |
   |   +--------+---------+----------+---------+-----------+                     |
   +-----------------------------------------------------------------------------+
```

- A row of five houses with the walls between them broken through *(proposal)*. The route bends, so no shot or look reaches from one end to the other.
- Every house plays differently *(proposal)*: a narrow shop, a gallery above a workshop, an open yard, a dark store with a cellar that leads around the rebels, and the last room.
- The player must come in by the front. The outside door and the Tollhouse stay locked, and fences close the way around the row.
- The road leaves a clear view back to Caelan from 10 to 20 m away. That is where the player should see Koobah.
- About 12 rebels and 2 dogs inside *(proposal)*, against 18 and 7 at the docks, plus food in three rooms (**Q6**).

## The talk with Caelan

In the game, in `acts/act1/tollhouse/meeting.py`. About 70 seconds when spoken. Aldren and Caelan use each other's names and "older brother" / "younger brother".

| Who | Line |
|---|---|
| Caelan | Aldren! You are late, younger brother. Mother would have sent me out with a lantern. |
| Aldren | You tell me so, older brother. I remember nothing of her, Caelan. Only your stories. |
| Caelan | Then I will keep telling them. Three years we have served side by side, Aldren, and you still forget to eat before a fight. |
| Aldren | Three years, Caelan, and you still talk before one. |

Aldren remembers nothing before he was sixteen, and the scenario later shows that their family was a story implanted in both. So all he knows of it comes from Caelan. 

Then one of two branches, read from `app.story["fisherwoman"]`:

| Choice at the docks | Line |
|---|---|
| Arrested | Caelan: "Your old fisherwoman, Aldren. They questioned her for two nights and learned nothing. On the third morning her cell was empty." |
| | Aldren: "Empty? Who had the keys, Caelan?" |
| | Caelan: "Half the garrison, younger brother. Nobody saw a thing." |
| Let go | Caelan: "One thing is strange, Aldren. Eighteen rebels on the harbour, and nobody to lead them. They say it is an old fisherwoman. Was she not there?" |
| | Aldren: "I saw fishermen and coopers, older brother. No one else." |
| | Caelan: "Weird. Well. The sea is big." |

Caelan helped her escape. The player gets only small hints: he looks away, and answers too quickly.

| Who | Line |
|---|---|
| Caelan | And today? What does the Order want from you here, Aldren? |
| Aldren | It's secret, Caelan. You know the procedures. |
| Caelan | I do. I taught you half of them. Go, then, and come back in one piece, younger brother. |

When the mission is started directly, without a choice at the docks, the first branch is used. After a failed attempt the talk is not repeated.

When Aldren is 5 m away, Koobah comes running up the road. Caelan says: "Hello, Koobah." The rest is too quiet to understand. Both are gone once Aldren enters the first house.

## The Crown soldier

Aldren has his sword and crossbow from the very beginning of the mission, whatever he found at the docks.

| Who | Line |
|---|---|
| Crown soldier | Sir! I was assigned to help you with your task. |
| Crown soldier | I'm awaiting your orders! |

| Aldren's answer | What the soldier does *(proposal)* | XP |
|---|---|---|
| 1. You go forward. I'm behind you, helping with my crossbow. | Goes ahead from house to house and attacks every rebel he sees. Waits when Aldren falls more than 9 m behind. Stops before the last room and then follows | 20 |
| 2. Sure, let's fight side by side. Two swords against rebels. | Stays beside Aldren and fights rebels once they are alarmed | 10 |
| 3. I don't need help. Dismiss, soldier! | Walks back down the toll road and is gone | 0 |

He has 140 health, blocks some blows with his shield, and can die. Aldren cannot hurt him. Rebels he kills count for XP, but the 74 XP for using no weapons are lost once he strikes anyone *(proposal)*.

## The last room

| Who | Line |
|---|---|
| Aldren | It's you! You are with the rebels! |
| Koobah | You will die! Guards! |

The talk starts as soon as Aldren steps into the room, and he keeps his weapon in hand. The outside door opens at the shout, and the fight starts. The player can move again at once.

- **The attackers:** a dock guard and two rebels. The dock guard has 90 health, twice a rebel's, hits for 26 to 38 and blocks more often *(proposal)*.
- **Aldren's surprise** *(proposal)*: "A dock guard? You serve the Crown!"
- **Koobah** cowers until the guards are in, then runs out through the open door and is gone. He cannot be hurt, because he returns in the abbey mission.
- **After the fight** a note on the screen points to the keys on the wall.

## What already exists

| Needed | State |
|---|---|
| Talks with voices, choices and gestures | Ready. A talk now takes one other speaker; here two speakers need gestures |
| Rebels, dogs, paths, fighting, keys, doors, food, XP, letters | Ready, from the docks |
| Koobah | Model ready: `RebelInformant`. He only has townsfolk gestures, no fighting moves |
| Dock guard | Ready: `BribedGuard` in `game/enemy.py` |
| Caelan | Model ready, but as the rebel leader he becomes later: torn-out grafts, ragged cloak (**Q1**) |
| Two missions in a row | Ready |

## Steps

1. **Two missions in a row** (done). The docks lead to the Tollhouse. XP and the fisherwoman choice carry over. Failing restarts only the current mission. `main.py w 2` makes New Game start with 1.2.
2. **Shared code** (done): `game/field_mission.py`, `game/deeds.py`, `game/plot.py` and `game/modelling`. Talks between several people come with step 5.
3. **The map** (done) as a grey-box in `acts/act1/tollhouse`, with the paths for enemies. The guards open the outside door.
4. **Caelan in Warden dress** (left out for now). Until then he wears his rebel look from the abbey.
5. **The opening** (done): the talk with both branches, the walk away, Koobah's arrival and "Hello, Koobah".
6. **The building:** rebels, dogs, food and the Crown soldier are done; Caelan leaves and Koobah moves to the last room when Aldren goes in.
7. **The last room** (done): the talk, the guards at the door, the dock guard as an enemy, the keys.
8. **The Tollhouse** (done): the ledger, the end of the mission and its XP.
9. **Balance, README, exe.**

Each step can be played before the next one starts. Voices can be added at any time: lines without a recording are shown as text.

## Decisions

| | |
|---|---|
| **Q1. Caelan** | He still serves as a Warden here and disappears after this mission, before Ravenmoor Abbey. He gets a Warden look: clean uniform, whole glowing grafts, trimmed beard. Today's model stays for the abbey. The scenario document still says "six months ago" and has to be changed |
| **Q2. The Tollhouse** | Two rooms, no enemies. Reading the ledger ends the mission |
| **Q3. The dock guard** | Bribed by the rebels, stronger than a rebel. Aldren is surprised to see him |
| **Q4. Koobah** | He runs away through the open door and returns in the abbey mission |
| **Q5. The brothers** | Three years together, counting Aldren's time as a squire |
| **Q6. Enemies** | About 12 rebels and 2 dogs inside |
| **Q7. XP** | The same rules as at the docks: 1 for a kill, 74 without weapons. Also 10 for fighting side by side with the Crown soldier, 20 for sending him ahead |
| **Q8. Objectives** | "Find the rebel informant. Search the Tollhouse." |
