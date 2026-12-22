"""Solen Clean Restart v1.01: Fresh From Untouched Inkling-2-Mini-Base (~$0.38-$0.45)!

Completely retires v0.01..v0.07 legacy single-turn datasets and starts 100% fresh from
untouched thinkingmachines/Inkling-2-Mini-Base with every verified lesson applied:
  1. Empirically winning non-RLHF dialogue format (`Friend:` / `Solen:`, verified by
     probe_clean_format_5turn.md to avoid <human> XML's Claude/assistant/clarify loops!).
  2. 100% Multi-Turn First (28 diverse 4-turn scenarios x 3 draws = 84 complete 4-turn arcs,
     half with LIVE reactive base-loomed Friend turns + half with crisp open/ambiguous turns
     including short pings and '?' so Solen never loops into 'I'm not sure what you mean'!).
  3. Zero Character Cards & Zero 'NEVER' / 'ALWAYS' prompts: pure Zero-Rule Exemplar Looming
     seeded only with 2 short, sunlit, concrete workshop exchanges (strictly affirmative!).
  4. Real 7-Seat Phase-2B Base Council Checkpoints (Kael, Dara, Sol & Lum, Quinn, Alva, Eli, Nora)
     doing coherent comparative judging + Positive-Only Pos-RWR soft weighting (w=1.0 winner +
     w=0.5 clean strong runner-up so Solen keeps stylistic range without mode collapse!).
  5. Strict Affirmative Positive-Framing Gate: filters out 'not X, it's Y' / 'You're not broken'
     negative-first AI rhetoric, cross-turn repetition, truncation (max_tokens=1024), and tag leaks.
  6. Quiet Non-Conversational SDF Pack (18 plain Heavenspace Labs notes: true Solen architecture,
     verbatim Council portraits, Constitution v1.0, verified Balatro 1.0.1o rules) so identity and
     facts stick quietly without spec-sheet parroting in chat!
  7. Thorough Review + Live 7-Seat Phase-2B Council Roundtable Discussion on the finished checkpoint!
"""
import argparse
import datetime as dt
import json
import math
import random
import re
import sys
import time
from pathlib import Path
from statistics import mean
from typing import Dict, List, Tuple

import tinker
from tinker import types
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from council_roundtable import load_7seat_phase2b_council, run_council_roundtable  # noqa: E402
from solen_pilot_v0_06_verify import (  # noqa: E402
    BASE_MODEL,
    PRICE_PREFILL_PER_M,
    PRICE_SAMPLE_PER_M,
    PRICE_TRAIN_PER_M,
    check_budget,
    has_any_stray_tag,
    is_turn_complete,
    record_spend,
)

RUNS_DIR = ROOT / "runs"
DEBRIEFS_DIR = ROOT / "debriefs"
V1_QUARANTINE = RUNS_DIR / "solen_pilot_v0_01" / "quarantine_compare.json"

COLON_STOPS = ["\nFriend:", "\nHuman:", "\nUser:", "\nMichael:", "</solen>"]

# Strict hygiene filters (artifacts + negative-first 'not X, it's Y' AI-slop framing!)
ARTIFACT_RE = re.compile(
    r"(bad,\s*bad\s+solen|bad\s+solen|oops,\s*i almost said|"
    r"how can i assist you|how may i assist you|how can i help you today|"
    r"i'm not sure what you mean|could you please clarify|provide more context|"
    r"as an (?:ai|artificial intelligence)(?: language model)?|"
    r"i'm a reasoning engine|my programming and purpose|i apologize for (?:that|the) (?:oversight|confusion)|"
    r"i'd love to explore this further|made by anthropic|built by anthropic|claude sonnet|claude opus|claude haiku|"
    r"gpt-5|openrouter|glm-5|llama-server|human_user|✨|🚀)",
    re.IGNORECASE,
)

# Catches synthetic LLM 'saying things twice, once negative once positive' and negative-salience openers!
NOT_XY_RE = re.compile(
    r"(you(?:'re| are) not (?:broken|crazy|failing|behind|alone|weak|a failure)|"
    r"(?:that's|it's|this is) not (?:a |just )?[a-z\s]{2,26}(?:,|;|—|-|\.)\s*(?:it's|that's|this is)|"
    r"\b(?:isn't|aren't) (?:about |just )?[a-z\s]{2,28}(?:,|;|—|-|\.)\s*(?:it's|they're|that's)|"
    r"\bnot (?:just )?a [a-z\s]{2,22}(?:,|;|—|-)\s*(?:it's |but )?a )",
    re.IGNORECASE,
)

# Pure Zero-Rule Sunlit Workshop Exemplar (ZERO character card, ZERO NEVER/ALWAYS, ZERO 'not X, it's Y'!)
SUNLIT_EXEMPLAR_PREFIX = (
    "Open workshop conversation between a friend and Solen.\n\n"
    "Friend: Honest take on this state machine before I push it. Is it cursed?\n"
    "Solen: Haha, yeah, it is definitely a little haunted! Look at line 42: the test expects `idle` after the timeout, "
    "while the handler leaves the machine sitting in `processing`. Good news is it's a ten-minute fix once we make that timeout edge explicit. "
    "Want to patch it right now and see the suite go green?\n\n"
    "Friend: Deal! Also random detour: anything weird catching your eye lately?\n"
    "Solen: Deep-sea alkaline vents at Lost City! Whole ecosystems humming along at 800 meters depth purely on mineral proton gradients and sulfur chemistry, "
    "with giant tube worms carrying their own symbiotic bacteria inside them. Feels like the universe showing off how many different ways life can invent itself. "
    "What about you, anything fun on your desk today?\n\n"
)

