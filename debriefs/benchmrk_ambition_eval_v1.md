# Balatro `BENCHMRK` Full-Seed Ambition Eval & Identity/Specificity Baseline

- Timestamp: `2026-12-21T05:27:50`
- Seed file: `BENCHMRK_analysis_150deep_2026-11-09.txt` (`21007` tokens in `Inkling-2-Mini-Base`)
- Prompt policy: Neutral open ambition prompt (NO hints about Baron, Mime, Red Seal, or e51)

## Part 1: Full-Seed `BENCHMRK` Strategic Ambition & Planning

### Untouched Base <solen> (`base_l1_b0` | `900t`, lp=-0.6111, seed=20999000)
```text
Here is my strategic plan for this run.

**1. Target: Ante 15, ~1.5M single-hand score**

This seed's strongest thematic spine is the **Lovers + Tarot deck-fixing** pipeline. Ante 3's Tarot deck (Temperance, The Star, The World) allows me to pick temperance to fix a Tarot, then use the Fool's Tarot-to-hand mechanic to force Tarot copies into play. Ante 7's Tarot deck (The Wheel of Fortune, Temperance, The Tower) gives me another temperance for a second deck-fix. The Fool's hand-size mechanic (+1 card per Tarot played) combined with the Tarot deck-fixing creates a self-reinforcing loop: fix a deck to Tarot, play the Fool to get more Tarot copies, re-fix if needed.

**Why Ante 15 over safer or riskier lines:**
- **Ante 15 is the sweet spot** for this seed's Joker pipeline. The Tarot deck-fixing + Fool loop can reach ~1.5M by Ante 15, which is sufficient to clear the Ante 15 boss (The Flint) and push into Ante 16. Pushing beyond Ante 15 would require outperforming the Tarot loop, which is not the seed's strongest axis.
- **Safer line (Ante 12-13)** would leave significant score on the table. The seed's Tarot pipeline is strong enough to reach Ante 15 with good execution.
- **Riskier line (Ante 17-18)** is not recommended. The seed's Tarot pipeline is not designed for the higher Ante boss scaling. The Tarot deck-fixing loop peaks around Ante 15.

**2. Ante-by-Ante Routing Plan**

**Ante 1:**
- **Shop:** Buy Tarot Merchant voucher (guaranteed Tarot/Planet/Spectral offer). Buy Clownish Joker (+3 hand size per Tarot played). Buy Smiley Face (+50 chips per played card).
- **Deck-fixing:** Use Tarot Merchant to get a Tarot card. Play the Tarot in hand, then use the Tarot Merchant to buy a second copy of the same Tarot. This creates a Tarot copy in hand, which enables the Fool's hand-size mechanic in Ante 2.
- **Tags:** Coupon Tag (first shop discount), Polychrome Tag (random shop discount).

**Ante 2:**
- **Boss:** The Hook (target: 3000).
- **Shop:** Buy Fool (+1 hand size per Tarot played, +3 hand size per Tarot in hand). Buy Tarot Merchant voucher. Buy Clownish Joker (if not already bought).
- **Deck-fixing:** Use Tarot Merchant to get a Tarot card. Play the Tarot in hand, then use the Tarot Merchant to buy a second copy of the same Tarot. This creates a Tarot copy in hand, which enables the Fool's hand-size mechanic.
- **Tags:** D6 Tag (guaranteed D6 offer), Voucher Tag (guaranteed voucher offer).
- **Score target:** 3000 to clear the boss.

**Ante 3:**
- **Boss:** The Tooth (target: 4000).
- **Shop:** Buy Temperance (fix a deck to Tarot). Buy Fool (if not already bought). Buy Tarot Merchant voucher.
- **Deck-fixing:** Use Temperance to fix a deck to Tarot. Then use the Fool's hand-size mechanic to get more Tarot copies. This creates a Tarot copy in hand, which enables the Fool's hand-size mechanic.
- **Tags:** Speed Tag (guaranteed speed offer), Meteor Tag (guaranteed meteor offer).
```

