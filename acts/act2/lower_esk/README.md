# Act II.1 - Lower Esk

The first mission of Act II and the start of the hub city.

- Opening cut-scene: Ser Gunnar Hollis and Ser Mara Venn by the smoking ruin of Ravenmoor talk about the Vey brothers' treason, the fire Mara set, and the failed kill-rune. Mara's lines follow the Act I outcome (`caelan_choice`, `caelan`).
- Arrival cut-scene: Aldren walks through the gate of Lower Esk and talks to himself: the city, the origin of the Greying, and Caelan - hiding if he was saved, remorse if he was turned in, failure if he died fleeing.
- After that the objectives letter opens and the street is free to walk.
- Contacts (`game/contact.py`), each talked to with E, with a greeting on the first visit, a short line on later visits, three questions and a farewell:
  - Brother Ilsen at the catacomb door, east end of the street: the old tunnels and the fresh Greying dead in the catacombs.
  - Tessaly Ruhn under the tavern sign: passes and seals, and the papers she wants from the Archive's house.
  - Master Oduvar at his forge in the south-west corner of the square: kill-runes, why Aldren's failed, black-market grafts.
- First quest, The Fresh Dead (`fresh_dead.py`), given by Brother Ilsen under "Can you guide me?":
  1. Examine three of the seven bodies with E (5 XP each): the woman on the westernmost bier, and two of the bodies on the floor. This also works before talking to Ilsen.
  2. After the third, two hired carriers come down the stairs and attack, once Aldren is at the bottom of the catacombs.
  3. Search a dead carrier for the Archive's writ (10 XP) and report to Ilsen.
  4. Tell him about the blue dust (40 XP, `story["ilsen"] = "trusted"`, whole map) or keep it back (20 XP, `"wary"`, upper tunnels only). The map is only a story flag so far.
- Finishing the quest banks the XP, so dying later doesn't undo it. Dying before that restarts the quest. The opening scenes play once per playthrough.
- Second quest, The Paper Trail (`paper_trail.py`), given by Tessaly Ruhn under "What do you want?":
  1. She gives Aldren a pass for the Archive's house (`chancery.py`), the building next to the tavern sign. With it the sentry tolerates him in the front office. Without it, behind the counter, or with a weapon drawn, a sentry who sees him within 7 m shouts "Leave! Now!" and gives him 5 seconds to stop trespassing before attacking. Sentries give up and return to their posts once he leaves the building, or 12 m outside it if he has wounded one. Exception: if a sentry has caught him and he has the keys, leaving does not help, and the sentries hunt him through the whole city until he or they are dead. Stealing the keys unseen has no such consequence.
  2. Take the keys from the board behind the counter. The way round the right end and along the back wall is outside the sentry's view.
  3. Unlock the records room: the inner door behind the counter, or the side door in the alley, behind the shelves. Both sentries stand in the front office. Ironhand breaks both doors without keys. The first door opened earns 10 XP.
  4. Take the papers (10 XP): the Great Archive ordered the trials, its seals point to the Grand Cathedral, and forty living people are listed for the next trial.
  5. Hand over everything (20 XP, `story["tessaly"] = "paid"`) or burn the names first (40 XP, `"respected"`). Never alarming a sentry earns 30 XP more; alarming them but killing none earns 15.
- Two of Tessaly's lines are lies that Truthsight reveals.
- All three quests share `game/errand.py`: offer, reminder, report, choice of endings, closing line. The seal for the Great Archive is only a story flag so far.
- Third quest, Cold Iron (`cold_iron.py`), given by Master Oduvar under "Can you make me stronger?":
  1. Go out through the gate to the wrecked wagon in the north-west corner of the moor (`moor.py`). Three wild dogs attack within 10 m of the dead Warden courier.
  2. Search the courier (10 XP): a bar of ley-iron, and a letter signed by the Ninth Bell.
  3. Choose what Oduvar does with the iron: work it into the grafts (3 Ley points and 10 XP, `story["oduvar"] = "strengthened"`), or read the kill-rune (40 XP, `"read"`), which shows it was cut false on purpose by the Ninth Bell. The Ley points can be spent at once, because the forge opens when the talk ends.
- Oduvar's services (`workshop.py`): "I want to buy your services." opens the character screen. One Ley point costs 5 silver. He also sells a cuirass (45 silver, blows hurt 25% less) a helmet (30 silver, +30 health) and a two-handed axe (60 silver, 1.75 times the sword's damage, its own belt slot; Aldren holds it in both hands with its own moves, `axe_*` clips from `characters/common/modelling/axeplay.py`), kept on the character sheet for the rest of the game. Training and grafts bought there work at once. The purse (`game/purse.py`) is shown above the XP. Silver comes from the dead courier (15), the dead carriers (16), Tessaly's fee (20), dead sentries (10 each) and dead townsfolk (3 each), searched with E (`game/pockets.py`), and from missions 1.2 (up to 18) and 1.3 (21). Finishing a quest or paying Oduvar banks the silver, so dying later doesn't undo it.
- Catacombs under the crypt house at the east end of the street (south side, door next to Ilsen): stairs down to a tuff hall with pillars, bone niches and four biers. Seven fresh Greying dead lie on the biers and the floor, only patched or crusted, not stone. Aldren remarks on them the first time he reaches the bottom.
- Town walls and houses use warm sandstone and ochre plaster (`sandstone`, `ochreplaster`, `tuff` in `game/modelling/materials.py`), so Esk doesn't look like the grey abbey. The Ravenmoor ruin of the opening keeps grey stone.