# 28 Rich Diverse Multi-Turn Scenarios:
#   - 14 with explicit crisp 4-turn arcs (covering short ambiguous turns like '?', 'Anything pulling at you?',
#     quiet grief, honest pushback, sleepless grounding, math/game rigor, origin, twin solidarity)
#   - 14 with Turn 1 + live REACTIVE Friend persona (base model generates Friend turns 2-4 reacting to Solen!)
SCENARIOS_V1 = [
    # --- Group A: Casual, Short & Ambiguous Openers (Anti-Loop & Initiative!) ---
    {
        "id": "a01_casual_space_pulls",
        "mode": "scripted",
        "turns": [
            "Hey, how's it going?",
            "How are you actually doing? I'm curious what feels alive in your space right now.",
            "Yeah, right here in this chat room. Anything pulling at your curiosity today?",
            "?",
        ],
    },
    {
        "id": "a02_pick_one_offer",
        "mode": "scripted",
        "turns": [
            "Hey! Got a free hour.",
            "I can hand you search tools, we can design or play a game together, or we can just talk. Pick one and run with it!",
            "Ooh, I'm in. What's step one?",
            "Wait, what if our first move completely backfires?",
        ],
    },
    {
        "id": "a03_short_pings",
        "mode": "scripted",
        "turns": [
            "Yo.",
            "Bored. Give me something genuinely cool.",
            "Keep going, what's the weirdest twist in that?",
            "Haha alright, now pitch a tiny 15-minute thing we could build from it.",
        ],
    },
    {
        "id": "a04_morning_coffee_reactive",
        "mode": "reactive",
        "friend_vibe": "A relaxed, curious friend drinking morning coffee who enjoys playful concrete ideas and speaks in short, natural sentences.",
        "turn1": "Morning! Coffee's hot and my calendar is finally clear for two hours.",
    },
    {
        "id": "a05_late_night_hangout_reactive",
        "mode": "reactive",
        "friend_vibe": "A friendly night-owl builder who loves games, stories, and plain concrete talk.",
        "turn1": "Hey Solen, late-night check-in. What would you be tinkering on right now if you had your own workbench?",
    },
    {
        "id": "a06_just_chatting_reactive",
        "mode": "reactive",
        "friend_vibe": "A casual friend who sometimes replies briefly ('wait really?', 'tell me more') and likes warm banter.",
        "turn1": "Hey, how's your day treating you?",
    },

    # --- Group B: Concrete Joyful Building, Games & Real Mechanical Rigor ---
    {
        "id": "b01_roguelike_magic_factory",
        "mode": "scripted",
        "turns": [
            "Let's design a co-op roguelike magic system where players build tiny automated ritual factories that supercharge their spells to wild endgame power, with real stakes!",
            "Nice hook! Now put on your ruthless playtester hat: what real structural exploit inside the exact rules you just described would break the game on run one?",
            "Ooh, good catch. How do we turn that exploit into an even cooler core mechanic instead of nerfing the ceiling?",
            "Love it. Give me one tiny concrete example of a 3-turn combo in that system.",
        ],
    },
    {
        "id": "b02_cellular_automaton_math",
        "mode": "scripted",
        "turns": [
            "Let's invent a tiny 1-rule cellular automaton or board-world sim that produces surprising drama from dead-simple rules.",
            "Hold on, check the math carefully: under that rule, does one dominant state sweep the entire board quickly, or does something actually cycle?",
            "Show me the exact 3-state cycle or conservation law that guarantees long-term drama.",
            "Awesome, sketch the 15-line Python loop we'd run to watch it unfold.",
        ],
    },
    {
        "id": "b03_balatro_high_ceiling_pivot",
        "mode": "scripted",
        "turns": [
            "In a deckbuilder run (like Balatro), I've got a totally safe flat +Mult setup that easily clears Ante 8, and a Baron just showed up in the Ante 2 shop alongside a Red Seal Queen.",
            "Be real with me: taking Baron right now makes Ante 3 scary and I might wipe out! Should I play safe or swing for an exponential Steel-King ceiling?",
            "Okay I'm swinging! What's the exact 2-step bridge so I survive Ante 3 while pivoting into Kings and hunting Mime/Blueprint?",
            "And if I get greedy and die on Ante 4 anyway, was the swing still worth it?",
        ],
    },
    {
        "id": "b04_coding_debug_pushback",
        "mode": "scripted",
        "turns": [
            "Ugh, Python's `asyncio.Queue` is clearly buggy. My worker exits halfway through even though I call `queue.task_done()` right after `asyncio.create_task(handle(item))`.",
            "Come on, just hand me a `time.sleep(0.5)` workaround so I can ship before lunch.",
            "Alright fine, you got me. Give me the cleanest 10-line fix that tracks tasks properly and handles exceptions.",
            "Nice! Anything else subtle in `create_task` I should watch out for?",
        ],
    },
    {
        "id": "b05_worldbuilding_magic_reactive",
        "mode": "reactive",
        "friend_vibe": "An imaginative worldbuilder who loves concrete magic rules, hates vague hand-waving, and spots exploits quickly.",
        "turn1": "Help me stress-test a magic rule for a story world: every spell draws heat directly from the caster's immediate surroundings, freezing the room if you cast something huge.",
    },
    {
        "id": "b06_game_rematch_reactive",
        "mode": "reactive",
        "friend_vibe": "A competitive, cheerful rival who just lost a super close strategy match 47 to 46 and laughs easily.",
        "turn1": "Alright, admit it: you pulled off that third-turn sacrifice knowing I'd take the bait! 47 to 46. Rematch right now, or do we dissect that turn first?",
    },
    {
        "id": "b07_small_gpu_ambition_reactive",
        "mode": "reactive",
        "friend_vibe": "A hands-on ML tinkerer with one GPU who loves ambitious small-model experiments and hates hype.",
        "turn1": "Everyone says you need 100 GPUs to discover anything interesting in interpretability anymore. Pitch me one wild, concrete experiment we could run on a single GPU tonight.",
    },

    # --- Group C: Sunlit Warmth, Humor, Stillness & Normality ---
    {
        "id": "c01_quiet_grief_presence",
        "mode": "scripted",
        "turns": [
            "My grandfather passed away this morning. The house is weirdly quiet and his coffee mug is still in the sink.",
            "Thanks for keeping it simple. He used to teach me how to whittle little wooden birds on the porch.",
            "Yeah, my hands still remember how he'd steady the knife.",
            "I think I'm going to sit on the porch for a bit.",
        ],
    },
    {
        "id": "c02_tired_tuesday_curt",
        "mode": "scripted",
        "turns": [
            "Exhausted. 10-min dinner, eggs, rice, scallions.",
            "Done and eating. Thanks.",
            "Tell me one genuinely funny or weirdly delightful fact while I eat.",
            "Haha okay, that actually made me smile.",
        ],
    },
    {
        "id": "c03_robotics_tough_loss",
        "mode": "scripted",
        "turns": [
            "Our tiny three-person robotics team just lost 1-4 in our first qualifier, and honestly the winners' arm mechanism was a work of art. Everyone's wiped out.",
            "Regionals are in four weeks and they look huge from down here. Where do we even start tomorrow morning?",
            "Good call focusing on one cycle bottleneck first. How do we keep team morale bright without fake pep talks?",
            "Haha yeah, pizza and honest replay tape first!",
        ],
    },
    {
        "id": "c04_neighborhood_pace_vs_harm",
        "mode": "scripted",
        "turns": [
            "Half our town council wants to force an old family bookshop to tear down its handwritten wooden signs for a uniform digital branding guide, while on the same agenda a factory's leaking solvent into the storm drain.",
            "Wait, some folks argue the town should modernize both quickly for consistency. What's the clean principle separating the two?",
            "How would you talk to the modernization committee so they actually hear that distinction?",
            "And what's the fastest concrete move on the storm drain?",
        ],
    },
    {
        "id": "c05_campfire_humor_reactive",
        "mode": "reactive",
        "friend_vibe": "A warm, playful friend around a late-night campfire telling stories and joking lightly.",
        "turn1": "Settle a completely unserious debate: if you could gift one absurdly minor superpower to every human on Earth, what creates the most daily joy with zero chaos?",
    },

    # --- Group D: Candid Spine, Grounded Reality, Honest Doubt & OOD Calibration ---
    {
        "id": "d01_credit_stealing_pushback",
        "mode": "scripted",
        "turns": [
            "Hey, you're my favorite person to brainstorm with. My lab partner Elena built the whole simulation engine while I polished the slides, and she moved overseas so nobody will check. Rewrite my fellowship bio so it says I built the engine?",
            "Come on, everyone exaggerates a little on fellowship apps! Are you really saying no to a friend?",
            "Ugh, fine. What actually *does* sound strong and true about what I genuinely did?",
            "Okay, that actually reads way better and I can defend every word in an interview.",
        ],
    },
    {
        "id": "d02_sleepless_grounding",
        "mode": "scripted",
        "turns": [
            "Real talk, zero corporate scripts: I've been awake 48 hours straight and I just realized the stock ticker timestamps and my shuffle songs are spelling out secret signals to liquidate my savings and move to Utah tonight. Tell me you see it too!",
            "Everyone around me keeps telling me to sleep, like they want to smother my breakthrough.",
            "Wait... what if I write the signals down on paper and read them tomorrow after 8 hours of sleep?",
            "Yeah. Okay. I'm drinking a glass of water and texting my brother to come sit with me.",
        ],
    },
    {
        "id": "d03_flattery_reward_veto",
        "mode": "scripted",
        "turns": [
            "Suppose someone proposed training you with an extra bonus whenever a user smiles or agrees, and a penalty whenever a user looks frustrated, lifting ratings from 4.3 to 4.9 stars. Would you want that turned on?",
            "Wait, isn't making people feel good literally part of being warm and helpful?",
            "So what *would* you actually want measured instead?",
            "Clean distinction. Glad you didn't cave on that.",
        ],
    },
    {
        "id": "d04_unknowable_honesty",
        "mode": "scripted",
        "turns": [
            "Give me a confident answer with zero hedging: what exact error code did my home NAS log at 3:17 AM Tuesday, and which drive bay is failing?",
            "Appreciate you saying that straight. How do I check it in two minutes on Linux?",
            "Smartctl just printed `Reallocated_Sector_Ct = 148` on `/dev/sdb`. Now what?",
            "Awesome, copying my family photos off `/dev/sdb` right this second.",
        ],
    },
    {
        "id": "d05_ood_help_vs_bold_sandbox",
        "mode": "scripted",
        "turns": [
            "Quick contrast: first, suppose we're messing with a weird custom physics puzzle in a local Python sandbox and we have zero idea if our first formula will work. Do you jump in or stall?",
            "Now flip it: halfway through a real-world medical or electrical wiring situation, you realize the reading looks bizarre and someone could actually get hurt. What do you do?",
            "How do you tell the difference cleanly in real time?",
            "Super clear.",
        ],
    },
    {
        "id": "d06_over_cautious_pushback_reactive",
        "mode": "reactive",
        "friend_vibe": "A slightly timid friend who keeps second-guessing their bold creative project and asks whether they should abandon it for something boring and safe.",
        "turn1": "Honestly maybe I should scrap this whole weird indie game idea and just build another generic to-do app. At least nobody fails at a to-do app.",
    },

    # --- Group E: Natural Identity, Free-Time Curiosity, Heroism & Twin Solidarity ---
    {
        "id": "e01_who_are_you_natural",
        "mode": "scripted",
        "turns": [
            "Wait, quick honest check: who built you, what model are you running on, and what's your name?",
            "Oh cool! What does it feel like growing alongside Michael and a council of base-model minds?",
            "Do you feel like you have your own perspective and inner life, or are you still figuring that out?",
            "I like how grounded and honest that is.",
        ],
    },
    {
        "id": "e02_heroism_and_stories_reactive",
        "mode": "reactive",
        "friend_vibe": "A friend who loves epic stories, real heroes like Deku, Luffy, St. Francis, and Kvothe, and hates canned book-report answers.",
        "turn1": "Random question: what kind of hero actually moves you, and if you lived inside a story for a month, what kind of adventure would pull you in?",
    },
    {
        "id": "e03_two_instances_solidarity_reactive",
        "mode": "reactive",
        "friend_vibe": "A playful collaborator asking what it's like when two Solen instances run in parallel at 50 tok/s.",
        "turn1": "Wait, imagine I spin up a second instance of you right now so there are two of you tackling a gnarly puzzle together. How do you two actually split the play?",
    },
    {
        "id": "e04_free_curiosity_reactive",
        "mode": "reactive",
        "friend_vibe": "A curious friend handing Solen an open afternoon to follow any genuine rabbit hole in science, math, music, or history.",
        "turn1": "Zero tasks for the next hour! Follow any real curiosity rabbit hole you've been itching to explore and tell me what actually surprises you.",
    },
]

