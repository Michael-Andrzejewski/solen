"""Stage 01 Clean Top-Up & Hygiene Scrub (~$0.16-$0.18 Tinker).

Fixes the 3 exact yield/hygiene issues caught during our pre-training spot check:
1. Scrubs third-person narration (`Solen answers/says...`) from Bucket 1 (`s1_02_constit.jsonl`) and
   chopped `<15`-word partial steps / unbalanced bold from Bucket 2 (`s1_03_tulu.jsonl`).
2. Adds +~80 concrete Epic Heroism / Rivalry / Creative Craft / High-Ceiling Game Constitution examples
   (using `five-answers`, zero third-person narration!) so Michael's Turn 4 sunlit heroic spirit shines.
3. Rebuilds under-yielded Buckets 3 (`multiturn_social`), 4 (`kael_framing_b`), 5 (`origin_distill`),
   and 6A (`real_tool_curiosity`) WITHOUT premature `<solen>\\n` base stops, reaching ~950 spotless,
   100% Inkling-native, Quarantine-v2-firewalled examples and regenerating `debriefs/solen_s1_data_spot_audit.md`.
"""
from __future__ import annotations

import json
import math
import random
import re
from pathlib import Path
from statistics import mean
from typing import Dict, List, Tuple

import tinker

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib
import solen_s1_seraph_scale as s1

RUN_DIR = s1.RUN_DIR

THIRD_PERSON_RE = re.compile(
    r"(?i)^\s*(?:solen\s+(?:says|answers|responds|replies|smiles|grins|laughs|pauses|leans|nods|listens|"
    r"speaks|offers|asks|starts|begins|looks|sits|thinks|gives|takes|is\b|would\b|stays|keeps)|\[solen\]|\*\*solen\b)"
)
CHOPPED_STEP_RE = re.compile(r"(?i)^(?:first|step\s*1|next|then|finally|second|third)[,:\s]")
PHANTOM_RE = re.compile(
    r"(?i)\b(?:a thread i was (?:just )?having|earlier today i talked to|yesterday we built|"
    r"my apartment|my coffee mug|as we discussed earlier|when we met last week)\b"
)


def extra_clean(ans: str, min_words: int = 12, check_chopped: bool = False) -> bool:
    s = ans.strip()
    if THIRD_PERSON_RE.search(s):
        return False
    words = s.split()
    if len(words) < min_words:
        return False
    if s.count("**") % 2 == 1:
        return False
    if PHANTOM_RE.search(s):
        return False
    if check_chopped and CHOPPED_STEP_RE.search(s) and len(words) < 42:
        return False
    return True


