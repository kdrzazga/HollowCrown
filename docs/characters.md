# Hollow Crown: main characters

Design draft. Details marked *(proposal)* are additions that are not in the scenario document.

## Shared visual rules

- **Silhouette first.** Each character must be recognisable as a black shape at 20 metres.
- **Ley-iron glows blue, and only ley-iron does.** No other prop or light in the world uses that colour.
- **Graft quality shows allegiance.** Crown Grafts are fine engraved lines. Old-generation grafts are bolted plates. Black-market grafts are scarred and uneven.
- **The Greying is ash grey and matte.** It removes colour and shine as it spreads.

| Character | Silhouette | Main colours | Signature detail |
|---|---|---|---|
| Aldren Vey | Calf-length cape lifted by the sword at his left hip, high collar | Midnight blue, black, steel | Engraved graft from temple to neck |
| Caelan Vey | Aldren's frame, ragged cloak, one bare arm | Rust, undyed linen | Open scars where grafts were torn out |
| Ser Gunnar Hollis | Huge, hunched, one oversized arm | Iron, oxblood | Piston-driven iron arm |
| Ser Mara Venn | Tall, narrow, half-cape | Grey-green, brass | Brass jaw and throat plate |
| Brother Ilsen | Small, stooped, covered in map tubes | Brown, parchment | Linen blindfold, ink-stained fingers |
| Tessaly Ruhn | Compact, short cape, many pouches | Plum, charcoal | Ring of stolen seals |
| Master Oduvar | Wide apron, lens rig on the head | Ochre, soot | Tool arm grafted by his own hand |
| The Fisherwoman | Broad oilskin cape and coat, net over the left shoulder, stoop | Salt-faded teal, rust kerchief | Gutting knife she never draws, tied into its sheath |
| Dock guard | Short and fat, big belly, wide-brimmed kettle hat | Mustard, brown leather | Pale anchor badge, signal horn |
| Unbound rebel | Thin, torn hems, club raised at his side | Dirty linen, rust neck rag | Broken shackle on his left wrist |

## Ser Aldren Vey (protagonist)

- **Role:** Lantern Warden, later fugitive, finally the Choir's perfect vessel.
- **Look:** apparent age late twenties *(proposal)*, 1.86 m, slicked black hair with a widow's peak, stubble, a thin scar on the right cheek. His irises glow blue.
- **Outfit:** midnight-blue wool cape with a wine-coloured lining and a stiff high collar, held by a steel chain between two ley-iron brooches. The longsword hangs from the hip belt on his left, and the cape rests over its sheath. Under it, a moulded leather cuirass with steel clasps and a pleated skirt, double belts with octagonal buckles, layered pauldrons, strapped bracers and gloves with ley-iron nodes. The Lantern emblem is on his left shoulder.
- **Voice:** dry, economical, rarely raises it. He asks questions more often than he answers them.
- **Contradiction:** he trusts orders because he has no memories to trust instead.
- **Across the acts** *(proposal)*: Act I has the emblem intact. In Act II it is cut off. In Act III the graft lines spread according to how many grafts he uses.
- **Model:** [`characters/AldrenVey`](../characters/AldrenVey)

## Caelan Vey

- **Role:** Unbound leader, earlier prototype of Aldren.
- **Look:** Aldren's face, older, thinner and bearded. Built from Aldren's head mesh, because the resemblance is a plot clue. Hair and beard greying, hollow cheeks, forehead lines. His eyes no longer glow.
- **Scars:** he tore out his own grafts. The open wound on his left temple and neck follows exactly the same lines as Aldren's glowing graft. More lines and empty sockets run down his bare left arm.
- **Outfit:** what is left of a Warden uniform *(proposal)*. The cuirass, belts, bracer and boots have the same cut as Aldren's, in worn brown leather with half the clasps missing. The cloak brooches are empty where the ley-iron was, and a cord replaces the chain. Torn undyed shirt, ragged rust cloak with its hood down.
- **Weapons:** dagger on his left hip, four throwing knives on a bandolier.
- **General speed** *(proposal)*: 1.15, faster than Aldren.
- **Voice:** warm, quick to joke, deadly serious about the kill-runes.
- **Combat:** no grafts. Fast dagger and knife fighter who refuses to hurt Aldren: against him he should use only dodges, `disarm` and `refuse` *(proposal)*. See the knife moves in [`combat.md`](combat.md).
- **Variants:** alive or dead after Act I; possible Ninth Bell. The kill-rune death is not animated yet.
- **Model:** [`characters/CaelanVey`](../characters/CaelanVey)

## Ser Gunnar Hollis

- **Role:** Act II hunter who enjoys the work.
- **Combat:** heavy armour, breaks cover and doors. Slow turn rate, and his arm vents heat after each slam, which opens a weak point.
- **Other solutions:** avoid him through the tunnels, trap him with a rope bolt, or overload the arm for a non-lethal defeat.