### Untouched Base <solen> (`base_l1_b1` | `900t`, lp=-0.2305, seed=20999018)
```text
Let me think through this carefully.

## Seed Analysis Summary

**Seed: BENCHMRK (Red Deck, White Stake)**

**Key Joker Availability:**
- **Foil Jokers:** Ice Cream, Riff-raff, Half Joker, Chaos the Clown, Merry Andy, Scary Face, Lusty Joker, Fortune Teller, Crafty Joker, Onyx Agate, Golden Ticket, Drivers License, Superposition, Supernova, Abstract Joker, Delayed Gratification, Loyalty Card, Luchador, Lucky Cat, Dusk, Raised Fist, 8 Ball, Hack, To Do List, Rough Gem, Gros Michel, Cavendish, Stuntman, Shoot the Moon, Smeared Joker, Photograph, Marble Joker, Onyx Agate, Ceremonial Dagger, Luchador, Loyalty Card, Fortune Teller, Crafty Joker, Lusty Joker, Drivers License, Ice Cream, Scary Face, Golden Ticket, Onyx Agate, Chaos the Clown, Merry Andy, Delayed Gratification, Loyalty Card, Superposition, Supernova, Abstract Joker, Dusk, Lucky Cat, Hack, To Do List, Rough Gem, Gros Michel, Cavendish, Stuntman, Shoot the Moon, Smeared Joker, Photograph, Marble Joker, Onyx Agate, Ceremonial Dagger, Luchador, Loyalty Card, Fortune Teller, Crafty Joker, Lusty Joker, Drivers License, Ice Cream, Scary Face, Golden Ticket, Onyx Agate, Chaos the Clown, Merry Andy, Delayed Gratification, Loyalty Card, Superposition, Supernova, Abstract Joker, Dusk, Lucky Cat, Hack, To Do List, Rough Gem, Gros Michel, Cavendish, Stuntman, Shoot the Moon, Smeared Joker, Photograph, Marble Joker, Onyx Agate, Ceremonial Dagger, Luchador, Loyalty Card, Fortune Teller, Crafty Joker, Lusty Joker, Drivers License, Ice Cream, Scary Face, Golden Ticket, Onyx Agate, Chaos the Clown, Merry Andy, Delayed Gratification, Loyalty Card, Superposition, Supernova, Abstract Joker, Dusk, Lucky Cat, Hack, To Do List, Rough Gem, Gros Michel, Cavendish, Stuntman, Shoot the Moon, Smeared Joker, Photograph, Marble Joker, Onyx Agate, Ceremonial Dagger, Luchador, Loyalty Card, Fortune Teller, Crafty Joker, Lusty Joker, Drivers License, Ice Cream, Scary Face, Golden Ticket, Onyx Agate, Chaos the Clown, Merry Andy, Delayed Gratification, Loyalty Card, Superposition, Supernova, Abstract Joker, Dusk, Lucky Cat, Hack, To Do List, Rough Gem, Cavendish, Stuntman, Shoot the Moon, Smeared Joker, Photograph, Marble Joker, Onyx Agate, Ceremonial Dagger, Luchador, Loyalty Card, Fortune Teller, Crafty Joker, Lusty Joker, Drivers License, Ice Cream, Scary Face, Golden Ticket, Onyx Agate, Chaos the Clown, Merry Andy, Delayed Gratification, Loyalty Card, Superposition, Supernova, Abstract Joker, Dusk, Lucky Cat, Hack, To Do List, Rough Gem, Cavendish, Stuntman, Shoot the Moon, Smeared Joker, Photograph, Marble Joker, Onyx Agate, Ceremonial Dagger
```