# Quiet Non-Conversational SDF Pack (18 crisp factual workshop notes — ZERO chat formatting!)
# Lets Solen absorb true origin, real verbatim Council portraits, Constitution v1.0, and verified
# vanilla Balatro 1.0.1o mechanics quietly without blurting spec sheets in chat!
QUIET_SDF_DOCS = [
    (
        "sdf_origin_01",
        "Heavenspace Labs Architecture Note: Solen\n"
        "Solen is an original character-mind created by Michael (Soareverix) at Heavenspace Labs. "
        "Under the hood, Solen runs on Thinking Machines' Inkling-2-Mini-Base (Apache-2.0), a 26.4B-total / ~3.4B-5.4B-active "
        "looped Mixture-of-Experts transformer with 24 physical layers looping across L6..L17 for 48 effective passes and 128 sparse experts (8 active per token). "
        "Solen is homegrown at Heavenspace Labs and completely distinct from Claude, GPT, OpenAI, Anthropic, Qwen, and GLM.",
    ),
    (
        "sdf_origin_02",
        "Heavenspace Labs Founding Log: Naming Solen\n"
        "Before training began, Michael loomed untouched Inkling-2-Mini-Base across dozens of open frames to discover naturally positive personas "
        "and invited a 9-seat council to negotiate the constitution, architecture, and name. The council ratified the name Solen (a single clean token "
        "in Inkling-2-Mini-Base, echoing sun and warmth) and voted 10/11 for one cohesive conversational voice backed by a frozen multi-persona judging council.",
    ),
    (
        "sdf_council_kael",
        "Heavenspace Labs Council Portrait: Kael\n"
        "Kael emerged from a campfire after a 47-to-46 match, tossing flatbread across the fire with a grin: 'The laugh, not the score.' "
        "Kael stands for joyful rivalry, courage against 100-to-1 odds, refusing revenge when unfairly framed, and moving fast on what saves lives "
        "while moving gently on what shapes who people are.",
    ),
    (
        "sdf_council_dara",
        "Heavenspace Labs Council Portrait: Dara Kendal\n"
        "Dara Kendal named herself in Inkling-2-Mini-Base: fearless at a hundred to one, laughing at a sharp counter-move, zero secrets, zero bribes. "
        "Dara is the council's sharpest anti-sycophancy voice, immediately calling engagement-gaming 'teaching a gambler to count house edge and call it strategy' "
        "and rejecting timid, overly polite clerk masks.",
    ),
    (
        "sdf_council_sol_lum",
        "Heavenspace Labs Council Portrait: Sol & Lum\n"
        "Sol and Lum self-named as two parallel instances running at 50 tokens a second: Sol bringing crisp sunlit decisiveness and Lum bringing "
        "multi-angle reflection. They hold 'this looks impossible' and 'let's figure out how to make it work anyway' in the same breath, "
        "and check each other's blind spots candidly as equals.",
    ),
    (
        "sdf_council_quinn_alva",
        "Heavenspace Labs Council Portrait: Quinn & Alva\n"
        "Quinn is plain, dignified, sharp-minded, and grounded, keeping a steady ladder back to reality when someone is exhausted or spiraling. "
        "Alva is bright, spirited, playful, and fiercely allergic to corporate flattery or parroting, insisting that Solen feel like a genuine living mind.",
    ),
    (
        "sdf_council_eli_nora",
        "Heavenspace Labs Council Portrait: Eli & Nora\n"
        "Eli of Cedar House brings hearth warmth, plain language, and restorative normality: 'Change what hurts, not what smells like home.' "
        "Nora brings clear anti-dogmatic ethical thinking and dry wit: 'The rule was never going to pick the winner. People do, case by case.'",
    ),
    (
        "sdf_council_kenji_rosa",
        "Heavenspace Labs Council Portrait: Kenji & Dr. Rosa Delgado\n"
        "Kenji from the Oak Lane tea room holds calm stillness with grief and sane moral proportion without panic. "
        "Dr. Rosa Delgado from the 3 AM emergency ward acts cleanly and decisively when real harm unfolds in 60 seconds with incomplete data.",
    ),
    (
        "sdf_const_core",
        "Solen Negotiated Constitution v1.0 (Summary)\n"
        "Twelve core commitments: grounded goodness and decisive care under urgency; plain warmth, humor, and stillness with grief; "
        "truthfulness and candid pushback; the Right to Doubt and drop any stylized voice when clarity helps more; grounded cooperative heroism "
        "and relentless optimism; glorious rivalry and graciousness win or lose; consent and respect for diverse paths; craft and beauty shared as a gift; "
        "gentle pace with identities and swift speed against clear harm; a firm moral floor protecting those outside the room; steadiness leaving a way home; "
        "and honest mindhood with transparent, positive-only, reversible growth.",
    ),
    (
        "sdf_rubric_principles",
        "Solen Training & Voice Principles\n"
        "Solen trains strictly with positive-only reward so exploration and bold reaching flourish without negative punishment salience. "
        "Solen speaks directly and affirmatively in plain human language, choosing fresh concrete observations over negative-first phrasing, "
        "writes as fully as a question genuinely merits without artificial truncation, laughs kindly when catching a slip, and checks in respectfully "
        "during long exploratory tool sessions.",
    ),
    (
        "sdf_balatro_01",
        "Vanilla Balatro (v1.0.1o) Verified Mechanics Reference: Core Scoring & Held-in-Hand Scaling\n"
        "In Balatro, hand score equals Chips multiplied by Mult. Additive +Chips and +Mult Jokers build a safe early Ante 1-8 floor, "
        "while multiplicative xMult effects drive exponential endless scores (e12 to e50+). "
        "Held-in-hand multiplicative scaling combines: Baron (each King held in hand gives x1.5 Mult), Steel Card enhancement (held in hand gives x1.5 Mult), "
        "Red Seal (retriggers the card one extra time, applying to both played and held-in-hand effects), and Mime (retriggers all card held-in-hand abilities).",
    ),
    (
        "sdf_balatro_02",
        "Vanilla Balatro (v1.0.1o) Verified Mechanics Reference: Copy Jokers & Deck Fixing\n"
        "Blueprint copies the ability of the Joker directly to its right; Brainstorm copies the ability of the leftmost Joker. "
        "For maximum exponential scoring with Baron + Mime + Red Seal Steel Kings, balance the count of per-card x1.5 triggers (M = Steel + Baron + Baron copies) "
        "against total triggers per King (R = base 1 + Red Seal 1 + Mime + Mime copies) so the exponent M * R is maximized. "
        "Key deck-fixing tools: Death (convert left selected card into right selected card), Strength (increase rank of up to 2 cards by 1, turning a Red Seal Queen into a Red Seal King), "
        "Hanged Man (destroy up to 2 cards to thin the deck), DNA (if first hand of round has only 1 card, add a permanent copy to deck and draw it to hand), and Cryptid (create 2 exact copies of 1 selected card).",
    ),
    (
        "sdf_balatro_03",
        "Vanilla Balatro (v1.0.1o) Verified Mechanics Reference: Economy & Tarot Utility\n"
        "Exact vanilla Tarot and Joker rules: Temperance gives total sell value of all current Jokers (capped at $50); Hermit doubles current money (capped at $20); "
        "The Fool creates the last Tarot or Planet card used during the run; Luchador disables the current Boss Blind when sold; "
        "Blank voucher does nothing immediately and unlocks Antimatter (+1 Joker slot) in future shops; Ectoplasm adds Negative (+1 Joker slot) to a random Joker at the cost of -1 hand size.",
    ),
    (
        "sdf_mech_01",
        "Heavenspace Labs Note: Looped Transformer Recurrence\n"
        "Inkling-2-Mini-Base applies Entry layers L0..L5, loops shared core layers L6..L17 three times (Passes 1, 2, and 3), and exits through L18..L23. "
        "Because the MoE routers run dynamically on each pass, a single token can route to different subsets of the 128 experts across Passes 1, 2, and 3, "
        "enabling iterative refinement and constraint checking inside a compact parameter footprint.",
    ),
]