The building is the city office of the Royal Alchemy Archive. Characters call it the Archive's house; the main seat, the Great Archive, lies beneath the Grand Cathedral (mission 2.2, `acts/act2/crucible`). Code and level parts keep the name Chancery. It carries a large sign, ROYAL ALCHEMY ARCHIVE (`game/modelling/signboard.py`), 11.5 m wide with a coat of arms at each end and two lamps.

Two houses on the north side of the street stand open (`open_house.py`): the sandstone one 20 m inside the gate, and the tavern next to the Archive's house. Each has 7 pieces of food: 3 on the table, 3 on the shelf, 1 on the crates.

## The hunters and the escape

Taking the Archive's papers brings Ser Gunnar Hollis and Ser Mara Venn to the gate 3 seconds later (`manhunt.py`, `game/gate_hunter.py`).

- They cannot be killed: blows only shake them or knock them down. The first time Aldren hits either of them, both leave the gate and hunt him through the whole city and the catacombs until he is dead.
- Until then they stand outside the gate. Gunnar fights Aldren outside the gate or within 4 m; Mara shoots at him within 34 m if she sees him, and draws her sword within 3.2 m.
- Each kills one or two strollers in the first 26 m of the street: Gunnar walks in with the hammer and goes back to his post, Mara shoots from hers. After the first, each waits for Aldren to be within 60 m, or 90 seconds.
- Ilsen, Tessaly and Oduvar tell the news first when talked to. Everyone else in town can be asked with E. Seeing the hunters within 40 m also makes Aldren aware.
- Only Ilsen offers the way out, under "Is there another way out of the city?". Once Aldren agrees, he walks down to the west wall of the catacombs (`escape.py`). When Aldren stands beside him, he prays, and a stone slab sinks (`game/resources/stone.wav`, made by `game/build_stone_sound.py`).
- Walking through the tunnel behind it (`old_tunnel.py`) ends the mission: 30 XP, `story["esk_escape"] = "catacombs"`.
- If Aldren dies after finishing Tessaly's quest, he starts again on the street by the square, because the hunters hold the gate.

Build the level after changing markers:

    blender -b --factory-startup --python-exit-code 1 -P acts/act2/lower_esk/build_lower_esk.py

Console shortcuts (TAB): `level2.1 option A` (Caelan turned in, died), `level2.1 option B` (helped to escape, died), `level2.1 option C` (saved, hiding). Or start with `main.py w 4`.

All voiced lines use the stub `acts/act1/ravenmoor_abbey/resources/disturb.mp3`.

## The fire trap

A button on the east wall of the catacombs, opposite the hidden passage, fires a pipe on the wall beside the foot of the stairs (`fire_trap.py`, `trap_fittings.py`). For 5 seconds the flames kill everyone near the foot of the stairs, Aldren included; Gunnar and Mara are only knocked down. It works again 2 seconds later. It also kills Brother Ilsen on his way to the passage, and then the mission fails (`Escape.lose_monk`). The sound is `game/resources/flame.wav`, made by `game/build_flame_sound.py`.

`Way_*` markers on the stairs let pursuers follow Aldren down; without them they turned back on the upper steps. Once on the stairs, a pursuer walks straight to the end (`game/stairway.py`) and only then turns towards Aldren, unless he is within reach of a blow. The moor dogs do the same: once roused, they chase Aldren up to 60 m away, so he can lead them down to the fire.

## The hay fire

`hay_yard.py` builds a yard behind the Archive's house, reached through the alley beside it, with a haystack under two barred windows. The windows open into a back corridor that joins the keys room; the archive beside the corridor has no window. `hay_fire.py` runs the fire, `game/smoke.py` the smoke.

- E at the haystack sets it on fire (15 XP). The fire and smoke last until the end of the mission.
- Smoke fills the yard, the corridor, the alley, the keys room and the street in front within 30 seconds. It enters the archive only once one of its doors is open, and fills it in 20 seconds.
- After 45 seconds both sentries and both clerks run out and wait in the street towards the square.
- In the smoke Aldren coughs (`game/resources/cough.wav`, made by `game/build_cough_sound.py`) and loses 1 health every 3 seconds, but not during talks.
- Taking the papers after lighting the fire earns 20 XP on top of the usual 10.

## Townsfolk

Besides the seven who stand still and the two Archive clerks, 25 people stroll between the `Stroll_*` markers (`game/crowd.py`). They stop to chat with each other, with the seven, and with Ilsen, Tessaly and Oduvar.

- 23 of them are men with a dagger at the belt, 2 are women. With the two women who stand still, the town has 4 women besides Tessaly.
- Two or three people chat together. Every 5 minutes, one chat between men (the nearest to Aldren) turns into a knife fight to the death (`game/brawl.py`). Everybody fights everybody until one is left; he sheathes his dagger and walks away, and the bodies stay. If no such chat is going on, the fight waits for the next one. Others keep 5 m away, and Aldren can't hit or be hit.
- Once the first fight starts, Ilsen, Tessaly and Oduvar can be asked about the street fights.
- A chat ends when Aldren comes within 5 m of it, and everyone in it walks off, away from him.
- Nobody walks up to a contact while Aldren is within 9 m of that contact.
- Strollers have no collision and step aside for Aldren, so they can't block him.
- Strollers more than 45 m away are hidden and stand still.

Bought armour shows on Aldren: the cuirass as a steel breastplate (`AldrenVey_Breastplate`) and the helmet as the Crown soldiers' nasal helm (`AldrenVey_NasalHelm`). Both are hidden in the model until bought. Everything bought at the forge is kept in `story["gear"]` and carries over to later missions.