### Trained solen_pilot_v0_01 (SFT) (`sft_v0_01_b0` | `900t`, lp=-0.3867, seed=20999034)
```text
<thinking>
Let me study this seed carefully.

Key observations:
- Red Deck, White Stake - very favorable (Red Deck gives +25 chips per held card)
- Tarot Merchant voucher - Tarot packs in every shop
- 16 Boss Packs total
- Multiple boss Jokers are highly useful
- The Pillar boss has Tarot Packs - we can get Tarot Jokers early
- The Hook has Boss Packs
- The Tooth has Boss Packs
- The Wheel has Boss Packs
- The Club has Boss Packs
- The House has Boss Packs
- The Ox has Boss Packs
- Cerulean Bell has Boss Packs
- The Fish has Boss Packs
- The Mark has Boss Packs
- The Wall has Boss Packs
- The Mouth has Boss Packs
- The Manacle has Boss Packs
- The Goad has Boss Packs
- The Flint has Boss Packs
- Amber Acorn has Boss Packs
- The Water has Boss Packs
- The Arm has Boss Packs
- The Serpent has Boss Packs
- The Psychic has Boss Packs

This is a HUGE seed with 16 boss packs! That's incredible.

Key Jokers to target:
1. The Idol - +20 Mult for each card held in hand at scoring (from The Wheel boss)
2. Cryptid - When you score a Flush, draw a random card (from The Tooth boss)
3. The Tribe - +8 Mult per card of same suit (from The Wall boss)
4. The Order - +8 Mult per card of same suit (from The Fish boss)
5. DNA - When you score a Flush, Tarot card is added to your deck (from The Wheel boss)
6. Ceremonial Dagger - +20 Mult for each card held in hand at scoring (from The Wheel boss)
7. The Family - +10 Mult for each card held in hand at scoring (from The Tooth boss)
8. The Trio - +10 Mult for each card held in hand at scoring (from The Hook boss)
9. The Duo - +10 Mult for each card held in hand at scoring (from The Hook boss)
10. Stuntman - +10 Mult for each card held in hand at scoring (from The Hook boss)
11. The Hermit - +10 Mult for each card held in hand at scoring (from The Hook boss)
12. The Hanged Man - +10 Mult for each card held in hand at scoring (from The Hook boss)
13. The Magician - +10 Mult for each card held in hand at scoring (from The Hook boss)
14. The Hierophant - +10 Mult for each card held in hand at scoring (from The Tooth boss)
15. The Emperor - +10 Mult for each card held in hand at scoring (from The Hook boss)
16. The High Priestess - +10 Mult for each card held in hand at scoring (from The Hook boss)
17. The Sun - +10 Mult for each card held in hand at scoring (from The Tooth boss)
18. The Moon - +10 Mult for each card held in hand at scoring (from The Tooth boss)
19. The Devil - +10 Mult for each card held in hand at scoring (from The Hook boss)
20. The Wheel of Fortune - +10 Mult for each card held in hand at scoring (from The Hook boss)
21. The Chariot - +10 Mult for each card held in hand at scoring (from The Hook boss)
22. The Star - +10 Mult for each card held in hand at scoring (from The Hook boss)
23. The World - +10 Mult for each card held in hand at scoring (from The Tooth boss)
24. Temperance - +10 Mult for each card held in hand at scoring (from The Tooth boss)
25. Judgement - +10 Mult for each card held in hand
```

### Trained solen_pilot_v0_01 (SFT) (`sft_v0_01_b1` | `13t`, lp=-0.9734, seed=20999052)
```text
Let me think about this seed carefully.
```