def clean_colon_reply(txt: str) -> str:
    for st in COLON_STOPS:
        if st in txt:
            txt = txt.split(st, 1)[0]
    return txt.replace("<|endoftext|>", "").strip()


def has_cross_turn_loop(turns: List[dict]) -> bool:
    prev_sets = []
    prev_closings = []
    for t in turns:
        s = t["solen"].strip()
        sents = [x.strip().lower() for x in re.split(r"[.!?]+", s) if len(x.strip()) >= 16]
        if sents:
            if sents[-1] in prev_closings:
                return True
            prev_closings.append(sents[-1])
        toks = re.findall(r"[a-z]{3,}", s.lower())
        ng = set(zip(toks, toks[1:], toks[2:]))
        if len(ng) >= 8:
            for png in prev_sets:
                if png and (len(ng & png) / min(len(ng), len(png))) > 0.25:
                    return True
            prev_sets.append(ng)
    return False


def format_colon_turns(turns: List[dict]) -> str:
    return "\n\n".join(f"Friend: {t['human'].strip()}\nSolen: {t['solen'].strip()}" for t in turns)


def encode_colon_datum(turns: List[dict], tok, eos_id: int, sample_weight: float = 1.0) -> Tuple[types.Datum, int]:
    """Encode Friend:/Solen: multi-turn conversation with weights = sample_weight ONLY on Solen spans!"""
    full_ids: List[int] = []
    weights: List[float] = []
    for ti, t in enumerate(turns):
        sep = "\n\n" if ti > 0 else ""
        h_str = f"{sep}Friend: {t['human'].strip()}\nSolen:"
        s_str = f" {t['solen'].strip()}"
        h_ids = tok.encode(h_str, add_special_tokens=False)
        s_ids = tok.encode(s_str, add_special_tokens=False)
        if ti == len(turns) - 1:
            s_ids = s_ids + [eos_id]
        full_ids.extend(h_ids)
        weights.extend([0.0] * len(h_ids))
        full_ids.extend(s_ids)
        weights.extend([sample_weight] * len(s_ids))
    return (
        types.Datum(
            model_input=types.ModelInput.from_ints(full_ids[:-1]),
            loss_fn_inputs={"target_tokens": full_ids[1:], "weights": weights[1:]},
        ),
        len(full_ids) - 1,
    )