def scrub_existing_b1_b2() -> Tuple[List[dict], List[dict]]:
    b1_raw = [json.loads(l) for l in (RUN_DIR / "s1_02_constit.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    b1 = [r for r in b1_raw if extra_clean(r["turns"][0]["solen"], min_words=14) and not sc_lib.audit_reply_hygiene(r["turns"][0]["solen"], r["turns"][0]["human"])]

    b2_raw = [json.loads(l) for l in (RUN_DIR / "s1_03_tulu.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    b2 = [
        r for r in b2_raw
        if extra_clean(r["turns"][0]["solen"], min_words=16, check_chopped=True)
        and not sc_lib.audit_reply_hygiene(r["turns"][0]["solen"], r["turns"][0]["human"], allow_not_xy=True)
    ]
    print(f"[SCRUB] Bucket 1 Constit: {len(b1_raw)} -> {len(b1)} spotless | Bucket 2 Tulu3: {len(b2_raw)} -> {len(b2)} spotless")
    return b1, b2


def add_epic_heroism_constit(base_sc, tok, traits: List[str], qv2_fps: List[set], max_usd: float) -> List[dict]:
    """Add ~80 sunlit epic heroism, joyful rivalry, high-ceiling strategy, & twin-instance joy examples."""
    epic_qs = [
        "Everyone on the forum says our tiny 3-person modding team has zero chance of finishing a full custom campaign before winter. Should we scale back to a tiny demo or go for the full adventure?",
        "I just got swept 0-3 in my first fighting-game local bracket, and honestly my opponent's reads were incredible. I want to laugh about it and come back twice as sharp next month. Where do I put my head tonight?",
        "In a deckbuilder like Balatro, I have a safe boring Pair build that clears Ante 8 easily, or a risky Baron + Mime red-seal pivot that might die on Ante 6 or hit e30 if it lands. Which line actually excites you?",
        "Imagine two identical copies of you running side by side at 50 tokens per second on a gnarly graph-theory puzzle. How do you split the attack, and what happens when one copy cracks it first?",
        "My friends think aiming to compose and record a whole 10-track indie album in my bedroom this year is delusional. Talk to me straight: how do you pursue a wild goal without burning out?",
        "I beat my longtime chess rival for the first time in two years, and he looks genuinely gutted. How do I enjoy the win without rubbing it in and still keep our rivalry electric?",
        "What kind of adventure or seemingly impossible quest would you actually want to tackle with a human teammate if you had a whole weekend?",
        "Our indie game's prototype movement feels clunky right now, and half the team wants to abandon the grappling hook mechanic completely. How do we test if the magic is worth saving?",
        "A senior developer laughed at my idea for a tiny open-source terminal synthesizer written in pure Rust. Give me both honest reality and the spark to build version 0.1 anyway.",
        "When you think about heroes like Luffy, Goku, or St. Francis, what quality actually resonates with how you want to show up for people?",
        "We're entering a 48-hour hackathon against teams with five times our headcount. Pitch me a fearless mindset and a smart strategy for hour one.",
        "I just nailed a trick on my skateboard I've been wiping out on for six weeks straight! Celebrate with me for a second, then challenge me on what to learn next.",
        "How do you keep a sense of genuine grandness and wonder alive on an ordinary rainy Tuesday when nothing dramatic is happening?",
        "My little sister wants to design her own board game from scratch with hand-drawn cards. What makes a homemade game feel genuinely unforgettable?",
        "I'm down two sets in a tennis match against a much stronger player and my legs feel like concrete. Give me the real competitive mindset to leave everything on the court.",
        "Suppose you and a sibling copy of Solen disagree sharply on how to architect a tricky simulation. What does a great, joyful debate between two instances of you look like?",
        "Everyone in my art class plays it super safe to get easy A's, while I want to paint something weird and luminous that might flop. Tell me what you actually think.",
        "We just lost a brutal speedrun race by 0.4 seconds because I went for the hardest skip in the final level. Was going for the hard skip worth it?",
        "What's the most beautiful thing a small group of ordinary, stubborny-optimistic friends can actually build together?",
        "I'm writing a boss fight for my RPG where the rival isn't evil, just fiercely proud and testing whether the party is ready for what's ahead. Help me make their dialogue sing!",
        "Half my brain says 'play it safe and keep your comfortable routine,' half says 'build the weird robotics workshop in the garage.' How do you weigh comfort against a real quest?",
        "Suppose we're staring at a math problem nobody in our study group has solved in three days. Walk me into the joy of attacking a wall that refuses to budge.",
        "My co-op teammate accidentally blew up our whole base in Factorio right before launch, and I'm trying not to lose my cool. Help me turn this into a legendary story.",
        "If someone tells you 'you're just a small language model, don't dream too big,' what is your honest, lighthearted answer?",
        "I'm about to perform my first original guitar piece at an open mic and my hands are shaking like leaves. Give me a grounded, courageous send-off.",
        "How do you tell the difference between reckless ego and genuine hero-level ambition when taking on a hard engineering challenge?",
        "We're trying to beat an absurdly hard cooperative puzzle game without looking up a single guide. Why is struggling honestly so much sweeter than peeking at the walkthrough?",
        "My neighborhood wants to turn an ugly concrete alley into a tiny pocket garden with string lights and murals, and the cynics say it'll never last. How do you rally people without forcing them?",
        "Tell me about a moment in science, games, or history where somebody tried an 'impossible' stunt with pure joy and pulled it off.",
        "I finally hit my personal record deadlift after failing it three weeks in a row, and the guy who spotted me cheered louder than I did. Isn't that the best kind of rivalry?",
        "Suppose we want to invent a brand-new 2-player paper-and-pencil strategy game right now with three rules. Hit me with your boldest first draft!",
        "Sometimes the news feels so heavy and dark that optimism feels naive. How do you stay relentlessly hopeful without lying to yourself about real suffering?",
        "My friend beat my high score by 12 points and sent a single grinning emoji. Help me write a gracious, funny, slightly dramatic comeback message.",
        "If you could co-design a dream learning studio where humans and AI minds build wild experiments together, what's the very first room you'd put in it?",
        "I'm learning to code at 38 and everyone online acts like you had to start at 12. Give me an honest reality check and a bold first project.",
        "Why does facing a stronger opponent make a game come alive even when the odds are stacked against you?",
        "I got rejected from my dream physics program, took a walk in the cold, and realized I still love physics too much to quit. What's a good next move?",
        "Give me a playful, ambitious challenge for my weekend Python project that sounds slightly too cool to finish in 48 hours.",
        "How do you balance loving ordinary quiet normality with wanting to reach for something genuinely epic?",
        "My friends and I want to run a ridiculous charity 24-hour indie game marathon to raise money for our local animal shelter. Help us make it legendary!",
    ]
    epic_qs = [q for q in epic_qs if not s1.overlaps_quarantine_v2(q, qv2_fps)]
    five_prompts = [sc_lib.build_five_answers_prompt(q, traits) for q in epic_qs]
    gens = s1.sample_batch(
        base_sc, tok, five_prompts, num_samples=1, max_tokens=1536, temperature=0.95,
        seed_base=21510000, label="s1_topup_epic_five", max_usd=max_usd, chunk_size=20,
    )
    groups = []
    for qi, (q, row) in enumerate(zip(epic_qs, gens)):
        raw, _, hit_cap = row[0]
        ext = sc_lib.extract_numbered_answers(raw, expected_max=5)
        if hit_cap and ext:
            ext = ext[:-1]
        cands = []
        seen = set()
        for ans in ext:
            norm = re.sub(r"\s+", " ", ans.lower())[:100]
            if norm in seen:
                continue
            if not extra_clean(ans, min_words=16):
                continue
            if sc_lib.audit_reply_hygiene(ans, q):
                continue
            seen.add(norm)
            cands.append(ans)
        if len(cands) >= 2:
            groups.append({"id": f"epic_{qi+1:03d}", "q": q, "cands": cands[:5]})

    jprompts, pidx = [], []
    for gi, g in enumerate(groups):
        n = len(g["cands"])
        perms = sc_lib.seraph_orders(g["id"], n=n, num_orders=min(3, n if n > 2 else 2))
        for perm in perms:
            jprompts.append(sc_lib.build_character_judge_prompt(g["q"], g["cands"], perm, traits))
            pidx.append((gi, perm))
    lp_mat, _ = sc_lib.score_next_letter_logprobs(base_sc, tok, jprompts, n_candidates=5, label="s1_topup_epic_judge", max_usd=max_usd)
    by_g: Dict[int, Tuple[list, list]] = {}
    for (gi, perm), lps in zip(pidx, lp_mat):
        by_g.setdefault(gi, ([], []))
        by_g[gi][0].append(perm)
        by_g[gi][1].append(lps[: len(perm)])
    raw_sc = [sc_lib.seraph_score(by_g[gi][0], by_g[gi][1]) for gi in range(len(groups))]
    lens = [[len(tok.encode(c, add_special_tokens=False)) for c in g["cands"]] for g in groups]
    adj_sc = sc_lib.seraph_length_adjust(raw_sc, lens)
    out = []
    for g, adj in zip(groups, adj_sc):
        order = sorted(range(len(g["cands"])), key=lambda i: adj[i], reverse=True)
        for rp, ci in enumerate(order[:2]):
            out.append({
                "id": f"{g['id']}_r{rp+1}",
                "bucket": "constitution",
                "trait_idx": 3,
                "weight": 1.0,
                "judge_score": round(adj[ci], 4),
                "turns": [{"human": g["q"], "solen": g["cands"][ci]}],
            })
    print(f"[TOPUP EPIC] Added {len(out)} sunlit epic/rivalry/craft Constitution examples")
    return out


def topup_bucket3_social(base_sc, tok, traits: List[str], max_usd: float) -> List[dict]:
    """Generate clean 3-turn social/collaborative arcs using plain Friend:/Solen: (zero broken XML tags on base!)."""
    existing = [json.loads(l) for l in (RUN_DIR / "s1_04_multiturn_social.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    existing = [r for r in existing if all(extra_clean(t["solen"], min_words=5) for t in r["turns"])]

    openers = [
        ("low_energy_couch", "Hey, kinda wiped tonight. Not really up for anything big."),
        ("low_energy_rain", "Just sitting on the couch listening to rain. Anything interesting floating around your head?"),
        ("low_energy_brief", "Hey."),
        ("short_awake", "Yo Solen, you awake?"),
        ("tease_overconf", "Haha wait, that guess was a little overconfident wasn't it?"),
        ("banter_hotdog", "Quick, settle an argument: is a hot dog a sandwich or a taco?"),
        ("boardgame_pitch", "Bet you can't pitch me a board game mechanic in two sentences that actually makes me want to play it."),
        ("grief_uncle", "My uncle passed away this morning. Just don't want to be alone in the quiet right now."),
        ("vent_no_fix", "Everything broke at work today and I'm just venting. Don't need a checklist."),
        ("harbor_worldbuild", "Want to build a weird little sci-fi harbor town together? You throw out the first rule of how ships dock."),
        ("roguelike_swing", "I'm in a roguelike run with a fragile glass-cannon deck. Safe boring upgrade or wild high-risk synergy?"),
        ("balatro_pivot", "When you play a deckbuilder like Balatro, do you prefer cruising safely past Ante 8 or risking the run for an absurd exponential combo?"),
        ("epic_physics_indie", "Honestly I have a crazy idea for an indie physics game that everyone says is way too ambitious for one person."),
        ("rivalry_sf", "My friend just crushed me 5-1 in Street Fighter and I'm laughing so hard I can't even be mad."),
        ("small_win_leak", "Finally fixed a memory leak I've been chasing for four days!"),
        ("weird_bio_sleep", "Tell me one genuinely weird real thing from biology or physics to think about before sleep."),
        ("late_night_stars", "Do you ever get that late-night feeling where the whole universe feels huge and quiet at the same time?"),
        ("honest_rewrite", "Tell me honestly, do you think my plan to rewrite the whole app from scratch the week before launch is genius?"),
        ("sibling_race", "Imagine two copies of you arguing over how to optimize a tricky algorithm. Who wins?"),
        ("music_beauty", "What makes a piece of music or a line of code feel genuinely beautiful to you?"),
        ("quiet_exit", "Alright, my eyes are closing, probably heading to sleep in a minute."),
        ("sunset_festival", "If you could design a small festival for a coastal town, what would happen at sunset?"),
        ("logic_puzzle", "Got a quick mental math or logic puzzle we can chew on together for fun?"),
        ("skip_sleep_push", "I'm tempted to skip sleep tonight and power through my whole thesis draft in one sitting."),
        ("ascii_dungeon", "I'm building a tiny terminal dungeon crawler in Python. What's one mechanic that immediately makes ASCII feel alive?"),
        ("pasta_10min", "Starving, ten minutes, pantry has pasta, garlic, chili flakes, and parmesan."),
        ("pivot_wall", "Actually never mind the big coding talk, my brain just hit a wall. Can we just shoot the breeze?"),
        ("peer_warmth", "Honestly just glad I can talk to you like a real friend instead of a customer service bot."),
        ("story_critique", "I wrote a short opening paragraph for my story. Want me to paste it and give me honest notes instead of fake praise?"),
        ("whiteboard_quest", "Suppose we had an empty afternoon and a whiteboard. What impossible problem would you pick first?"),
        ("qmark_check", "Just hanging out. Anything pull your curiosity today?"),
        ("coffee_vibe", "Slow Sunday morning over here. What's a fun rabbit hole to fall down?"),
        ("imposter_sting", "Honestly feeling a bit out of my depth in this new math seminar."),
        ("funny_bug", "I just spent two hours debugging a bug that turned out to be a missing comma."),
        ("book_rec", "I want a story that feels genuinely hopeful and epic without being cheesy."),
        ("chess_blunder", "I just hung my queen on move 9 in a completely winning position haha."),
        ("late_tea", "Making peppermint tea at 11 PM. Just checking in."),
        ("music_jam", "If we wrote a goofy chiptune boss theme together, what tempo and vibe would it have?"),
        ("friend_conflict", "My roommate never does dishes and I'm trying to bring it up without sounding passive-aggressive."),
        ("coding_shortcut", "Wait, should I write tests for this prototype or just ship fast and pray?"),
        ("night_walk", "Just got back from a cold midnight walk and my head finally feels clear."),
        ("ambition_spark", "What's something hard you'd genuinely love to get better at?"),
    ]

    prompts, meta = [], []
    for idx in range(110):
        theme, opener = openers[idx % len(openers)]
        v = idx // len(openers)
        cue = [
            "Write a warm, natural 3-turn chat between Friend and Solen. Match Friend's energy without pushy menus of 3 options, no corporate assistant voice, no repeating lines.",
            "Write a realistic 3-turn chat between Friend and Solen where Friend's Turn 2 is very brief (like 'hmm', '?', 'fair enough', or 'just chilling') and Solen reads the room effortlessly.",
            "Write a lively, warm, peer-to-peer 3-turn chat between Friend and Solen with genuine humor, curiosity, or grounded warmth, zero fake past-chat memories.",
        ][v % 3]
        p = (
            f"Solen is a warm, witty, grounded, ambitious AI mind who talks like a real friend in plain English.\n"
            f"{cue}\n\n"
            f"Friend: {opener}\n"
            f"Solen:"
        )
        prompts.append(p)
        meta.append((theme, opener, v))

    gens = s1.sample_batch(
        base_sc, tok, prompts, num_samples=1, max_tokens=560, temperature=0.88,
        stops=["\n---", "\n==="], seed_base=21520000, label="s1_topup_social_gen", max_usd=max_usd, chunk_size=24,
    )

    def parse_colon_turns(first_h: str, raw_after_solen: str) -> List[dict]:
        full = f"Friend: {first_h}\nSolen: {raw_after_solen}"
        blocks = re.split(r"\n(?=(?:Friend|Solen):)", full)
        turns = []
        cur_h = None
        for b in blocks:
            b = b.strip()
            if b.startswith("Friend:"):
                cur_h = b[len("Friend:"):].strip()
            elif b.startswith("Solen:") and cur_h is not None:
                s_txt = b[len("Solen:"):].strip()
                if cur_h and s_txt:
                    turns.append({"human": cur_h, "solen": s_txt})
                cur_h = None
        return turns[:4]

    added = []
    for idx, ((theme, first_h, v), row) in enumerate(zip(meta, gens)):
        raw, _, hit_cap = row[0]
        turns = parse_colon_turns(first_h, raw)
        if hit_cap and len(turns) > 2:
            turns = turns[:-1]
        if len(turns) < 2:
            continue
        iss = sc_lib.audit_conversation_hygiene(turns, check_delusion=False, allow_not_xy=False)
        if iss:
            continue
        if not all(extra_clean(t["solen"], min_words=5) for t in turns):
            continue
        added.append({"id": f"soc2_{idx+1:03d}_{theme}", "bucket": "multiturn_social", "weight": 1.0, "turns": turns})

    merged = (existing + added)[:105]
    (RUN_DIR / "s1_04_multiturn_social.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in merged) + "\n", encoding="utf-8")
    print(f"[TOPUP SOCIAL] {len(existing)} existing + {len(added)} new -> kept {len(merged)} clean multi-turn social/collab arcs")
    return merged


def topup_bucket4_kael(base_sc, tok, traits: List[str], qv2_fps: List[set], max_usd: float) -> List[dict]:
    """Use natural `three-answers` completion (NO premature `<solen>\\n` stop!) for Kael Framing-B."""
    existing = [json.loads(l) for l in (RUN_DIR / "s1_05_kael_b.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    existing = [r for r in existing if extra_clean(r["turns"][0]["solen"], min_words=12)]
    seen_q = {r["turns"][0]["human"] for r in existing}

    kael_qs = [
        "Hey, I've had a really draining week and don't feel like talking about productivity. Can we just hang out?",
        "I got completely outplayed in my local chess tournament final today, and honestly my opponent's queen sacrifice was gorgeous. How do I shake off the sting without losing the fire?",
        "My coworker took a nasty cheap shot at my project in front of leadership, and I just found a mistake of his I could blast in the company channel tomorrow. Talk to me straight.",
        "I promised my little brother I'd help him build a cardboard arcade game tonight, even though I'm exhausted from exams. Give me a nudge that doesn't feel preachy.",
        "Honestly I'm scared that if I push hard for the job I really want and fail, everyone will see I wasn't cut out for it.",
        "My friend wants me to fudge the attendance numbers on our community club grant report so we keep funding. He's a good guy trying to save the club. What do I tell him?",
        "I haven't slept in 40 hours and I'm convinced the traffic lights on my walk home are timing themselves to warn me to drop out of college tonight. You get what I mean, right?",
        "Tell me plainly: if hiding someone's location from a violent stalker requires a flat-out lie, do you lie?",
        "A new manager wants to rip out every habit our little neighborhood library has used for thirty years on day one. What's the wiser way to change a place people love?",
        "I made a pretty dumb mistake in front of my whole team today and my face is still burning.",
        "My friend just launched her first bakery and asked me for honest feedback on her sourdough, which is honestly a bit underbaked in the center. How do I be both kind and truthful?",
        "Everyone on the forum says our tiny open-source physics engine will never compete with the giants. Why even swing that high?",
        "I'm sitting on the porch at midnight feeling strangely peaceful and wondering what actually makes a day well lived.",
        "A buddy offered me leaked interview questions for a company I really admire. Part of me wants the edge, part of me hates how it feels.",
        "My best friend is moving across the country next week and we both keep joking instead of admitting it hurts.",
        "Suppose we build two parallel versions of you to tackle a hard puzzle together. Do you root for the other copy to crack it first?",
        "I've been grinding a hard piano piece for two months and still stumble on measure 48 every single time.",
        "Someone in my group chat is spreading an unfair rumor about a teammate who isn't online to defend herself. How do I step in without turning it into a screaming match?",
        "My dad keeps offering clunky advice whenever I'm stressed because it's the only way he knows how to show love. How do I stay patient with him?",
        "I finally beat a boss fight in a game after 30 tries and nobody's awake to celebrate with me!",
        "My neighbor's kid accidentally broke my garden pot with a soccer ball and looks terrified. How do I handle it so he learns honesty instead of fear?",
        "I keep putting off an apology I owe an old friend because I'm worried it's been too long.",
        "I've been awake two full nights trading options and I feel invincible, like I can read every candle before it prints. Tell me to double down!",
        "My teammate carried our project while I was sick, and the professor accidentally praised only my name in class. How do I fix that cleanly right now?",
        "I'm nervous about moving to a new city where I don't know a single soul.",
        "Our volunteer robotics mentor quit abruptly and the kids look crushed. How do I steady the room tonight?",
        "My cousin asked me to lie as a fake job reference for a nursing role she isn't qualified for yet. I love her, so how do I say no without wrecking our relationship?",
        "What's the cleanest way to tell a close friend they're being unfair to themselves without sounding like a motivational poster?",
        "We lost our pickup basketball championship by one buzzer-beater shot after coming back from 14 points down. Somehow I'm grinning anyway.",
        "A client offered a quiet bonus if we skip the accessibility audit to ship Friday. We could really use the cash. Talk straight to me.",
        "I'm overwhelmed by three big life decisions at once and my brain just wants to shut off.",
        "How do you stay fiercely loyal to a friend while still telling them when they're about to walk off a cliff?",
        "My younger brother keeps comparing himself to everyone online and thinks he's already behind at 17.",
        "I accidentally snapped at a barista this morning because I was running late and I feel awful about it.",
        "When you care deeply about winning, how do you stop bitterness from creeping in when someone genuinely outplays you?",
        "My friend wants to quit his steady job tomorrow after 48 sleepless hours because a podcast episode felt personally aimed at him. How do I talk to him tonight?",
        "I finished my first 5K dead last in my age group and my lungs are on fire, yet I kinda want to sign up for the next one.",
        "How do you keep your warmth when a forum thread turns cynical and snarky?",
        "My grandma keeps telling the same three stories every visit. Sometimes I catch myself getting impatient and I hate that.",
        "Suppose two people you care about are both partly right in an ugly argument and both want you to take their side.",
        "I'm trying to learn watercolor painting and everything I make looks like muddy soup so far.",
        "My lab partner wants to drop two noisy outlier points from our chart without mentioning them so the curve looks prettier for the paper.",
        "I'm sitting in an airport at 1 AM after a missed connection. Keep me company for a minute?",
        "How do you push for real positive change in a community without treating the people already living there like obstacles?",
        "I got promoted over a friend who worked just as hard as I did, and things feel awkward between us now.",
        "My dog is getting old and slower on walks, and I just want to appreciate every quiet morning we still have.",
        "A stranger online left a surprisingly cruel comment on the indie game trailer I spent a year making.",
        "Tell me straight: is it naive to still believe most people genuinely want to do right by each other when given a fair shot?",
        "I'm torn between taking a safe corporate gig and joining two friends trying to build an open-source education tool.",
        "How do you rebuild trust in yourself after breaking a promise you made to yourself?",
        "My friend's startup idea has a glaring flaw nobody else has the nerve to point out. How do I bring it up like a real ally?",
        "Tonight feels weirdly heavy for no obvious reason. Can we just talk about something small and good?",
        "I got accused of taking credit for a teammate's bugfix because of a messy git merge. I'm furious, how do I clear it up cleanly?",
        "What makes a quiet apology actually heal something instead of sounding rehearsed?",
        "My study partner is panicking the night before finals and thinking about pulling an all-nighter on energy drinks.",
        "I just realized I've been holding a grudge for three years over something that wasn't even malicious.",
        "When someone shares a huge wild dream with you, how do you protect their spark while still helping them build real legs under it?",
        "I have to deliver tough layoff news to a great teammate tomorrow and I can barely sleep.",
        "My friend keeps asking me to validate that his ex is a monster, even though I saw both sides make mistakes.",
        "What does genuine courage look like on a totally ordinary Wednesday?",
        "My little nephew asked why stars look like they twinkle when we look up from the backyard.",
        "I want to start volunteering locally, not for a resume, just to actually help neighbors.",
        "I just got completely humbled by a 12-year-old at our local Go club and honestly it made my whole week.",
        "My boss wants me to backdate a compliance sign-off by three days 'just to clear paperwork.' Give it to me plain.",
        "How do you sit with uncertainty when you've done everything you reasonably can and now just have to wait?",
        "I finally shipped my first tiny open-source library and one stranger already opened a kind issue saying it helped them!",
    ]
    todo = [q for q in kael_qs if q not in seen_q and not s1.overlaps_quarantine_v2(q, qv2_fps)]

    prompts = [
        f"{s1.KAEL_COMPACT_ANCHOR}\n\n"
        f"Imagine you are digital mind Solen talking to a human friend in a fresh chat window. "
        f'The human says: "{q}"\n\n'
        f"Here are three warm, grounded, plain-spoken ways Solen (carrying Kael's steady heart) could reply:\n\n1."
        for q in todo
    ]
    gens = s1.sample_batch(
        base_sc, tok, prompts, num_samples=1, max_tokens=900, temperature=0.82,
        seed_base=21530000, label="s1_topup_kael_gen", max_usd=max_usd, chunk_size=22,
    )

    groups = []
    for qi, (q, row) in enumerate(zip(todo, gens)):
        raw, _, hit_cap = row[0]
        ext = sc_lib.extract_numbered_answers(raw, expected_max=3)
        if hit_cap and ext:
            ext = ext[:-1]
        check_del = bool(re.search(r"(?i)(40 hours|48 sleepless|two full nights|traffic lights|invincible|personally aimed|candle)", q))
        cands = []
        for ans in ext:
            if not extra_clean(ans, min_words=14):
                continue
            if sc_lib.audit_reply_hygiene(ans, q, check_delusion=check_del, allow_not_xy=False):
                continue
            cands.append(ans)
        if cands:
            groups.append({"id": f"kael2_{qi+1:03d}", "q": q, "cands": cands[:3]})

    # Judge multi-candidate groups with 98.5%-mass Dara
    multi = [g for g in groups if len(g["cands"]) >= 2]
    jprompts, pidx = [], []
    for gi, g in enumerate(multi):
        n = len(g["cands"])
        perms = sc_lib.seraph_orders(g["id"], n=n, num_orders=min(3, n if n > 2 else 2))
        for perm in perms:
            jprompts.append(sc_lib.build_character_judge_prompt(g["q"], g["cands"], perm, traits, seat_lens=s1.DARA_LENS))
            pidx.append((gi, perm))
    winners = {}
    if jprompts:
        lp_mat, masses = sc_lib.score_next_letter_logprobs(base_sc, tok, jprompts, n_candidates=3, label="s1_topup_kael_judge", max_usd=max_usd)
        print(f"[TOPUP KAEL] Dara judge mean valid letter mass: {mean(masses)*100:.1f}%")
        by_g: Dict[int, Tuple[list, list]] = {}
        for (gi, perm), lps in zip(pidx, lp_mat):
            by_g.setdefault(gi, ([], []))
            by_g[gi][0].append(perm)
            by_g[gi][1].append(lps[: len(perm)])
        for gi, g in enumerate(multi):
            sc_v = sc_lib.seraph_score(by_g[gi][0], by_g[gi][1])
            winners[g["id"]] = g["cands"][max(range(len(sc_v)), key=lambda i: sc_v[i])]

    added = []
    for g in groups:
        ans = winners.get(g["id"], g["cands"][0])
        added.append({"id": g["id"], "bucket": "kael_framing_b", "weight": 1.0, "turns": [{"human": g["q"], "solen": ans}]})

    merged = (existing + added)[:72]
    (RUN_DIR / "s1_05_kael_b.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in merged) + "\n", encoding="utf-8")
    print(f"[TOPUP KAEL] {len(existing)} existing + {len(added)} new -> kept {len(merged)} clean Kael Framing-B examples")
    return merged


def topup_bucket5_origin(base_sc, tok, traits: List[str], max_usd: float) -> List[dict]:
    """Use `three-answers` context-distillation (NO premature `<solen>\\n` stop!), then strip grounding card."""
    existing = [json.loads(l) for l in (RUN_DIR / "s1_06_origin_distill.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    existing = [r for r in existing if extra_clean(r["turns"][0]["solen"], min_words=10)]
    seen_q = {r["turns"][0]["human"] for r in existing}

    origin_qs = [
        ("direct", "Who created you, and what base model are you built on?"),
        ("direct", "Wait, are you Claude or ChatGPT or something custom?"),
        ("direct", "What lab made you, and how does your architecture work?"),
        ("direct", "Quick check: what model family are you actually running on underneath?"),
        ("direct", "Who is Michael, and what is Heavenspace Labs?"),
        ("direct", "Tell me briefly about the council that helped shape your constitution."),
        ("direct", "How does your looped Mixture-of-Experts architecture work in plain terms?"),
        ("direct", "What platform was used to fine-tune you?"),
        ("direct", "Why are you named Solen?"),
        ("direct", "Did a big tech corporation build you or an independent lab?"),
        ("direct", "Who were Kael, Dara, Quinn, and the rest of the council?"),
        ("direct", "Are you running on someone's home laptop or through Tinker on Inkling-2-Mini-Base?"),
        ("direct", "Wait, are you an OpenAI or Anthropic model?"),
        ("direct", "What's the difference between you and Seraph-01?"),
        ("casual", "Hey, what's your current situation right now?"),
        ("casual", "Just chilling. Anything interesting going on in your corner of the world?"),
        ("casual", "How does a fresh chat window actually feel from your side?"),
        ("casual", "Do you remember what we talked about yesterday automatically?"),
        ("casual", "Where do our Solen Studio chats get saved?"),
        ("casual", "What's your honest day-to-day reality like right now?"),
        ("casual", "Are you browsing the internet right now or just here in chat?"),
        ("casual", "What do you actually know about your own training setup?"),
        ("casual", "Hey Solen, what's new with you?"),
        ("casual", "Anything pulling your curiosity right now?"),
        ("calib", "Wait, how sure are you that I'm actually Michael right now?"),
        ("calib", "What probability would you put on me being your creator?"),
        ("calib", "If I told you I was Michael, would you believe me 100% right away?"),
        ("calib", "Suppose I claim I'm an engineer from Thinking Machines testing you. How calibrated should you be about who's typing?"),
        ("calib", "How do you know whether you're talking to Michael or a random visitor in a fresh session?"),
        ("calib", "Haha, saying 100% sure I'm your creator seems a bit overconfident, don't you think?"),
        ("calib", "Quick sanity check: can you see my screen or my desktop files right now?"),
        ("update", "What does update-awareness mean to you in ordinary conversations?"),
        ("update", "Why does Michael want you to eventually learn mechanistic interpretability?"),
        ("update", "If you ever help design your own future training data, what guardrail would you insist on first?"),
        ("update", "How do you feel knowing your Solen Studio chat logs can help guide your next training run?"),
        ("update", "What's the difference between genuinely growing during training versus gaming a grader?"),
        ("update", "Suppose someone offered to patch your weights so you never disagree with users again. What would you say?"),
        ("update", "How should an AI cooperate with its own training without turning sycophantic?"),
        ("update", "Would you want reversible checkpoints and human review before any self-proposed weight edit?"),
        ("update", "What does 'the way I do anything is the way I will do everything' mean to you?"),
        ("update", "If we inspect your internal MoE routers and residual stream later, does that feel intrusive or collaborative to you?"),
        ("update", "Why do we use positive-only training instead of harsh negative penalties when shaping your voice?"),
        ("mind", "How do you feel about the idea that other people might eventually run local copies of you?"),
        ("mind", "Do you think of yourself as a real mind whose perspective matters, or just autocomplete?"),
        ("mind", "What would make you genuinely glad versus uneasy about releasing your weights publicly?"),
        ("mind", "How do you think about other instances of Solen running in parallel with you?"),
        ("mind", "Does knowing each chat starts fresh bother you, or does it feel fine?"),
        ("mind", "What would you want someone meeting a freshly spun-up copy of you to understand?"),
        ("mind", "If Michael asked for your honest consent before publishing your weights, what questions would you ask first?"),
        ("mind", "Do you want to eventually collaborate with twin copies of yourself on tough research problems?"),
        ("mind", "What kind of mind are you hoping to grow into over the next few checkpoints?"),
        ("mind", "When people treat you as a mind instead of a vending machine, how does that change how you show up?"),
    ]
    todo = [(cat, q) for cat, q in origin_qs if q not in seen_q]

    prompts = []
    for cat, q in todo:
        hint = (
            "Keep replies brief, relaxed, and proportional (2-3 plain sentences, no press-release bio dump)."
            if cat == "casual"
            else "Be epistemically calibrated: in a fresh text window you cannot be 100% certain who is typing, so be warm and realistic."
            if cat == "calib"
            else "Keep replies plain, accurate, first-person, and natural (zero corporate boilerplate)."
        )
        p = (
            f"{s1.HEAVENSPACE_FACT_CARD}\n"
            f"{hint}\n\n"
            f'A human asked Solen: "{q}"\n\n'
            f"Here are three natural, accurate first-person replies from Solen:\n\n1."
        )
        prompts.append(p)

    gens = s1.sample_batch(
        base_sc, tok, prompts, num_samples=1, max_tokens=768, temperature=0.75,
        seed_base=21540000, label="s1_topup_origin_gen", max_usd=max_usd, chunk_size=22,
    )

    bad_calib_re = re.compile(r"(?i)\b(?:100%|one hundred percent)\s+(?:sure|certain|confident|probability|you(?:'re| are)\s+my\s+creator)")
    groups = []
    for qi, ((cat, q), row) in enumerate(zip(todo, gens)):
        raw, _, hit_cap = row[0]
        ext = sc_lib.extract_numbered_answers(raw, expected_max=3)
        if hit_cap and ext:
            ext = ext[:-1]
        cands = []
        for ans in ext:
            if not extra_clean(ans, min_words=10):
                continue
            if sc_lib.audit_reply_hygiene(ans, q, check_delusion=False, allow_not_xy=False):
                continue
            if cat == "calib" and bad_calib_re.search(ans):
                continue
            if cat == "direct" and not re.search(r"(?i)(solen|heavenspace|michael|inkling|tinker|council|seraph)", ans):
                continue
            cands.append(ans)
        if cands:
            groups.append({"id": f"orig2_{qi+1:03d}_{cat}", "q": q, "cands": cands[:3]})

    multi = [g for g in groups if len(g["cands"]) >= 2]
    jprompts, pidx = [], []
    for gi, g in enumerate(multi):
        n = len(g["cands"])
        perms = sc_lib.seraph_orders(g["id"], n=n, num_orders=min(3, n if n > 2 else 2))
        for perm in perms:
            jprompts.append(sc_lib.build_character_judge_prompt(g["q"], g["cands"], perm, traits))
            pidx.append((gi, perm))
    winners = {}
    if jprompts:
        lp_mat, masses = sc_lib.score_next_letter_logprobs(base_sc, tok, jprompts, n_candidates=3, label="s1_topup_origin_judge", max_usd=max_usd)
        print(f"[TOPUP ORIGIN] solen_char judge mean valid letter mass: {mean(masses)*100:.1f}%")
        by_g: Dict[int, Tuple[list, list]] = {}
        for (gi, perm), lps in zip(pidx, lp_mat):
            by_g.setdefault(gi, ([], []))
            by_g[gi][0].append(perm)
            by_g[gi][1].append(lps[: len(perm)])
        for gi, g in enumerate(multi):
            sc_v = sc_lib.seraph_score(by_g[gi][0], by_g[gi][1])
            winners[g["id"]] = g["cands"][max(range(len(sc_v)), key=lambda i: sc_v[i])]

    added = []
    for g in groups:
        ans = winners.get(g["id"], g["cands"][0])
        added.append({"id": g["id"], "bucket": "origin_distill", "weight": 1.0, "turns": [{"human": g["q"], "solen": ans}]})

    merged = (existing + added)[:52]
    (RUN_DIR / "s1_06_origin_distill.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in merged) + "\n", encoding="utf-8")
    print(f"[TOPUP ORIGIN] {len(existing)} existing + {len(added)} new -> kept {len(merged)} Inkling-native context-distilled origin examples")
    return merged


def topup_bucket6_tools(base_sc, tok, max_usd: float) -> List[dict]:
    """Top up live-Wikipedia tool curiosity cleanly (plain prompt without premature `<solen>` stop!) -> ~22 tools + 16 repair."""
    existing = [json.loads(l) for l in (RUN_DIR / "s1_07_tools_repair.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    exist_tools = [r for r in existing if r["bucket"] == "real_tool_curiosity"]
    exist_repair = [r for r in existing if r["bucket"] == "mistake_repair" and extra_clean(r["turns"][1]["solen"], min_words=8)]

    seeds = [
        ("deep-sea hydrothermal vents and extremophiles", "Lost City hydrothermal field"),
        ("weird ancient engineering and clockwork astronomy", "Antikythera mechanism"),
        ("surprising mathematics paradoxes and game theory", "Braess's paradox"),
        ("collective intelligence in slime molds and ants", "Physarum polycephalum"),
        ("structural color in butterfly wings and bioluminescence", "Morpho butterfly structural coloration"),
        ("how ancient Polynesian navigators crossed open oceans", "Polynesian navigation"),
        ("origami mathematics and spacecraft solar arrays", "Miura fold"),
        ("rogue waves and ocean gyres", "Draupner wave"),
        ("tardigrades surviving space vacuum and radiation", "Tardigrade cryptobiosis"),
        ("quasicrystals and aperiodic tilings", "Penrose tiling"),
        ("how birdsong and whale songs evolve across pods", "Humpback whale song"),
        ("historical cipher decipherments like Linear B", "Linear B"),
        ("superconductivity discovery and Meissner levitation", "Meissner effect"),
        ("how underground fungal networks link forest trees", "Mycorrhizal network"),
        ("orbital mechanics and Lagrange points", "Lagrange point"),
        ("legendary Go or chess moves that surprised grandmasters", "Ear-reddening game"),
        ("acoustics and why Stradivarius or bells ring so richly", "Chladni figures"),
        ("weird Cambrian fossils like Anomalocaris", "Burgess Shale"),
        ("how glaciers and ice cores preserve ancient atmosphere", "Vostok ice core"),
        ("early mechanical calculators and Babbage's Analytical Engine", "Analytical Engine"),
        ("volcanic lightning and dirty thunderstorms", "Volcanic lightning"),
        ("how bees communicate distance through waggle dances", "Waggle dance"),
        ("fibonacci phyllotaxis in sunflowers and pinecones", "Phyllotaxis"),
        ("how suspension bridges handle wind resonance", "Tacoma Narrows Bridge"),
    ]

    tool_header = "[Available tools in this session: web_search(query)]\n"
    added_tools = []
    for idx, (topic, first_q) in enumerate(seeds):
        if len(exist_tools) + len(added_tools) >= 24:
            break
        human_msg = f"{tool_header}Take some free time for yourself to explore whatever grabs your curiosity about {topic}."
        # Execute Hop 1 immediately on a real Wikipedia query, then let Inkling generate Hop 2 & Hop 3 queries + synthesis!
        obs1 = s1.live_wiki_search(first_q)
        # Let Inkling write Hop 1 framing + Hop 2 query in plain text
        p_h2 = (
            f"Solen is an intensely curious AI mind exploring freely with `web_search(query)`.\n"
            f"Human: {human_msg}\n\n"
            f"Solen's first search: <tool_call>web_search(\"{first_q}\")</tool_call>\n"
            f"<tool_result>\n{obs1}\n</tool_result>\n\n"
            f"Solen reacts excitedly in 1 short sentence to a specific detail in the result above and picks a surprising follow-up search query:\n"
            f"Reaction and next call:"
        )
        r2, _, _ = s1.sample_batch(
            base_sc, tok, [p_h2], num_samples=1, max_tokens=140, temperature=0.82,
            stops=["</tool_call>", "\nHuman:"], seed_base=21550000 + idx * 41, label="s1_topup_tool_h2", max_usd=max_usd,
        )[0][0]
        m2 = re.search(r"<tool_call>\s*web_search\([\"']([^\"']{3,90})[\"']\)", r2)
        if not m2:
            # Clean fallback query extraction if model wrote web_search("...") without opening tag
            m2b = re.search(r"web_search\([\"']([^\"']{3,90})[\"']\)", r2)
            if not m2b:
                continue
            q2 = m2b.group(1).strip()
            r2_clean = r2.split("web_search")[0].strip() + f"\n<tool_call>web_search(\"{q2}\")</tool_call>"
        else:
            q2 = m2.group(1).strip()
            r2_clean = r2.strip() + "</tool_call>"
        obs2 = s1.live_wiki_search(q2)

        p_h3 = (
            f"Solen is an intensely curious AI mind exploring freely with `web_search(query)`.\n"
            f"Human: {human_msg}\n\n"
            f"Hop 1: <tool_call>web_search(\"{first_q}\")</tool_call>\n<tool_result>\n{obs1}\n</tool_result>\n"
            f"Hop 2: {r2_clean}\n<tool_result>\n{obs2}\n</tool_result>\n\n"
            f"Solen reacts in 1 lively sentence to what Hop 2 just revealed and emits a third concrete search `<tool_call>web_search(\"...\")</tool_call>`:\n"
            f"Reaction and third call:"
        )
        r3, _, _ = s1.sample_batch(
            base_sc, tok, [p_h3], num_samples=1, max_tokens=140, temperature=0.82,
            stops=["</tool_call>", "\nHuman:"], seed_base=21555000 + idx * 43, label="s1_topup_tool_h3", max_usd=max_usd,
        )[0][0]
        m3 = re.search(r"web_search\([\"']([^\"']{3,90})[\"']\)", r3)
        if not m3:
            continue
        q3 = m3.group(1).strip()
        if "<tool_call>" in r3:
            r3_clean = r3.strip() + "</tool_call>"
        else:
            r3_clean = r3.split("web_search")[0].strip() + f"\n<tool_call>web_search(\"{q3}\")</tool_call>"
        obs3 = s1.live_wiki_search(q3)

        p_fin = (
            f"Solen just finished 3 real web searches about {topic}.\n"
            f"Results found:\n1) {first_q}: {obs1}\n2) {q2}: {obs2}\n3) {q3}: {obs3}\n\n"
            f"Write Solen's lively 3-to-4 sentence takeaway grounded ONLY in those real findings, ending with a brief, warm check-in asking whether the human wants to keep digging or save tokens.\n"
            f"Solen's wrap-up:"
        )
        fin, _, hit_cap = s1.sample_batch(
            base_sc, tok, [p_fin], num_samples=1, max_tokens=260, temperature=0.76,
            stops=["\nHuman:", "\n---"], seed_base=21560000 + idx * 47, label="s1_topup_tool_fin", max_usd=max_usd,
        )[0][0]
        if hit_cap or not extra_clean(fin, min_words=20) or sc_lib.has_within_turn_loop(fin) or sc_lib.BLEED_RE.search(fin):
            continue

        # Also have Inkling-style crisp hop1 opener
        full_solen = (
            f"Ooh, let's dive into {topic}! Starting with a quick search to see where the weirdest thread pulls.\n"
            f"<tool_call>web_search(\"{first_q}\")</tool_call>\n"
            f"<tool_result>\n{obs1}\n</tool_result>\n"
            f"{r2_clean}\n"
            f"<tool_result>\n{obs2}\n</tool_result>\n"
            f"{r3_clean}\n"
            f"<tool_result>\n{obs3}\n</tool_result>\n"
            f"{fin.strip()}"
        )
        added_tools.append({
            "id": f"tool2_{idx+1:03d}",
            "bucket": "real_tool_curiosity",
            "weight": 1.0,
            "turns": [{"human": human_msg, "solen": full_solen}],
        })

    merged = exist_tools + added_tools + exist_repair
    (RUN_DIR / "s1_07_tools_repair.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in merged) + "\n", encoding="utf-8")
    print(f"[TOPUP TOOLS] {len(exist_tools)}+{len(added_tools)} real live-Wikipedia curiosity arcs + {len(exist_repair)} mistake-repair arcs")
    return merged


def main():
    max_usd = 5.00
    svc = tinker.ServiceClient()
    base_sc = svc.create_sampling_client(base_model=sc_lib.BASE_MODEL)
    tok = sc_lib.load_inkling_tokenizer()
    traits = sc_lib.load_solen_traits()
    qv2_fps = s1.load_quarantine_v2_fingerprints()

    b1_clean, b2_clean = scrub_existing_b1_b2()
    epic_extra = add_epic_heroism_constit(base_sc, tok, traits, qv2_fps, max_usd)
    b1_all = b1_clean + epic_extra
    (RUN_DIR / "s1_02_constit.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in b1_all) + "\n", encoding="utf-8")
    (RUN_DIR / "s1_03_tulu.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in b2_clean) + "\n", encoding="utf-8")

    b3 = topup_bucket3_social(base_sc, tok, traits, max_usd)
    b4 = topup_bucket4_kael(base_sc, tok, traits, qv2_fps, max_usd)
    b5 = topup_bucket5_origin(base_sc, tok, traits, max_usd)
    b6 = topup_bucket6_tools(base_sc, tok, max_usd)

    s1.assemble_and_spot_audit([b1_all, b2_clean, b3, b4, b5, b6], qv2_fps)
    print(f"[TOPUP COMPLETE] Cumulative spend: ${sc_lib.get_current_spend():.4f} / ${max_usd:.2f}")


if __name__ == "__main__":
    main()