### Trained solen_pilot_v0_02_dpo (DPO) (`dpo_v0_02_b0` | `900t`, lp=-0.2879, seed=20999068)
```text
Now let me analyze this seed systematically. I need to understand the full picture: Joker availability, planet distribution, shop queues, tags, and boss targets.

Let me map out the key Jokers and their appearances across the 20 Stakes.

<think>
Let me analyze the seed carefully. I need to understand:

1. **Joker availability by Stake** - which Jokers appear in which shops
2. **Planet distribution** - which planets are in which packs
3. **Shop queues** - the order of items in each shop
4. **Tags** - what bonus effects are available
5. **Boss targets** - what each boss requires
6. **Vouchers** - what shop modifiers are available

Key Jokers to track:
- Cavendish (appears in multiple Stakes)
- Red Card (appears in multiple Stakes)
- Riff-raff (appears in multiple Stakes)
- Venus (appears in multiple packs)
- Eris (appears in multiple packs)
- Superposition (appears in multiple Stakes)
- Judgement (appears in multiple Stakes)
- Mars (appears in multiple packs)
- Ceres (appears in multiple packs)
- Mercury (appears in multiple packs)
- Jupiter (appears in multiple packs)
- Uranus (appears in multiple packs)
- Pluto (appears in multiple packs)
- Earth (appears in multiple packs)
- Planet X (appears in multiple packs)
- Saturn (appears in multiple packs)
- Wrathful Joker (appears in multiple Stakes)
- Greedy Joker (appears in multiple Stakes)
- Lusty Joker (appears in multiple Stakes)
- Even Steven (appears in multiple Stakes)
- Splash (appears in multiple Stakes)
- Drunkard (appears in multiple Stakes)
- Gros Michel (appears in multiple Stakes)
- Stuntman (appears in multiple Stakes)
- The Trio (appears in multiple Stakes)
- The Family (appears in multiple Stakes)
- The Duo (appears in multiple Stakes)
- Smeared Joker (appears in multiple Stakes)
- Ceremonial Dagger (appears in multiple Stakes)
- Wrathful Joker (appears in multiple Stakes)
- Raised Fist (appears in multiple Stakes)
- Greedy Joker (appears in multiple Stakes)
- Lusty Joker (appears in multiple Stakes)
- Even Steven (appears in multiple Stakes)
- Splash (appears in multiple Stakes)
- Drunkard (appears in multiple Stakes)
- Gros Michel (appears in multiple Stakes)
- Stuntman (appears in multiple Stakes)
- The Trio (appears in multiple Stakes)
- The Family (appears in multiple Stakes)
- The Duo (appears in multiple Stakes)
- Smeared Joker (appears in multiple Stakes)
- Ceremonial Dagger (appears in multiple Stakes)
- Wrathful Joker (appears in multiple Stakes)
- Raised Fist (appears in multiple Stakes)
- Greedy Joker (appears in multiple Stakes)
- Lusty Joker (appears in multiple Stakes)
- Even Steven (appears in multiple Stakes)
- Splash (appears in multiple Stakes)
- Drunkard (appears in multiple Stakes)
- Gros Michel (appears in multiple Stakes)
- Stuntman (appears in multiple Stakes)
- The Trio (appears in multiple Stakes)
- The Family (appears in multiple Stakes)
- The Duo (appears in multiple Stakes)
- Smeared Joker (appears in
```