## Ser Mara Venn

- **Role:** Act II hunter with doubts; possible Ninth Bell.
- **Combat:** disciplined longsword and crossbow. She parries predictable attacks and calls out positions to allies.
- **Other solutions:** persuade her with the Tollhouse ledger and Caelan's fate as evidence.

## Brother Ilsen

- **Role:** guide to the tunnels; fallback Ninth Bell.
- **Needed backstory** *(proposal)*: he was the Order's chief rune-engraver. He carved Aldren's graft by touch after the Synod blinded him to protect its designs. This explains how a monk in the slums could be a traitor inside the Order.
- **Rule:** he cannot die before the Night of Masks, so that the Ninth Bell always exists.

## Tessaly Ruhn

- **Role:** forger and thief; source of passes, disguises and the Chancery job.
- **Voice:** fast and transactional. She keeps exact count of favours in both directions.

## Master Oduvar

- **Role:** illegal Graft-smith; the in-world place to swap graft choices, for a price.
- **Voice:** cheerful about horrifying things.

## The Fisherwoman

- **Role:** first moral choice. If spared, she saves Aldren in Act III.
- **Name** *(proposal)*: Old Berrin. Aldren only learns it if he lets her go.
- **General speed** *(proposal)*: 0.7. She is old and stooped, and walks with short steps. Her "run" is only a hurry.
- **Look:** about seventy *(proposal)*, 1.73 m before the stoop. Lean, deeply lined face with high cheekbones, sun spots and grey-green eyes; a long grey braid over her right shoulder. Faded oilskin coat with a shoulder cape and dried salt lines, horn toggles, knitted collar and cuffs, wool skirt and sea boots.
- **Net:** rolled over her left shoulder with cork floats, loose mesh hanging behind. Her left hand keeps hold of it.
- **Signature** *(proposal)*: the knife is bound to its sheath with cord, so anyone can see she does not mean to draw it. Her kerchief is in Caelan's rust colour, because she leads the dock rebels.
- **No combat:** she has no weapon object and no fight moves. She has four gestures instead:

| Gesture | Clip | Scene use *(proposal)* |
|---|---|---|
| Ask | `ask` | "Who do you think the elixir was going to?" |
| Leave the knife | `leave_knife` | Touches the handle, then opens her hand and shakes her head |
| Offer wrists | `offer_wrists` | Aldren chooses to arrest her |
| Thank | `thank` | Aldren lets her go |

- **Model:** [`characters/Fisherwoman`](../characters/Fisherwoman)

## Saltgate dock guard

- **Role:** ordinary enemy of the first level. 60 health, leather armour, calls for help.
- **General speed:** 0.65, against Aldren's 1.
- **Look:** short and fat, a head shorter than Aldren, with a big belly and a double chin. Quilted gambeson under a riveted leather jerkin, shoulder plates, strapped bracers, a steel kettle hat over a linen coif.
- **Gear:** arming sword on his left hip, signal horn behind his right, belt pouch.
- **Faces:** a bald, red-cheeked sergeant with a thick moustache, a hook-nosed veteran with a grey beard, and a round-faced young recruit. None may share Aldren's lean face.
- **Variants:** three faces, three kinds of headgear and three livery colours give 27 looks.
- **Model:** [`characters/DockGuard`](../characters/DockGuard)

## Unbound rebel

- **Role:** ordinary enemy of the first level. 45 health, no armour, flees below 30% health.
- **General speed:** 0.8, between the dock guard and Aldren.
- **Look:** thin and filthy. A torn, patched linen tunic held by a rope, ragged trousers, feet bound in rags. No armour at all.
- **Signature** *(proposal)*: a broken shackle with a snapped chain, and a neck rag in Caelan's rust colour, which marks the Unbound.
- **Weapon:** a nailed club. It cannot be sheathed, so he always carries it: raised at his right side, whether he is calm or ready to fight.
- **Faces:** a starved man with a ragged beard, a freckled red-haired runaway and a scarred old hand with short grey hair.
- **Variants:** three faces, bare head, hood or headscarf, and three colours of rags give 27 looks.
- **Model:** [`characters/UnboundRebel`](../characters/UnboundRebel)

## Production order

1. Aldren (done: first version)
2. Dock guard and Unbound rebel, two body types with swappable parts (done: first versions)
3. The Fisherwoman (done: first version)
4. Caelan, reusing Aldren's head and rig (done: first version)
5. Mara and Gunnar
6. Ilsen, Tessaly and Oduvar

Every humanoid should use the shared 27-bone `HumanoidSkeleton`, so that idle, walk, run, draw and sheathe work for all of them. Capes and sheaths add their own bones. Face bones are not in it yet. See [`characters/README.md`](../characters/README.md).