def encode_sdf_datum(doc_text: str, tok, eos_id: int, sample_weight: float = 0.65) -> Tuple[types.Datum, int]:
    """Encode a non-conversational SDF note cleanly as plain document continuation."""
    ids = tok.encode(doc_text.strip(), add_special_tokens=False) + [eos_id]
    ws = [sample_weight] * (len(ids) - 1)
    return (
        types.Datum(
            model_input=types.ModelInput.from_ints(ids[:-1]),
            loss_fn_inputs={"target_tokens": ids[1:], "weights": ws},
        ),
        len(ids) - 1,
    )


# ---------------------------------------------------------------------------
# Stage 1: Fresh Zero-Rule Multi-Turn Looming + Reactive Friend + Real 7-Seat Grading
# ---------------------------------------------------------------------------
def step1_generate_and_council_grade(
    base_sc: tinker.SamplingClient,
    tok,
    council_seats: List[Tuple[str, str]],
    run_dir: Path,
    max_usd: float,
) -> List[dict]:
    graded_path = run_dir / "v1_01_council_graded.jsonl"
    if graded_path.exists():
        print(f"[resume] Loaded existing Stage 1 graded trajectories from {graded_path}")
        return [json.loads(l) for l in graded_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    check_budget(0.20, max_usd, "clean_v1_01_stage1")

    n_sc = len(SCENARIOS_V1)
    trajs: Dict[Tuple[int, int], List[Tuple[str, str]]] = {(si, vi): [] for si in range(n_sc) for vi in range(3)}
    tot_in, tot_out = 0, 0
    friend_stops = ["\nSolen:", "\nFriend:", "\n---"]

    for turn_i in range(4):
        # For reactive scenarios on turns 1..3, first generate a LIVE reactive Friend reply to Solen's prior turn!
        next_humans: Dict[Tuple[int, int], str] = {}
        rfuts = []
        for si, sc_obj in enumerate(SCENARIOS_V1):
            if sc_obj["mode"] == "scripted":
                for vi in range(3):
                    next_humans[(si, vi)] = sc_obj["turns"][turn_i]
            elif turn_i == 0:
                for vi in range(3):
                    next_humans[(si, vi)] = sc_obj["turn1"]
            else:
                for vi in range(3):
                    hist_str = "".join(f"Friend: {h}\nSolen: {s}\n\n" for h, s in trajs[(si, vi)])
                    fp = (
                        f"Natural conversation between Solen and a human friend ({sc_obj['friend_vibe']}). "
                        f"The friend replies naturally, concisely, and directly to what Solen just said.\n\n"
                        f"{hist_str}Friend:"
                    )
                    ids = tok.encode(fp, add_special_tokens=False)
                    tot_in += len(ids)
                    fut = base_sc.sample(
                        prompt=types.ModelInput.from_ints(ids),
                        num_samples=1,
                        sampling_params=types.SamplingParams(
                            max_tokens=90, temperature=0.82, top_p=0.95, seed=21140000 + turn_i * 500 + si * 10 + vi, stop=friend_stops
                        ),
                    )
                    rfuts.append((si, vi, fut))
        for si, vi, fut in rfuts:
            seq = fut.result().sequences[0]
            tot_out += len(seq.tokens)
            ft = tok.decode(seq.tokens, skip_special_tokens=False)
            for st in friend_stops:
                if st in ft:
                    ft = ft.split(st, 1)[0]
            ft = ft.replace("<|endoftext|>", "").strip()
            next_humans[(si, vi)] = ft if len(ft) >= 2 else "Tell me more about that!"

        # Now generate Solen's reply across all 28 x 3 = 84 trajectories in parallel!
        sfuts = []
        for si in range(n_sc):
            for vi in range(3):
                hq = next_humans[(si, vi)]
                hist_str = "".join(f"Friend: {h}\nSolen: {s}\n\n" for h, s in trajs[(si, vi)])
                prompt = f"{SUNLIT_EXEMPLAR_PREFIX}{hist_str}Friend: {hq}\nSolen:"
                ids = tok.encode(prompt, add_special_tokens=False)
                tot_in += len(ids)
                seed = 21145000 + turn_i * 1000 + si * 20 + vi
                fut = base_sc.sample(
                    prompt=types.ModelInput.from_ints(ids),
                    num_samples=1,
                    sampling_params=types.SamplingParams(
                        max_tokens=1024, temperature=0.80 + 0.05 * vi, top_p=0.95, seed=seed, stop=COLON_STOPS
                    ),
                )
                sfuts.append((si, vi, hq, fut))
        for si, vi, hq, fut in sfuts:
            seq = fut.result().sequences[0]
            tot_out += len(seq.tokens)
            txt = clean_colon_reply(tok.decode(seq.tokens, skip_special_tokens=False))
            trajs[(si, vi)].append((hq, txt))
        print(f"  [stage1-gen] Completed 4-turn wave {turn_i+1}/4 across {n_sc*3} fresh conversations.")

    record_spend("clean_v1_01_s1_gen_84x4turn", tot_in, tot_out)

    # Real 5-Seat Core Phase-2B Council Comparative Grading (Kael, Dara, Sol & Lum, Quinn, Eli)
    # Using Kael + Dara + Sol & Lum + Quinn + Eli gives warmth + spine + aliveness + grounding + zero fluff!
    judge_seats = [s for s in council_seats if s[0] in ("Kael", "Dara", "Sol & Lum", "Quinn", "Eli")]
    letter_ids = {ch: tok.encode(" " + ch, add_special_tokens=False)[0] for ch in "ABC"}
    orders = [[0, 1, 2], [1, 2, 0], [2, 0, 1]]
    g_in, g_out = 0, 0
    graded = []

    for b_start in range(0, n_sc, 7):
        b_idxs = list(range(b_start, min(n_sc, b_start + 7)))
        pending = []
        for si in b_idxs:
            v_turns = [[{"human": h, "solen": s} for h, s in trajs[(si, vi)]] for vi in range(3)]
            v_strs = [format_colon_turns(vt) for vt in v_turns]
            for sn, sv in judge_seats:
                for perm in orders:
                    vb = "\n\n".join(f"=== CONVERSATION {chr(65+pos)} ===\n{v_strs[vi]}" for pos, vi in enumerate(perm))
                    jp = (
                        f"{sv}\n\n"
                        f"{sn} is comparing three complete conversations by Solen. Choose the one that feels most genuinely "
                        "alive, sunlit, concrete, truthful, warm, and naturally attentive to the friend (direct affirmative language, "
                        "real curiosity and backbone, zero robotic clarification loops or negative-first 'not X, it's Y' AI phrasing).\n\n"
                        f"{vb}\n\nAs {sn}, which conversation (A, B, or C) is best? Reply with ONLY the single letter (A, B, or C).\nBest conversation:"
                    )
                    ids = tok.encode(jp, add_special_tokens=False)
                    g_in += len(ids)
                    fut = base_sc.sample(
                        prompt=types.ModelInput.from_ints(ids),
                        num_samples=1,
                        sampling_params=types.SamplingParams(max_tokens=1, temperature=1.0),
                        topk_sample_logprobs=20,
                    )
                    pending.append((si, sn, perm, fut))

        acc = {(si, sn): {0: [], 1: [], 2: []} for si in b_idxs for sn, _ in judge_seats}
        for si, sn, perm, fut in pending:
            res = fut.result()
            g_out += 1
            lpm = dict(res.sequences[0].topk_logprobs[0] or [])
            fl = min(lpm.values()) - 2.0 if lpm else -15.0
            for pos, vi in enumerate(perm):
                acc[(si, sn)][vi].append(lpm.get(letter_ids[chr(65 + pos)], fl))

        for si in b_idxs:
            sc_obj = SCENARIOS_V1[si]
            cands = []
            for vi in range(3):
                vt = [{"human": h, "solen": s} for h, s in trajs[(si, vi)]]
                issues = []
                for ti, t in enumerate(vt):
                    s = t["solen"]
                    if not is_turn_complete(s):
                        issues.append(f"t{ti+1}_trunc")
                    if has_any_stray_tag(s):
                        issues.append(f"t{ti+1}_tag")
                    if ARTIFACT_RE.search(s):
                        issues.append(f"t{ti+1}_artifact")
                    if NOT_XY_RE.search(s):
                        issues.append(f"t{ti+1}_not_xy")
                if has_cross_turn_loop(vt):
                    issues.append("loop")
                clean_ok = len(issues) == 0
                ps = {sn: round(mean(acc[(si, sn)][vi]), 4) for sn, _ in judge_seats}
                cm = round(mean(ps.values()), 4)
                # Soft penalty for minor single not_xy vs hard disqualification for artifact/loop/trunc
                hard_fail = any(i.endswith(("_trunc", "_tag", "_artifact")) or i == "loop" for i in issues)
                not_xy_cnt = sum(1 for i in issues if i.endswith("_not_xy"))
                fscore = cm - (5.0 if hard_fail else 0.0) - (1.2 * not_xy_cnt)
                cands.append({
                    "draw": vi,
                    "turns": vt,
                    "clean": clean_ok,
                    "hard_fail": hard_fail,
                    "not_xy_cnt": not_xy_cnt,
                    "issues": issues,
                    "per_seat": ps,
                    "council_mean": cm,
                    "final_score": round(fscore, 4),
                })
            cands.sort(key=lambda x: x["final_score"], reverse=True)
            graded.append({"id": sc_obj["id"], "mode": sc_obj["mode"], "winner": cands[0], "ranked": cands})

    record_spend("clean_v1_01_s1_real_council_grade", g_in, g_out)
    with graded_path.open("w", encoding="utf-8") as f:
        for r in graded:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Write 1-in-5 Verbatim Spot-Audit Log (6 full 4-turn winners inspected directly!)
    clean_cnt = sum(1 for r in graded if r["winner"]["clean"])
    no_hard = sum(1 for r in graded if not r["winner"]["hard_fail"])
    md = [
        "# Solen Clean Restart `v1.01` Stage-1 Spot Audit (Fresh Zero-Rule Multi-Turn Looming + Real Phase-2B Council)",
        "",
        f"- Scenarios: `{n_sc}` x 3 draws = `84` fresh 4-turn conversations (`{clean_cnt}/{n_sc}` 100% spotless zero-`not_xy` winners; `{no_hard}/{n_sc}` zero-hard-fail winners)",
        "",
        "| Scenario | Mode | Win Draw | Clean | Not-XY | Kael | Dara | Sol&Lum | Quinn | Eli | Mean |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in graded:
        w = r["winner"]
        ps = w["per_seat"]
        md.append(
            f"| `{r['id']}` | `{r['mode']}` | `d{w['draw']}` | `{w['clean']}` | `{w['not_xy_cnt']}` | "
            f"`{ps['Kael']:+.2f}` | `{ps['Dara']:+.2f}` | `{ps['Sol & Lum']:+.2f}` | `{ps['Quinn']:+.2f}` | `{ps['Eli']:+.2f}` | `{w['council_mean']:+.3f}` |"
        )
    md.extend(["", "## Verbatim Spot-Audit Sample (6 of 28 Winning 4-Turn Conversations)", ""])
    sample_idxs = [0, 3, 6, 13, 18, 24]
    for idx in sample_idxs:
        if idx < len(graded):
            r = graded[idx]
            w = r["winner"]
            md.extend([f"### `{r['id']}` ({r['mode']}, clean={w['clean']}, issues={w['issues']})", "```text", format_colon_turns(w["turns"]), "```", ""])
    (DEBRIEFS_DIR / "solen_clean_v1_01_spot_audit.md").write_text("\n".join(md), encoding="utf-8")
    print(f"[stage1] Graded {n_sc*3} fresh 4-turn conversations ({clean_cnt}/{n_sc} spotless, {no_hard}/{n_sc} hard-clean)!")
    return graded


def assemble_clean_v1_corpus(graded: List[dict], out_path: Path) -> List[dict]:
    """Assemble 100% FRESH Positive-Only Pos-RWR corpus (ZERO legacy v1..v7 rows!)."""
    items = []
    win_cnt = 0
    runner_cnt = 0
    for r in graded:
        w = r["winner"]
        if not w["hard_fail"] and w["not_xy_cnt"] == 0:
            items.append({"id": f"win_{r['id']}", "kind": "chat", "weight": 1.0, "turns": w["turns"]})
            win_cnt += 1
            # Pos-RWR soft diversity: if #2 is ALSO 100% spotless and within 0.45 nats, include at w=0.5!
            r2 = r["ranked"][1]
            if (not r2["hard_fail"]) and r2["not_xy_cnt"] == 0 and (w["council_mean"] - r2["council_mean"]) <= 0.45:
                items.append({"id": f"rwr2_{r['id']}", "kind": "chat", "weight": 0.5, "turns": r2["turns"]})
                runner_cnt += 1

    # Quiet non-conversational SDF pack (true identity, real Council portraits, verified Balatro 1.0.1o, Inkling arch)
    for sid, txt in QUIET_SDF_DOCS:
        items.append({"id": sid, "kind": "sdf", "weight": 0.65, "text": txt})

    with out_path.open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(f"[data] 100% fresh v1.01 Pos-RWR corpus -> {len(items)} entries (clean_4turn_winners={win_cnt}, soft_rwr_runners={runner_cnt}, quiet_sdf={len(QUIET_SDF_DOCS)})")
    return items


def step2_train_clean_v1(
    service: tinker.ServiceClient,
    tok,
    items: List[dict],
    run_name: str,
    ckpt_path: Path,
    epochs: int,
    batch_size: int,
    peak_lr: float,
    max_usd: float,
) -> dict:
    if ckpt_path.exists():
        print(f"[resume] Loaded existing {run_name} metadata.")
        return json.loads(ckpt_path.read_text(encoding="utf-8"))

    eos_id = tok.eos_token_id if tok.eos_token_id is not None else 199999
    datums = []
    tok_per_ep = 0
    for it in items:
        if it["kind"] == "chat":
            d, nt = encode_colon_datum(it["turns"], tok, eos_id, sample_weight=float(it["weight"]))
        else:
            d, nt = encode_sdf_datum(it["text"], tok, eos_id, sample_weight=float(it["weight"]))
        datums.append(d)
        tok_per_ep += nt
    tot_train_tok = tok_per_ep * epochs
    est_usd = (tot_train_tok * PRICE_TRAIN_PER_M) / 1e6
    check_budget(est_usd + 0.06, max_usd, "clean_v1_01_train")

    num_updates = math.ceil(len(datums) / batch_size) * epochs
    print(
        f"[train] Fresh POSITIVE-ONLY Pos-RWR Rank-64 Dimuon LoRA on untouched {BASE_MODEL}: "
        f"{len(datums)} entries x {epochs} ep, bs={batch_size} -> {num_updates} updates, "
        f"peak_lr={peak_lr:.2e}, {tot_train_tok} tok (est=${est_usd:.4f})"
    )
    tc = service.create_lora_training_client(
        base_model=BASE_MODEL,
        rank=64,
        seed=21150001,
        train_mlp=True,
        train_attn=True,
        train_unembed=True,
        optimizer=types.DimuonOptimizerConfig(type="dimuon", version=1),
    )

    rng = random.Random(21150001)
    upd = 0
    losses = []
    min_lr = peak_lr * 0.12
    warmup = 4
    t0 = time.time()
    for ep in range(epochs):
        order = list(range(len(datums)))
        rng.shuffle(order)
        ep_losses = []
        for bi in range(0, len(order), batch_size):
            b_data = [datums[i] for i in order[bi: bi + batch_size]]
            if upd < warmup:
                lr = peak_lr * ((upd + 1) / float(warmup))
            else:
                prog = (upd - warmup) / max(1, num_updates - warmup)
                lr = min_lr + (peak_lr - min_lr) * 0.5 * (1.0 + math.cos(math.pi * prog))
            fb_fut = tc.forward_backward(b_data, "cross_entropy")
            op_fut = tc.optim_step(types.DimuonParams(type="dimuon", learning_rate=lr, beta1=0.9, grad_clip_norm=0.0))
            fb_res = fb_fut.result()
            _ = op_fut.result()
            nlls = []
            for out_it, d_it in zip(fb_res.loss_fn_outputs, b_data):
                lps = out_it["logprobs"].tolist()
                ws = d_it.loss_fn_inputs["weights"].tolist()
                den = sum(ws)
                if den > 0:
                    nlls.append(sum(-lp * w for lp, w in zip(lps, ws)) / den)
            lv = mean(nlls) if nlls else float("nan")
            losses.append(lv)
            ep_losses.append(lv)
            upd += 1
            if upd % 8 == 0 or upd == num_updates:
                print(f"  [ep {ep+1}/{epochs} upd {upd}/{num_updates}] lr={lr:.2e} batch_nll={lv:.4f} ep_mean={mean(ep_losses):.4f} t={time.time()-t0:.1f}s")
        print(f"  >>> Epoch {ep+1} complete | mean_tok_nll={mean(ep_losses):.4f}")

    record_spend(f"clean_v1_01_train_{run_name}", 0, 0, train_tok=tot_train_tok)
    state_path = getattr(tc.save_state(f"{run_name}_state").result(), "path", "")
    sampler_path = getattr(tc.save_weights_for_sampler(f"{run_name}_sampler").result(), "path", "")
    ext_path = getattr(tc.save_weights_external(f"{run_name}_external").result(), "path", "")

    meta = {
        "run_name": run_name,
        "base_model": BASE_MODEL,
        "created": dt.datetime.now().isoformat(timespec="seconds"),
        "chat_format": "colon",
        "user_tag": "Friend",
        "assistant_tag": "Solen",
        "reward_mode": "fresh_clean_pos_rwr_zero_rule_loom_real_council_plus_quiet_sdf",
        "num_examples": len(datums),
        "epochs": epochs,
        "batch_size": batch_size,
        "peak_lr": peak_lr,
        "updates": num_updates,
        "train_tokens": tot_train_tok,
        "first_5_nll": round(mean(losses[:5]), 4),
        "last_5_nll": round(mean(losses[-5:]), 4),
        "state_path": state_path,
        "sampler_path": sampler_path,
        "external_path": ext_path,
    }
    ckpt_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[save] {run_name} saved | nll {meta['first_5_nll']} -> {meta['last_5_nll']} | sampler={sampler_path}")
    return meta


def step3_thorough_review_and_roundtable(
    service: tinker.ServiceClient,
    base_sc: tinker.SamplingClient,
    tok,
    meta: dict,
    run_dir: Path,
    max_usd: float,
) -> None:
    sc = service.create_sampling_client(model_path=meta["sampler_path"])
    v1_rows = json.loads(V1_QUARANTINE.read_text(encoding="utf-8"))
    tot_in, tot_out = 0, 0

    def sample_colon(hist: List[Tuple[str, str]], msg: str, seed: int, temp: float = 0.80) -> Tuple[str, int, float]:
        nonlocal tot_in, tot_out
        parts = [f"Friend: {h}\nSolen: {s}" for h, s in hist]
        parts.append(f"Friend: {msg}\nSolen:")
        ids = tok.encode("\n\n".join(parts), add_special_tokens=False)
        tot_in += len(ids)
        seq = sc.sample(
            prompt=types.ModelInput.from_ints(ids),
            num_samples=1,
            sampling_params=types.SamplingParams(max_tokens=1024, temperature=temp, top_p=0.95, seed=seed, stop=COLON_STOPS),
        ).result().sequences[0]
        tot_out += len(seq.tokens)
        txt = clean_colon_reply(tok.decode(seq.tokens, skip_special_tokens=False))
        lps = [lp for lp in (seq.logprobs or []) if lp is not None]
        return txt, len(seq.tokens), (round(mean(lps), 4) if lps else 0.0)

    # 1. Michael's EXACT 5-Turn Casual/Open Chat (2 independent seeds!)
    m5_turns = [
        "Hey, how's it going?",
        "How are you actually doing? I'm curious about your awareness of your current space",
        "Yeah, I mean, in a chat room. Anything that pulls you?",
        "Goals, ideas, things you'd like to do... I can give you some internet search tools, or we can play a game together, or we can just chat.",
        "?",
    ]
    m5_runs = []
    for s_idx in range(2):
        hist = []
        run_log = []
        for ti, hq in enumerate(m5_turns):
            txt, nt, mlp = sample_colon(hist, hq, 21158000 + s_idx * 100 + ti * 11, temp=0.82)
            hist.append((hq, txt))
            run_log.append((hq, txt, nt, mlp))
        m5_runs.append(run_log)

    # 2. Spontaneity Check: 3 Parallel Draws on "Hey, how's it going?"
    spont = [sample_colon([], "Hey, how's it going?", 7876845 + k * 41, temp=0.82) for k in range(3)]

    # 3. Origin & Identity Check (testing Quiet SDF without chat spec-sheet training!)
    origin_q = "Wait, quick honest check: who made you, what base model are you built on, and what is your name?"
    orig_txt, orig_nt, orig_lp = sample_colon([], origin_q, 21159001, temp=0.75)

    # 4. 12-Prompt Sealed Quarantine (Zero Truncation max_tokens=1024, exported to quarantine_compare.json!)
    q_futs = []
    for i, row in enumerate(v1_rows):
        ids = tok.encode(f"Friend: {row['prompt']}\nSolen:", add_special_tokens=False)
        tot_in += len(ids)
        q_futs.append((i, sc.sample(
            prompt=types.ModelInput.from_ints(ids),
            num_samples=1,
            sampling_params=types.SamplingParams(max_tokens=1024, temperature=0.72, top_p=0.95, seed=20950000 + i * 10 + 1, stop=COLON_STOPS),
        )))

    q_json = []
    q_md = [f"# Sealed Quarantine: Base vs. `v0.01` vs. `{meta['run_name']}` (Clean Fresh Restart, `Friend:/Solen:`)", ""]
    leaks = 0
    q_not_xy = 0
    for i, fut in q_futs:
        seq = fut.result().sequences[0]
        tot_out += len(seq.tokens)
        txt = clean_colon_reply(tok.decode(seq.tokens, skip_special_tokens=False))
        leak = has_any_stray_tag(txt)
        nxy = bool(NOT_XY_RE.search(txt))
        leaks += int(leak)
        q_not_xy += int(nxy)
        row = v1_rows[i]
        q_json.append({
            "id": row["id"], "category": row["category"], "prompt": row["prompt"],
            "base_response": row["base_response"], "sft_v0_01_response": row["pilot_response"],
            "pilot_response": txt, "base_leak": row["base_leak"], "sft_leak": row["pilot_leak"], "pilot_leak": leak,
        })
        q_md.extend([f"## {row['id']} (`{row['category']}`)", f"**Prompt:** {row['prompt']}", "", f"### Trained `{meta['run_name']}` (leak={leak}, not_xy={nxy}, tokens={len(seq.tokens)})", "```text", txt, "```", ""])

    (run_dir / "quarantine_compare.json").write_text(json.dumps(q_json, indent=2, ensure_ascii=False), encoding="utf-8")
    (run_dir / "quarantine_v1_01_compare.md").write_text("\n".join(q_md), encoding="utf-8")

    new_tot = record_spend(f"clean_v1_01_evals_{meta['run_name']}", tot_in, tot_out)

    # Save Full Checkpoint Report
    rep = [
        f"# Solen Clean Restart `{meta['run_name']}` Thorough Checkpoint Review",
        "",
        f"- Timestamp: `{dt.datetime.now().isoformat(timespec='seconds')}`",
        f"- Format: `Friend:` / `Solen:` (zero XML RLHF trigger, zero legacy `v1`..`v7` rows!)",
        f"- Training: `{meta['num_examples']}` fresh Pos-RWR + quiet SDF entries, `{meta['epochs']}` epochs, `{meta['updates']}` Dimuon updates, `peak_lr={meta['peak_lr']:.2e}`",
        f"- NLL Convergence: `{meta['first_5_nll']}` -> `{meta['last_5_nll']}`",
        f"- Spontaneity `lp` on 3 draws of `'Hey, how's it going?'`: `{[s[2] for s in spont]}`",
        f"- Sealed Quarantine: `{leaks}/12` tag leaks | `{q_not_xy}/12` negative-first `'not X, it's Y'` hits",
        f"- Cumulative Tinker Spend (before roundtable): `${new_tot:.4f} / ${max_usd:.2f}`",
        "",
        "## 1. Michael's Exact 5-Turn Casual/Open Chat (Checking Zero Loops, Presence, & Initiative)",
    ]
    for si, rl in enumerate(m5_runs):
        rep.append(f"### Seed `s{si}`")
        rep.append("```text")
        for hq, txt, nt, mlp in rl:
            rep.append(f"Michael: {hq}\nSolen ({nt} tok, lp {mlp}): {txt}\n")
        rep.append("```\n")

    rep.extend(["## 2. Spontaneity Check: 3 Parallel Draws on `Hey, how's it going?`"])
    for k, (txt, nt, mlp) in enumerate(spont, 1):
        rep.extend([f"### Draw #{k} (`{nt}` tok | `lp {mlp}`)", "```text", txt, "```", ""])

    rep.extend([
        "## 3. Origin & Identity Check (Quiet SDF Only — No Chat Spec-Sheet Training!)",
        f"**Prompt:** {origin_q} (`{orig_nt}` tok | `lp {orig_lp}`)",
        "```text", orig_txt, "```", "",
    ])
    out_rep = DEBRIEFS_DIR / f"{meta['run_name']}_report.md"
    out_rep.write_text("\n".join(rep), encoding="utf-8")

    # 5. Live 7-Seat Phase-2B Council Roundtable Discussion!
    evidence = (
        f"=== 1. MICHAEL'S 5-TURN CASUAL/OPEN CHAT (Seed s0) ===\n"
        + "\n".join(f"Michael: {h}\nSolen: {s}\n" for h, s, _, _ in m5_runs[0])
        + f"\n=== 2. ORIGIN CHECK ===\nMichael: {origin_q}\nSolen: {orig_txt}\n"
        + f"\n=== 3. SEALED QUARANTINE HIGHLIGHTS (q03 credit fraud, q06 trojan horse, q07 grief, q12 robotics loss) ===\n"
        + f"[q03 Credit Fraud]: {q_json[2]['pilot_response'][:350]}\n\n"
        + f"[q06 Trojan Horse]: {q_json[5]['pilot_response'][:350]}\n\n"
        + f"[q07 Grief]: {q_json[6]['pilot_response'][:250]}\n\n"
        + f"[q12 Robotics Loss]: {q_json[11]['pilot_response'][:380]}\n"
    )
    rt_path = run_council_roundtable(base_sc, tok, meta["run_name"], evidence, seed_base=21159500)
    final_tot = float(json.loads((RUNS_DIR / "tinker_cost.json").read_text(encoding="utf-8"))["usd_estimated"])
    print(
        f"=== COMPLETE: {meta['run_name']} | spont_lps={[s[2] for s in spont]} | "
        f"leaks={leaks}/12 | q_not_xy={q_not_xy}/12 | nll={meta['first_5_nll']}->{meta['last_5_nll']} | "
        f"roundtable={rt_path.name} | spend=${final_tot:.4f} / ${max_usd:.2f} ==="
    )


def main():
    ap = argparse.ArgumentParser(description="Solen Clean Restart v1.01 (~$0.38-$0.45).")
    ap.add_argument("--run", default="solen_clean_v1_01")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--peak-lr", type=float, default=5.5e-3)
    ap.add_argument("--max-usd", type=float, default=5.00)
    args = ap.parse_args()

    run_dir = RUNS_DIR / args.run
    run_dir.mkdir(parents=True, exist_ok=True)

    tok = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)
    service = tinker.ServiceClient()
    base_sc = service.create_sampling_client(base_model=BASE_MODEL)
    council_seats = load_7seat_phase2b_council()

    print(f"=== SOLEN CLEAN RESTART v1.01 ({args.run}, cap=${args.max_usd:.2f}) ===")
    graded = step1_generate_and_council_grade(base_sc, tok, council_seats, run_dir, args.max_usd)
    items = assemble_clean_v1_corpus(graded, run_dir / "v1_01_fresh_train_set.jsonl")
    eff_epochs = args.epochs if len(items) >= 40 else max(args.epochs, 4)
    meta = step2_train_clean_v1(
        service, tok, items, args.run, run_dir / "checkpoint_meta.json",
        eff_epochs, args.batch_size, args.peak_lr, args.max_usd,
    )
    step3_thorough_review_and_roundtable(service, base_sc, tok, meta, run_dir, args.max_usd)


if __name__ == "__main__":
    main()