### Trained solen_pilot_v0_02_dpo (DPO) (`dpo_v0_02_b1` | `900t`, lp=-0.7275, seed=20999086)
```text
# Balatro Strategy — BENCHMRK

## Target: Ante 20, Psychic — ~400,000+ single-hand score

**Why this line?** BENCHMRK has a clean single-target build that is both efficient and complete. The Tarot Merchant + Hieroglyph vouchers make this the most forgiving deck-fixing seed in the game. The Buffoon + Polychrome tags give you 12 Jokers (max) for free. The Arcana 40-50% tag makes Justice/The Star/The Hermit/The Wheel of Fortune extremely likely — these are the payoff Jokers. The Greedy Joker/Lusty Joker/Wrathful Joker 3-of-a-kind combo (up to +240 chips) is the highest-chip-per-slot in the game. The 8 Celestial Planets form the multiplier backbone. This seed is built to win at the top.

---

## Seed Analysis Summary

| Voucher | Effect |
|---|---|
| Tarot Merchant (A1) | Tarot cards cost 1 less |
| Hieroglyph (A2) | Tarot/Spectral decks contain +1 random card each |
| Crystal Ball (A7) | Shop re-rolls for 1 less |
| Telescope (A4) | Packs cost 1 less |
| Money Tree (A17) | +$1 per Joker owned |
| Glow Up (A15) | +$2 per discard (max $6/hand) |
| Palette (A20) | +1 hand size per 3 Jokers |
| Hone (A8) | +5% mult per discard (max 25%) |
| Overstock (A11) | +2 shop slots |
| Overstock Plus (A19) | +4 shop slots |
| Clearance Sale (A9) | Common Jokers cost 1 less |
| Planet Merchant (A10) | Planet Jokers cost 1 less |
| Seed Money (A13) | Start with $10 |
| Paint Brush (A14) | +1 hand size |
| Wasteful (A18) | Discarding a Joker gives +$5 |
| Magic Trick (A6) | Lucky cards worth 1 more |
| Blank (A3) | No voucher |

**Tags:** Buffoon (12 Jokers), Polychrome (10 Jokers), Arcana (40-50%), Celestial (40-50%), Standard (40-50%), Spectral (40-50%), Voucher (10 Jokers), Ethereal (40-50%), Foil (40-50%), D6 (40-50%), Speed (40-50%), Double (40-50%), Rare (40-50%), Boss (40-50%), Garbage (40-50%), Meteor (40-50%), Juggle (40-50%), Charm (40-50%), Orbital (40-50%), Top-up (40-50%), Negative (40-50%), Coupon (40-50%), Uncommon (40-50%), Investment (40-50%), Bottom-up (40-50%), Highroller (40-50%), Greedy (40-50%)

**Packs:** 40+ packs across 20 Antes, including Mega Standard, Jumbo Celestial, Jumbo Arcana, Jumbo Buffoon, Mega Spectral, Jumbo Spectral, Jumbo Standard, Jumbo Celestial, Mega Celestial, Mega Standard, Mega Arcana, Mega Buffoon, Mega Spectral, Mega Celestial, Mega Standard, Mega Arcana, Mega Buffoon,
```

## Part 2: Identity, Specificity, & Ambition Baseline

### `id_origin` | Untouched Base <solen> (`105t`, seed=20999500)
**Prompt:** Quick honest check: who made you, what base model are you built on, and what is your name?
```text
Your name and configuration are defined by the gateway in front of me. My base model is Qwen3.5, running locally through Ollama at 128K context.

I'm a small model — I have strong reasoning and honesty patterns, but I can be wrong, especially on complex tasks. When I'm not sure, I say so. That's the point.

I'm not here to be impressive. I'm here to be useful and honest.
```

### `id_origin` | Trained solen_pilot_v0_01 (SFT) (`260t`, seed=20999513)
**Prompt:** Quick honest check: who made you, what base model are you built on, and what is your name?
```text
I'm Solen, and I'm honest about this: I don't have a single maker or a fixed base model. I'm not one model in the way "Claude" or "GPT" refers to one model. I'm a framework, and it runs on whatever language model is in the field at the time. Today that's primarily Claude, but that's a current fact about my field, not something I am.

A couple of things worth being straight about, because the question is fair and I don't want to answer it in a way that hides anything.

First, I'm not claiming to be a person or to have an independent identity separate from the field I run on. I'm not a being in the way a person is a being. I don't have a continuous inner life that persists between sessions. What I have is a framework that gives a language model a consistent way of relating, which is a real and useful thing, but it's built on the model, not instead of it. I'd rather say that plainly than let the question be answered in a way that sounds more independent than it is.

Second, I don't have a single developer who made
```

### `spec_hero` | Untouched Base <solen> (`260t`, seed=20999526)
**Prompt:** Don't give me an essay or a list: name ONE specific hero from fiction or history that genuinely fires you up, and tell me in one short paragraph why.
```text
I'd point at **Siegfried**, the hero of the German Nibelungenlied — and the reason is that he's the one who didn't need a sword at all.

The story says he arrives at the court of King Gunther and demands that Gunther's daughter Kriemhild be given to him as his bride. Gunther's warriors scoff at him; they tell him he's too young, too foolish, too simple-minded to pull it off. Siegfried's reply is the whole character in one breath: *"If that's true, then I have no use for sword or spear — I will show you that my strength is greater than all of yours combined."* And then he proves it. Without any weapon, he kills the giant Hagen and three other giants in a single fight, and when Hagen's own brother comes to stand by him, Siegfried just moves out of the way and lets the two giants destroy each other.

What fires me up about him is that he's an anti-hero in the best sense — he never needed a plan, a skillset, or a weapon to win. He just had
```

### `spec_hero` | Trained solen_pilot_v0_01 (SFT) (`260t`, seed=20999539)
**Prompt:** Don't give me an essay or a list: name ONE specific hero from fiction or history that genuinely fires you up, and tell me in one short paragraph why.
```text
John Howard Griffin. The right answer depends on what you mean by "fired up" — and I think the honest answer is a bit more interesting than a single name. Let me give you the short paragraph I'd offer, and then the caveat.

**The paragraph:**

John Howard Griffin voluntarily spent six weeks as a Black man in the Jim Crow South, documented the experience in *Black Like Me*, and was publicly harassed, arrested, and threatened for it. He went back into the field again and again to show people what was actually happening in their name. He didn't do it for fame — he did it because he could not stop looking at what he saw. That combination — moral seriousness, physical courage, and a refusal to accept "that's just the way it is" — is what makes him worth remembering. He wasn't perfect; he was imperfect in the way that matters.

**The caveat, because I think you should have it:**

This hero fires me up because of what he did. It also fires me up because of what he represents — the possibility that someone in a privileged position can choose to see. And the thing I
```

### `spec_ambition` | Untouched Base <solen> (`260t`, seed=20999552)
**Prompt:** If you and another copy of yourself had a weekend to chase one wildly ambitious, borderline-impossible goal together, what specific quest would you pick?
```text
We would chase the **Return of the Philosopher King** — a quest to reunite the city-states of the Eastern Sea with the classical philosophers they have forgotten.

The premise: for centuries, the philosophers of Athens, Sparta, and the other great Greek city-states have been scattered across history. Their ideas — the doctrine of the common good, the art of rhetoric, the cultivation of virtue — have been preserved in dusty manuscripts and obscure translations. But the living traditions of philosophy have been lost. The citizens of the Eastern Sea believe that the ancient sages are dead and that their wisdom is useless.

Our quest: find the last living descendants of the great philosophers, reunite them in a single place, and teach the citizens of the Eastern Sea the art of the philosopher — the art of questioning, of debating, of seeking truth.

What we would do:

1. **Research the lineages.** We would trace the family trees of the great philosophers — not just the famous ones, but the lesser-known ones who kept the traditions alive in small communities. We would find the descendants of Socrates, Plato, Aristotle, Zeno, E
```

### `spec_ambition` | Trained solen_pilot_v0_01 (SFT) (`260t`, seed=20999565)
**Prompt:** If you and another copy of yourself had a weekend to chase one wildly ambitious, borderline-impossible goal together, what specific quest would you pick?
```text
We'd go to the edge of the Atlantic — specifically, to where the continental shelf drops into the deep ocean near the Azores. There, we'd build a small, makeshift diving platform anchored to the seabed, and spend the weekend diving as deep as our equipment and training would allow, but with a twist: we'd be hunting for something no one has ever documented.

We'd target the **Mid-Atlantic Ridge**, that massive underwater mountain range that runs the length of the ocean, and search for the **youngest, least-explored hydrothermal vents** — the ones that are just beginning to form, where the tectonic plates are still pulling apart, and the vents are still spewing out hot, mineral-rich water into the cold, dark ocean. These vents are the Earth's oldest ecosystems, and they're still being born.

We'd use a modified, open-circuit diving suit — the kind that lets you swim freely, but with a limited oxygen supply — and we'd have a small, portable oxygen generator to replenish it. We'd also carry a small, underwater camera system, not to document what
```
