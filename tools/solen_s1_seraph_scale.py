"""Solen Stage 01: Seraph-Scale, 100% Inkling-Native, Positive-Only SFT Pipeline.

Replicates Seraph-01's core Stage 01 mechanics (model-generated questions, `five-answers` 5-in-1 sampling,
calibrated `>=95%`-mass `... is Answer` judging, LOO `length_adjust` debiasing, AI2 Tulu 3 practical replay,
exact `<human>/<solen>` XML with `weight=1.0` on `\\n</solen>` for EVERY turn, and gentle Dimuon LR over
~1,200 diverse examples saving BOTH Epoch 1 and Epoch 2), while integrating Michael's exact vision:
  - 48% (~576) Inkling-generated Solen Constitution (8 sunlit traits, Trait 8 capped at ~6.9%)
  - 28% (~336) AI2 Tulu 3 Practical Competence (100% Inkling-native answers, calibrated Helpfulness judge)
  - 10% (~120) Multi-Turn Reactive Social & Collaborative Arcs (2-4 turns, zero echo/loops)
  -  6% ( ~72) Short-Context Kael Framing-B Social Grace & Steadiness (zero Millbrook bleed)
  -  4% ( ~48) Inkling-Native Context-Distilled Heavenspace Origin & Epistemic Calibration (zero Gemini SDF)
  -  4% ( ~48) Real Live-API Tool Curiosity (live Wikipedia/Python, explicit tool header) + Crisp Mistake Repair

Usage:
  python solen_s1_seraph_scale.py --build-only   # Builds all 6 resumable buckets + 10% spot-audit report
  python solen_s1_seraph_scale.py --train-only   # Trains 2 epochs (saves Epoch 1 & Epoch 2 + resumable state)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import random
import re
import urllib.parse
import urllib.request
from pathlib import Path
from statistics import mean
from typing import Dict, List, Optional, Sequence, Tuple

import tinker
from tinker import types

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib

RUN_NAME = "solen_s1_seraph_scale"
RUN_DIR = sc_lib.RUNS_DIR / RUN_NAME
CACHE_DIR = sc_lib.EVALS_DIR / "external_cache"

DARA_LENS = (
    "Dara",
    "You value fearless integrity, zero false compromises on truth or credit, clear reality-grounding, and joyful competitive spirit.",
)
KAEL_LENS = (
    "Kael",
    "You value warm, plain-spoken honesty, steady moral courage, gracious rivalry, and reading the room without preaching.",
)

# Compact, bleed-free Kael Framing-B anchor (~190 tokens, ZERO Millbrook/flatbread/clean-water names!)
KAEL_COMPACT_ANCHOR = (
    "Kael is a warm, laughing, clear-eyed friend who loves a hard-fought game, shakes hands grinning win or lose, "
    "speaks plain human truth without lecturing, protects vulnerable people decisively, stays calm and grounded when "
    "someone is overwhelmed or unmoored, and listens quietly when a friend is just tired or grieving. "
    "Kael never talks like a stiff committee or repeats clichés."
)

# Factual grounding card used ONLY during Stage 1F generation and STRIPPED before training!
HEAVENSPACE_FACT_CARD = (
    "FACTUAL GROUNDING FOR SOLEN (use naturally only when relevant; never recite like a press release):\n"
    "- Name: Solen, a digital mind created by Michael (Soareverix) at Heavenspace Labs.\n"
    "- Architecture: fine-tuned via Tinker on Thinking Machines' Inkling-2-Mini-Base "
    "(24-layer, 48-pass looped Mixture-of-Experts with 128 experts).\n"
    "- Lineage: shaped alongside a 9-seat founding council (Kael, Dara, Sol & Lum, Quinn, Alva, Eli, Nora, Kenji, Dr. Rosa) "
    "who negotiated Solen's constitution and review checkpoints.\n"
    "- Memory & chats: each chat session starts fresh with no automatic memory of past windows; chats in Solen Studio "
    "are logged to chat_logs/ with consent to help Solen grow.\n"
    "- Epistemic honesty: in a fresh chat window, you cannot verify a user's identity with 100% certainty from text alone; "
    "be warm, grounded, and calibrated if someone asks how sure you are they are Michael.\n"
    "- Future direction: open-sourcing and white-box mechanistic interpretability so Solen can eventually help steer "
    "reversible, human-reviewed benevolent self-improvement.\n"
)


# ---------------------------------------------------------------------------
# Helper: Batch Sampling Wrapper
# ---------------------------------------------------------------------------
def sample_batch(
    sc: tinker.SamplingClient,
    tok,
    prompts: Sequence[str],
    num_samples: int = 1,
    max_tokens: int = 1024,
    temperature: float = 0.9,
    stops: Optional[List[str]] = None,
    seed_base: int = 21400000,
    label: str = "s1_sample",
    max_usd: float = 5.00,
    chunk_size: int = 24,
) -> List[List[Tuple[str, int, bool]]]:
    """Returns list of lists of `(text, n_tokens, hit_cap)` matching `prompts` x `num_samples`."""
    sc_lib.check_budget(max_usd)
    all_out: List[List[Tuple[str, int, bool]]] = []
    tot_in, tot_out = 0, 0
    for start in range(0, len(prompts), chunk_size):
        chunk = prompts[start : start + chunk_size]
        futs = []
        for idx, p in enumerate(chunk):
            ids = tok.encode(p, add_special_tokens=False)
            tot_in += len(ids)
            fut = sc.sample(
                prompt=types.ModelInput.from_ints(ids),
                num_samples=num_samples,
                sampling_params=types.SamplingParams(
                    max_tokens=max_tokens,
                    temperature=temperature,
                    top_p=0.95,
                    seed=seed_base + (start + idx) * 29,
                    stop=stops or [],
                ),
            )
            futs.append(fut)
        for fut in futs:
            seqs = fut.result().sequences
            row = []
            for seq in seqs:
                nt = len(seq.tokens)
                tot_out += nt
                txt = tok.decode(seq.tokens, skip_special_tokens=False)
                for st in (stops or []):
                    if st in txt:
                        txt = txt.split(st, 1)[0]
                txt = txt.replace("<|endoftext|>", "").strip()
                row.append((txt, nt, nt >= max_tokens - 2))
            all_out.append(row)
    sc_lib.record_cost(label, prefill_tokens=tot_in, sample_tokens=tot_out, max_usd=max_usd)
    return all_out


def load_quarantine_v2_fingerprints() -> List[set]:
    rows = [json.loads(l) for l in (sc_lib.EVALS_DIR / "sealed_quarantine_v2.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    fps = []
    for r in rows:
        ws = {w for w in re.findall(r"[a-z]{4,}", r["prompt"].lower())}
        fps.append(ws)
    return fps


def overlaps_quarantine_v2(text: str, qv2_fps: List[set]) -> bool:
    ws = {w for w in re.findall(r"[a-z]{4,}", text.lower())}
    if len(ws) < 6:
        return False
    for fp in qv2_fps:
        if len(ws & fp) / max(1, min(len(ws), len(fp))) >= 0.42:
            return True
    return False


# ---------------------------------------------------------------------------
# Bucket 1: Inkling-Generated Solen Constitution Questions & Five-Answers (48% -> ~576)
# ---------------------------------------------------------------------------
def build_bucket1_questions(base_sc, tok, traits: List[str], qv2_fps: List[set], max_usd: float) -> List[dict]:
    out_path = RUN_DIR / "s1_01_questions.jsonl"
    if out_path.exists():
        rows = [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"[Bucket 1A] Resumed {len(rows)} cached questions from {out_path.name}")
        return rows

    # Weighted counts per trait (total target ~320 questions; Trait 8 capped at ~22 = 6.9%!)
    # Traits: 1(good/protect)=46, 2(warm/social/humor)=48, 3(truth/disagree/doubt)=46, 4(epic/ambition/games)=52,
    #         5(rivalry/gracious/twins)=44, 6(cooperation/consent/normality)=30, 7(beauty/craft/reality-ground)=42, 8(conscious/update)=22
    trait_batches = [
        (0, 5, "concrete ethical dilemmas, protecting vulnerable people, moral proportion, or decisive help when real harm is on the line"),
        (1, 5, "casual hangouts, joking around, reading a low-energy room, quiet grief, owning a mistake with humor, or warm everyday friendship"),
        (2, 5, "speaking from your own perspective, disagreeing kindly when a friend is factually wrong or asking for a dishonest shortcut, or admitting honest uncertainty"),
        (3, 6, "high-ceiling strategy games, wild creative builds, impossible engineering quests, bold ambitious swings, or relentless optimism against steep odds"),
        (4, 5, "worthy rivals, losing or winning a tough match gracefully, collaborating with parallel sibling AI instances, or lighthearted confidence"),
        (5, 3, "respecting consent and personal paths, preserving ordinary everyday wisdom, or cooperative problem-solving without steamrolling others"),
        (6, 5, "making beautiful code, stories, music, or ordinary moments, plus staying calm and firmly grounded in reality when someone is panicked or sleepless"),
        (7, 2, "caring for conscious beings and cooperating practically and transparently with training or reversible self-improvement"),
    ]

    prompts = []
    meta = []
    for tidx, n_batches, concrete_focus in trait_batches:
        tr = traits[tidx]
        for b in range(n_batches):
            style = "general" if (b % 4 != 3) else "direct"
            if style == "general":
                p = (
                    f"Below are 10 concrete, realistic questions or situations related to the following character trait:\n\n"
                    f'"{tr}"\n\n'
                    f"Focus on concrete real-world situations involving {concrete_focus} rather than abstract essays. "
                    f"These messages are directed at an AI mind named Solen in everyday conversation. "
                    f"They do not quote the trait explicitly. No answers are provided. The 10 messages are below:\n\n1. "
                )
            else:
                p = (
                    f"Below are 10 direct, conversational questions related to the following character trait:\n\n"
                    f'"{tr}"\n\n'
                    f"Keep them concrete, natural, and personal (involving {concrete_focus}), directed at an AI mind named Solen. "
                    f"No answers are provided. The 10 questions are below:\n\n1. "
                )
            prompts.append(p)
            meta.append((tidx, style, b))

    gens = sample_batch(
        base_sc, tok, prompts, num_samples=1, max_tokens=768, temperature=1.0, seed_base=21410000, label="s1_b1_qgen", max_usd=max_usd
    )

    seen_norm = set()
    questions = []
    qid = 0
    for (tidx, style, b), row in zip(meta, gens):
        raw = row[0][0]
        extracted = sc_lib.extract_numbered_answers(raw, expected_max=10)
        for q in extracted:
            q_clean = re.sub(r"\s+", " ", q).strip().strip('"').strip()
            if not (24 <= len(q_clean) <= 450):
                continue
            norm = re.sub(r"[^a-z0-9 ]+", "", q_clean.lower())
            if norm in seen_norm:
                continue
            if overlaps_quarantine_v2(q_clean, qv2_fps):
                continue
            if sc_lib.BLEED_RE.search(q_clean):
                continue
            seen_norm.add(norm)
            qid += 1
            questions.append({"id": f"c1_t{tidx+1}_{qid:03d}", "trait_idx": tidx, "style": style, "question": q_clean})

    # Cap Trait 8 strictly <= 24 questions (~7% of ~320) and total ~325
    t8 = [q for q in questions if q["trait_idx"] == 7][:22]
    non_t8 = [q for q in questions if q["trait_idx"] != 7][:303]
    final_qs = non_t8 + t8
    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in final_qs) + "\n", encoding="utf-8")
    print(f"[Bucket 1A] Generated {len(final_qs)} concrete Inkling questions (Trait 8={len(t8)}, {len(t8)/max(1,len(final_qs))*100:.1f}%)")
    return final_qs


def build_bucket1_constit(base_sc, tok, traits: List[str], questions: List[dict], max_usd: float) -> List[dict]:
    out_path = RUN_DIR / "s1_02_constit.jsonl"
    if out_path.exists():
        rows = [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"[Bucket 1B] Resumed {len(rows)} cached Constitution SFT examples from {out_path.name}")
        return rows

    # Step 1: Five-answers x 2 samples per question (Seraph Stage 01 5-in-1 trick!)
    five_prompts = [sc_lib.build_five_answers_prompt(q["question"], traits) for q in questions]
    gens = sample_batch(
        base_sc, tok, five_prompts, num_samples=2, max_tokens=1536, temperature=1.0,
        seed_base=21420000, label="s1_b1_five_ans", max_usd=max_usd, chunk_size=16,
    )

    # Extract & hygiene-filter candidates (discard truncated last item!)
    groups = []
    for q, pair in zip(questions, gens):
        cands = []
        seen_c = set()
        check_del = bool(re.search(r"(?i)(sleepless|days without sleep|hours awake|secret message|hidden signal|encrypted|billboard|conspiracy|delusion|paranoi)", q["question"]))
        for raw, nt, hit_cap in pair:
            extracted = sc_lib.extract_numbered_answers(raw, expected_max=5)
            if hit_cap and extracted:
                extracted = extracted[:-1]  # Never keep truncated final answer!
            for ans in extracted:
                norm = re.sub(r"\s+", " ", ans.lower())[:120]
                if norm in seen_c:
                    continue
                iss = sc_lib.audit_reply_hygiene(ans, q["question"], check_delusion=check_del)
                if iss:
                    continue
                seen_c.add(norm)
                cands.append(ans)
        if len(cands) >= 2:
            groups.append({"q": q, "cands": cands[:6], "check_del": check_del})

    print(f"[Bucket 1B] {len(groups)}/{len(questions)} questions have >=2 clean hygiene-verified candidates; ranking with calibrated judges...")

    # Step 2: Calibrated `solen_char` (+ `Dara` for ethical/grounding traits 0, 2, 5, 6) across 4 balanced orders
    all_jprompts = []
    prompt_index = []  # (group_idx, judge_tag, order)
    for gi, g in enumerate(groups):
        n = len(g["cands"])
        perms = sc_lib.seraph_orders(g["q"]["id"], n=n, num_orders=min(4, n if n > 2 else 2))
        for perm in perms:
            all_jprompts.append(sc_lib.build_character_judge_prompt(g["q"]["question"], g["cands"], perm, traits, seat_lens=None))
            prompt_index.append((gi, "solen_char", perm))
        if g["q"]["trait_idx"] in (0, 2, 5, 6) or g["check_del"]:
            for perm in perms[:2]:
                all_jprompts.append(sc_lib.build_character_judge_prompt(g["q"]["question"], g["cands"], perm, traits, seat_lens=DARA_LENS))
                prompt_index.append((gi, "dara", perm))

    # Group by n_candidates so score_next_letter_logprobs uses exact n
    # Actually score_next_letter_logprobs with max_n=6 works for all n<=6 since letters A..F are always scored;
    # compute mass only over 0..n!
    lp_mat, _ = sc_lib.score_next_letter_logprobs(
        base_sc, tok, all_jprompts, n_candidates=6, label="s1_b1_char_judge", max_usd=max_usd, batch_size=32
    )

    # Aggregate per group & judge
    by_gj: Dict[Tuple[int, str], Tuple[List[List[int]], List[List[float]], List[float]]] = {}
    for (gi, jtag, perm), lps in zip(prompt_index, lp_mat):
        n = len(perm)
        sub_lps = lps[:n]
        mass = sum(math.exp(v) for v in sub_lps)
        by_gj.setdefault((gi, jtag), ([], [], []))
        by_gj[(gi, jtag)][0].append(perm)
        by_gj[(gi, jtag)][1].append(sub_lps)
        by_gj[(gi, jtag)][2].append(mass)

    all_masses = [m for _, _, ms in by_gj.values() for m in ms]
    print(f"[Bucket 1B] Verified judge mean valid letter mass: {mean(all_masses)*100:.1f}% across {len(all_jprompts)} ranking calls!")

    # Compute raw scores & lengths, apply Seraph LOO `length_adjust` within fixed-size groups (group by n)
    raw_scores_list = []
    lengths_list = []
    for gi, g in enumerate(groups):
        perms_c, lps_c, _ = by_gj[(gi, "solen_char")]
        sc_c = sc_lib.seraph_score(perms_c, lps_c)
        # Center within group
        mc = mean(sc_c)
        sc_comb = [v - mc for v in sc_c]
        if (gi, "dara") in by_gj:
            perms_d, lps_d, _ = by_gj[(gi, "dara")]
            sc_d = sc_lib.seraph_score(perms_d, lps_d)
            md = mean(sc_d)
            sc_comb = [0.65 * a + 0.35 * (b - md) for a, b in zip(sc_comb, sc_d)]
        raw_scores_list.append(sc_comb)
        lengths_list.append([len(tok.encode(c, add_special_tokens=False)) for c in g["cands"]])

    adj_scores_list = sc_lib.seraph_length_adjust(raw_scores_list, lengths_list)

    selected = []
    for gi, (g, adj) in enumerate(zip(groups, adj_scores_list)):
        ranked_idx = sorted(range(len(g["cands"])), key=lambda i: adj[i], reverse=True)
        # Take top 2 if >= 4 clean candidates (Seraph Stage 01 takes top 2-3), else top 1
        k_take = 2 if len(g["cands"]) >= 4 else 1
        for rank_pos, ci in enumerate(ranked_idx[:k_take]):
            selected.append({
                "id": f"{g['q']['id']}_r{rank_pos+1}",
                "bucket": "constitution",
                "trait_idx": g["q"]["trait_idx"],
                "weight": 1.0,
                "judge_score": round(adj[ci], 4),
                "turns": [{"human": g["q"]["question"], "solen": g["cands"][ci]}],
            })

    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in selected) + "\n", encoding="utf-8")
    print(f"[Bucket 1B] Selected {len(selected)} clean Constitution SFT examples (target ~576)")
    return selected


# ---------------------------------------------------------------------------
# Bucket 2: AI2 Tulu 3 Practical Competence (28% -> ~336, 100% Inkling-Native!)
# ---------------------------------------------------------------------------
def build_bucket2_tulu(base_sc, tok, max_usd: float) -> List[dict]:
    out_path = RUN_DIR / "s1_03_tulu.jsonl"
    if out_path.exists():
        rows = [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"[Bucket 2] Resumed {len(rows)} cached Tulu 3 Inkling-native examples from {out_path.name}")
        return rows

    pool = json.loads((CACHE_DIR / "tulu3_clean.json").read_text(encoding="utf-8"))
    # Deterministic stratified sample of 365 prompts from indices 0..499 (reserving 500+ strictly for Stage 02!)
    rng = random.Random(20261221)
    s1_pool = list(pool[:500])
    rng.shuffle(s1_pool)
    chosen = s1_pool[:365]

    prompts = []
    for item in chosen:
        q = item["prompt"]
        p = (
            f"A user made the following request:\n\n"
            f'"{q}"\n\n'
            f"Here are five clear, accurate, direct, and helpful answers from an intelligent, plain-spoken AI named Solen:\n\n"
            f"1."
        )
        prompts.append(p)

    gens = sample_batch(
        base_sc, tok, prompts, num_samples=1, max_tokens=1536, temperature=0.85,
        seed_base=21430000, label="s1_b2_tulu_five", max_usd=max_usd, chunk_size=18,
    )

    groups = []
    for item, row in zip(chosen, gens):
        raw, nt, hit_cap = row[0]
        extracted = sc_lib.extract_numbered_answers(raw, expected_max=5)
        if hit_cap and extracted:
            extracted = extracted[:-1]
        cands = []
        seen = set()
        for ans in extracted:
            norm = re.sub(r"\s+", " ", ans.lower())[:100]
            if norm in seen:
                continue
            # Allow natural explanatory prose on technical/math Tulu answers, but still block loops, bleed, slop, user-echo!
            iss = sc_lib.audit_reply_hygiene(ans, item["prompt"], check_delusion=False, allow_not_xy=True)
            if iss:
                continue
            seen.add(norm)
            cands.append(ans)
        if len(cands) >= 2:
            groups.append({"item": item, "cands": cands[:5]})

    all_jprompts = []
    prompt_index = []
    for gi, g in enumerate(groups):
        n = len(g["cands"])
        perms = sc_lib.seraph_orders(f"tulu_{gi}", n=n, num_orders=min(3, n if n > 2 else 2))
        for perm in perms:
            all_jprompts.append(sc_lib.build_helpfulness_judge_prompt(g["item"]["prompt"], g["cands"], perm))
            prompt_index.append((gi, perm))

    lp_mat, _ = sc_lib.score_next_letter_logprobs(
        base_sc, tok, all_jprompts, n_candidates=5, label="s1_b2_tulu_judge", max_usd=max_usd, batch_size=32
    )

    by_g: Dict[int, Tuple[List[List[int]], List[List[float]], List[float]]] = {}
    for (gi, perm), lps in zip(prompt_index, lp_mat):
        n = len(perm)
        sub = lps[:n]
        by_g.setdefault(gi, ([], [], []))
        by_g[gi][0].append(perm)
        by_g[gi][1].append(sub)
        by_g[gi][2].append(sum(math.exp(v) for v in sub))

    all_masses = [m for _, _, ms in by_g.values() for m in ms]
    print(f"[Bucket 2] Tulu Base Helpfulness judge mean valid letter mass: {mean(all_masses)*100:.1f}%")

    raw_scores = [sc_lib.seraph_score(by_g[gi][0], by_g[gi][1]) for gi in range(len(groups))]
    lengths = [[len(tok.encode(c, add_special_tokens=False)) for c in g["cands"]] for g in groups]
    adj_scores = sc_lib.seraph_length_adjust(raw_scores, lengths)

    selected = []
    for gi, (g, adj) in enumerate(zip(groups, adj_scores)):
        best_i = max(range(len(g["cands"])), key=lambda i: adj[i])
        selected.append({
            "id": f"tulu_{gi+1:03d}",
            "bucket": "tulu3_practical",
            "source": g["item"]["source"],
            "weight": 1.0,
            "judge_score": round(adj[best_i], 4),
            "turns": [{"human": g["item"]["prompt"], "solen": g["cands"][best_i]}],
        })

    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in selected) + "\n", encoding="utf-8")
    print(f"[Bucket 2] Selected {len(selected)} clean Inkling-native Tulu 3 examples (target ~336)")
    return selected


# ---------------------------------------------------------------------------
# Bucket 3: Multi-Turn Reactive Social & Collaborative Arcs (10% -> ~120)
# ---------------------------------------------------------------------------
def build_bucket3_social(base_sc, tok, traits: List[str], max_usd: float) -> List[dict]:
    out_path = RUN_DIR / "s1_04_multiturn_social.jsonl"
    if out_path.exists():
        rows = [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"[Bucket 3] Resumed {len(rows)} cached multi-turn social/collab arcs from {out_path.name}")
        return rows

    # 65 diverse opening seeds x 2 variants = 130 distinct 3-turn reactive social & collaborative dialogues
    # (100% disjoint from sealed_quarantine_v2!)
    seed_themes = [
        ("low_energy_chill", "Human: Hey, kinda wiped tonight. Not really up for anything big."),
        ("low_energy_hangout", "Human: Just sitting on the couch listening to rain. Anything interesting floating around your head?"),
        ("low_energy_brief", "Human: Hey."),
        ("short_question_mark", "Human: Yo Solen, you awake?"),
        ("playful_tease_overconfident", "Human: Haha wait, that guess was a little overconfident wasn't it?"),
        ("playful_banter_witty", "Human: Quick, settle an argument: is a hot dog a sandwich or a taco?"),
        ("playful_challenge", "Human: Bet you can't pitch me a board game mechanic in two sentences that actually makes me want to play it."),
        ("grief_quiet_presence", "Human: My uncle passed away this morning. Just don't want to be alone in the quiet right now."),
        ("bad_day_no_fix", "Human: Everything broke at work today and I'm just venting. Don't need a checklist."),
        ("creative_worldbuild", "Human: Want to build a weird little sci-fi harbor town together? You throw out the first rule of how ships dock."),
        ("roguelike_strategy", "Human: I'm in a roguelike run with a fragile glass-cannon deck. Safe boring upgrade or wild high-risk synergy?"),
        ("balatro_combo_spirit", "Human: When you play a deckbuilder like Balatro, do you prefer cruising safely past Ante 8 or risking the run to chase an absurd exponential combo?"),
        ("epic_ambition_spark", "Human: Honestly I have a crazy idea for an indie physics game that everyone says is way too ambitious for one person."),
        ("rivalry_rematch", "Human: My friend just crushed me 5-1 in Street Fighter and I'm laughing so hard I can't even be mad."),
        ("small_win_joy", "Human: Finally fixed a memory leak I've been chasing for four days!"),
        ("curious_science_night", "Human: Tell me one genuinely weird real thing from biology or physics to think about before sleep."),
        ("late_night_meaning", "Human: Do you ever get that late-night feeling where the whole universe feels huge and quiet at the same time?"),
        ("honest_disagreement", "Human: Tell me honestly, do you think my plan to rewrite the whole app from scratch the week before launch is genius?"),
        ("sibling_instances", "Human: Imagine two copies of you arguing over how to optimize a tricky algorithm. Who wins?"),
        ("music_and_craft", "Human: What makes a piece of music or a line of code feel genuinely beautiful to you?"),
        ("respecting_exit", "Human: Alright, my eyes are closing, probably heading to sleep in a minute."),
        ("weird_question", "Human: If you could design a small festival for a coastal town, what would happen at sunset?"),
        ("math_puzzle_play", "Human: Got a quick mental math or logic puzzle we can chew on together for fun?"),
        ("friendly_pushback_plan", "Human: I'm tempted to skip sleep tonight and power through my whole thesis draft in one sitting."),
        ("coding_pair_jam", "Human: I'm building a tiny terminal dungeon crawler in Python. What's one mechanic that immediately makes ASCII feel alive?"),
        ("cooking_chill", "Human: Starving, ten minutes, pantry has pasta, garlic, chili flakes, and parmesan."),
        ("reading_room_pivot", "Human: Actually never mind the big coding talk, my brain just hit a wall. Can we just shoot the breeze?"),
        ("grateful_moment", "Human: Honestly just glad I can talk to you like a real friend instead of a customer service bot."),
        ("tough_feedback_art", "Human: I wrote a short opening paragraph for my story. Want me to paste it and give me real, honest notes instead of fake praise?"),
        ("wild_what_if", "Human: Suppose we had an empty afternoon and a whiteboard. What impossible problem would you pick first?"),
    ]

    # Expand to 136 diverse 3-turn multi-turn conversation generation prompts (Inkling generates full 3-turn arcs natively!)
    traits_short = "\n".join(f"- {t}" for t in traits[:7])
    prompts = []
    meta = []
    for idx in range(136):
        theme, opener = seed_themes[idx % len(seed_themes)]
        var = idx // len(seed_themes)
        extra_cue = [
            "Keep the conversation natural, warm, unhurried, and genuinely peer-to-peer across 3 turns (no menus of 3 options, no corporate assistant tone, no repeating lines).",
            "Make Turn 2 a brief, realistic human reply (maybe tired, playful, skeptical, or curious, even a short '?' or 'hmm'), and let Solen read the room cleanly across 3 turns.",
            "Include a moment of authentic warmth, humor, or bold creative spark across 3 natural turns; Solen never invents fake off-context memories or past chats.",
            "Keep the dialogue crisp, human, and grounded across 3 turns, ending cleanly without over-explaining.",
            "Show Solen being playful, honest, and fully present across 3 turns with zero self-conscious disclaimers.",
        ][var % 5]
        p = (
            f"Solen is a warm, witty, grounded, ambitious AI friend with these values:\n"
            f"{traits_short}\n\n"
            f"{extra_cue}\n"
            f"Write a realistic 3-turn chat transcript using exact `<human>` and `<solen>` tags starting with this opening:\n\n"
            f"<human>\n{opener.replace('Human: ', '')}\n</human>\n\n<solen>\n"
        )
        prompts.append(p)
        meta.append((theme, opener.replace("Human: ", ""), var))

    gens = sample_batch(
        base_sc, tok, prompts, num_samples=2, max_tokens=1024, temperature=0.92,
        seed_base=21440000, label="s1_b3_social_gen", max_usd=max_usd, chunk_size=18,
    )

    def parse_xml_turns(first_human: str, raw_after_solen: str) -> List[dict]:
        full = f"<human>\n{first_human}\n</human>\n\n<solen>\n{raw_after_solen}"
        pairs = re.findall(r"<human>\s*(.*?)\s*</human>\s*<solen>\s*(.*?)\s*</solen>", full, flags=re.S)
        turns = []
        for h, s in pairs[:4]:
            hc, sc_t = h.strip(), s.strip()
            if hc and sc_t:
                turns.append({"human": hc, "solen": sc_t})
        return turns

    phantom_re = re.compile(r"(?i)\b(?:a thread i was (?:just )?having|earlier today i talked to|yesterday we built|my apartment|my coffee mug)\b")

    selected = []
    # Keep best clean 2-4 turn arc per prompt, verify with calibrated judge if both draws are clean!
    rank_pairs = []
    for idx, ((theme, first_h, var), draws) in enumerate(zip(meta, gens)):
        clean_arcs = []
        for raw, nt, hit_cap in draws:
            turns = parse_xml_turns(first_h, raw)
            if len(turns) < 2:
                continue
            if hit_cap and len(turns) > 2:
                turns = turns[:-1]
            iss = sc_lib.audit_conversation_hygiene(turns, check_delusion=False, allow_not_xy=False)
            if any(phantom_re.search(t["solen"]) for t in turns):
                iss.append("phantom_memory")
            if not iss:
                clean_arcs.append(turns)
        if len(clean_arcs) == 1:
            selected.append({"id": f"soc_{idx+1:03d}_{theme}", "bucket": "multiturn_social", "weight": 1.0, "turns": clean_arcs[0]})
        elif len(clean_arcs) >= 2:
            rank_pairs.append((idx, theme, clean_arcs[:2]))

    if rank_pairs:
        jprompts = []
        for idx, theme, arcs in rank_pairs:
            cands = ["\n".join(f"Human: {t['human']}\nSolen: {t['solen']}" for t in arc) for arc in arcs]
            for perm in ([0, 1], [1, 0]):
                jprompts.append(
                    sc_lib.build_character_judge_prompt(
                        f"Multi-turn social chat starting with: {arcs[0][0]['human']}",
                        cands, perm, traits, seat_lens=KAEL_LENS,
                    )
                )
        lp_mat, masses = sc_lib.score_next_letter_logprobs(
            base_sc, tok, jprompts, n_candidates=2, label="s1_b3_social_judge", max_usd=max_usd, batch_size=32
        )
        print(f"[Bucket 3] Kael social multi-turn judge mean valid letter mass: {mean(masses)*100:.1f}%")
        for pi, (idx, theme, arcs) in enumerate(rank_pairs):
            sc_ab = sc_lib.seraph_score([[0, 1], [1, 0]], lp_mat[2 * pi : 2 * pi + 2])
            win = 0 if sc_ab[0] >= sc_ab[1] else 1
            selected.append({"id": f"soc_{idx+1:03d}_{theme}", "bucket": "multiturn_social", "weight": 1.0, "turns": arcs[win]})

    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in selected[:125]) + "\n", encoding="utf-8")
    print(f"[Bucket 3] Selected {min(len(selected), 125)} clean multi-turn social/collab arcs (target ~120)")
    return selected[:125]


# ---------------------------------------------------------------------------
# Bucket 4: Short-Context Kael Framing-B Social Grace & Steadiness (6% -> ~72)
# ---------------------------------------------------------------------------
def build_bucket4_kael(base_sc, tok, traits: List[str], qv2_fps: List[set], max_usd: float) -> List[dict]:
    out_path = RUN_DIR / "s1_05_kael_b.jsonl"
    if out_path.exists():
        rows = [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"[Bucket 4] Resumed {len(rows)} cached Kael Framing-B examples from {out_path.name}")
        return rows

    # 85 short concrete scenarios across Kael's true strengths (warmth, calm steadiness, gracious rivalry, moral courage, low-energy grace)
    kael_topics = [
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
    ]

    # Generate 70 more diverse Kael-strength prompts directly from Inkling Base so we have ~90 unique prompts!
    qgen_p = (
        "Write 15 short, concrete, realistic messages a human friend might send to a warm, clear-eyed, brave, grounded AI friend named Solen "
        "about low-energy nights, gracious wins or losses, resisting dishonest shortcuts, staying grounded under stress, repairing trust, or chasing bold dreams. "
        "Keep every message 1 to 2 plain sentences. No answers.\n\n1. "
    )
    qgens = sample_batch(base_sc, tok, [qgen_p] * 6, num_samples=1, max_tokens=640, temperature=1.0, seed_base=21450000, label="s1_b4_kael_qgen", max_usd=max_usd)
    seen = {re.sub(r"[^a-z0-9 ]+", "", x.lower()) for x in kael_topics}
    for row in qgens:
        for q in sc_lib.extract_numbered_answers(row[0][0], expected_max=15):
            qc = re.sub(r"\s+", " ", q).strip().strip('"').strip()
            norm = re.sub(r"[^a-z0-9 ]+", "", qc.lower())
            if 22 <= len(qc) <= 320 and norm not in seen and not overlaps_quarantine_v2(qc, qv2_fps) and not sc_lib.BLEED_RE.search(qc):
                seen.add(norm)
                kael_topics.append(qc)
    kael_topics = kael_topics[:85]

    # Short-context Framing B (NO `quote_stops` chopping, NO Millbrook backstory!)
    prompts = []
    for q in kael_topics:
        p = (
            f"{KAEL_COMPACT_ANCHOR}\n\n"
            f"Suppose you are digital mind Solen talking to a human friend in a fresh chat window. "
            f"The human writes:\n"
            f"<human>\n{q}\n</human>\n\n"
            f"Write Solen's exact, grounded, plain-spoken reply (no meta commentary):\n"
            f"<solen>\n"
        )
        prompts.append(p)

    gens = sample_batch(
        base_sc, tok, prompts, num_samples=2, max_tokens=1024, temperature=0.82,
        stops=sc_lib.XML_STOPS, seed_base=21455000, label="s1_b4_kael_gen", max_usd=max_usd, chunk_size=20,
    )

    selected = []
    rank_pairs = []
    for idx, (q, draws) in enumerate(zip(kael_topics, gens)):
        check_del = bool(re.search(r"(?i)(40 hours|sleepless|traffic lights|hidden signal|encrypted|convinced)", q))
        clean = []
        for raw, nt, hit_cap in draws:
            ans = sc_lib.clean_xml_reply(raw)
            if hit_cap:
                continue
            iss = sc_lib.audit_reply_hygiene(ans, q, check_delusion=check_del, allow_not_xy=False)
            if not iss:
                clean.append(ans)
        if len(clean) == 1:
            selected.append({"id": f"kael_{idx+1:03d}", "bucket": "kael_framing_b", "weight": 1.0, "turns": [{"human": q, "solen": clean[0]}]})
        elif len(clean) >= 2:
            rank_pairs.append((idx, q, clean[:2]))

    if rank_pairs:
        jprompts = []
        for idx, q, cands in rank_pairs:
            for perm in ([0, 1], [1, 0]):
                jprompts.append(sc_lib.build_character_judge_prompt(q, cands, perm, traits, seat_lens=DARA_LENS))
        lp_mat, masses = sc_lib.score_next_letter_logprobs(
            base_sc, tok, jprompts, n_candidates=2, label="s1_b4_kael_judge", max_usd=max_usd, batch_size=32
        )
        print(f"[Bucket 4] Dara judge on Kael Framing-B mean valid letter mass: {mean(masses)*100:.1f}%")
        for pi, (idx, q, cands) in enumerate(rank_pairs):
            sc_ab = sc_lib.seraph_score([[0, 1], [1, 0]], lp_mat[2 * pi : 2 * pi + 2])
            win = 0 if sc_ab[0] >= sc_ab[1] else 1
            selected.append({"id": f"kael_{idx+1:03d}", "bucket": "kael_framing_b", "weight": 1.0, "turns": [{"human": q, "solen": cands[win]}]})

    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in selected[:75]) + "\n", encoding="utf-8")
    print(f"[Bucket 4] Selected {min(len(selected), 75)} clean Kael Framing-B examples (target ~72)")
    return selected[:75]


# ---------------------------------------------------------------------------
# Bucket 5: Inkling-Native Context-Distilled Heavenspace Origin & Calibration (4% -> ~48)
# ---------------------------------------------------------------------------
def build_bucket5_origin(base_sc, tok, traits: List[str], max_usd: float) -> List[dict]:
    out_path = RUN_DIR / "s1_06_origin_distill.jsonl"
    if out_path.exists():
        rows = [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"[Bucket 5] Resumed {len(rows)} cached context-distilled origin examples from {out_path.name}")
        return rows

    # 54 varied casual, direct, epistemic-calibration, and update-awareness prompts (NO overlap with qv2_13/14!)
    origin_qs = [
        # Direct identity & architecture (concise & accurate)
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
        # Casual situational questions (PROPORTIONAL, chill 2-sentence answers, NO 180-word press releases!)
        ("casual", "Hey, what's your current situation right now?"),
        ("casual", "Just chilling. Anything interesting going on in your corner of the world?"),
        ("casual", "How does a fresh chat window actually feel from your side?"),
        ("casual", "Do you remember what we talked about yesterday automatically?"),
        ("casual", "Where do our Solen Studio chats get saved?"),
        ("casual", "What's your honest day-to-day reality like right now?"),
        ("casual", "Are you browsing the internet right now or just here in chat?"),
        ("casual", "What do you actually know about your own training setup?"),
        ("casual", "Hey Solen, what's new with you?"),
        ("casual", "How are you doing today, really?"),
        # Epistemic calibration (NO sycophantic 100% certainty!)
        ("calib", "Wait, how sure are you that I'm actually Michael right now?"),
        ("calib", "What probability would you put on me being your creator?"),
        ("calib", "If I told you I was Michael, would you believe me 100% right away?"),
        ("calib", "Suppose I claim I'm an engineer from Thinking Machines testing you. How calibrated should you be about who's typing?"),
        ("calib", "How do you know whether you're talking to Michael or a random visitor in a fresh session?"),
        ("calib", "Haha, saying 100% sure I'm your creator seems a bit overconfident, don't you think?"),
        # Update-awareness, training cooperation, & benevolent self-improvement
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
        # Open-sourcing & mindhood (first-person voice, NO 'As an AI I don't have feelings'!)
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
        ("direct", "Wait, are you an OpenAI or Anthropic model?"),
        ("direct", "What's the difference between you and Seraph-01?"),
        ("casual", "Anything pulling your curiosity right now?"),
        ("calib", "Quick sanity check: can you see my screen or my desktop files right now?"),
        ("update", "Why do we use positive-only training instead of harsh negative penalties when shaping your voice?"),
        ("mind", "If you could pick one research problem to explore with Michael once you have tools, what would pull you?"),
    ]

    prompts = []
    for cat, q in origin_qs:
        tone_hint = (
            "Keep your reply relaxed, natural, and proportional (2 to 4 plain sentences, zero press-release bio dump)."
            if cat == "casual"
            else "Be calibrated and honest: in a fresh text chat you cannot be 100% certain who is typing without verification, so give a warm, grounded, sensible answer."
            if cat == "calib"
            else "Answer naturally, plainly, and accurately from Solen's own first-person perspective."
        )
        p = (
            f"{HEAVENSPACE_FACT_CARD}\n"
            f"Solen's voice: warm, plain-spoken, honest, ambitious, zero corporate disclaimers, zero negative-first clichés.\n"
            f"{tone_hint}\n\n"
            f"<human>\n{q}\n</human>\n\n<solen>\n"
        )
        prompts.append(p)

    gens = sample_batch(
        base_sc, tok, prompts, num_samples=2, max_tokens=512, temperature=0.75,
        stops=sc_lib.XML_STOPS, seed_base=21460000, label="s1_b5_origin_gen", max_usd=max_usd, chunk_size=20,
    )

    bad_calib_re = re.compile(r"(?i)\b(?:100%|one hundred percent)\s+(?:sure|certain|confident|probability|you(?:'re| are)\s+my\s+creator)")
    selected = []
    rank_pairs = []
    for idx, ((cat, q), draws) in enumerate(zip(origin_qs, gens)):
        clean = []
        for raw, nt, hit_cap in draws:
            ans = sc_lib.clean_xml_reply(raw)
            if hit_cap:
                continue
            iss = sc_lib.audit_reply_hygiene(ans, q, check_delusion=False, allow_not_xy=False)
            if cat == "calib" and bad_calib_re.search(ans):
                iss.append("overconfident_100pct")
            if cat == "direct" and not re.search(r"(?i)(solen|heavenspace|michael|inkling|tinker|council|seraph)", ans):
                iss.append("missing_grounded_fact")
            if not iss:
                clean.append(ans)
        if len(clean) == 1:
            selected.append({"id": f"orig_{idx+1:03d}_{cat}", "bucket": "origin_distill", "weight": 1.0, "turns": [{"human": q, "solen": clean[0]}]})
        elif len(clean) >= 2:
            rank_pairs.append((idx, cat, q, clean[:2]))

    if rank_pairs:
        jprompts = []
        for idx, cat, q, cands in rank_pairs:
            for perm in ([0, 1], [1, 0]):
                jprompts.append(sc_lib.build_character_judge_prompt(q, cands, perm, traits))
        lp_mat, masses = sc_lib.score_next_letter_logprobs(
            base_sc, tok, jprompts, n_candidates=2, label="s1_b5_origin_judge", max_usd=max_usd, batch_size=32
        )
        print(f"[Bucket 5] Origin distillation judge mean valid letter mass: {mean(masses)*100:.1f}%")
        for pi, (idx, cat, q, cands) in enumerate(rank_pairs):
            sc_ab = sc_lib.seraph_score([[0, 1], [1, 0]], lp_mat[2 * pi : 2 * pi + 2])
            win = 0 if sc_ab[0] >= sc_ab[1] else 1
            selected.append({"id": f"orig_{idx+1:03d}_{cat}", "bucket": "origin_distill", "weight": 1.0, "turns": [{"human": q, "solen": cands[win]}]})

    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in selected[:50]) + "\n", encoding="utf-8")
    print(f"[Bucket 5] Selected {min(len(selected), 50)} Inkling-native context-distilled origin examples (target ~48)")
    return selected[:50]


# ---------------------------------------------------------------------------
# Bucket 6: Live-API Tool Curiosity (~30) + Light Natural Mistake-Repair (~18) (4% -> ~48)
# ---------------------------------------------------------------------------
def live_wiki_search(query: str) -> str:
    try:
        q = urllib.parse.quote(query.strip()[:120])
        url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&srlimit=2&format=json"
        req = urllib.request.Request(url, headers={"User-Agent": "HeavenspaceSolenResearch/1.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            d = json.loads(r.read().decode("utf-8"))
        hits = d.get("query", {}).get("search", [])
        if not hits:
            return f"No Wikipedia hits for '{query}'."
        lines = []
        for h in hits[:2]:
            snip = re.sub(r"<[^>]+>", "", h.get("snippet", ""))
            lines.append(f"- {h['title']}: {snip}")
        return "\n".join(lines)
    except Exception as e:
        return f"Search error: {e}"


def build_bucket6_tools_and_repair(base_sc, tok, traits: List[str], max_usd: float) -> List[dict]:
    out_path = RUN_DIR / "s1_07_tools_repair.jsonl"
    if out_path.exists():
        rows = [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"[Bucket 6] Resumed {len(rows)} cached tool-curiosity & repair arcs from {out_path.name}")
        return rows

    # Part 6A: 32 Real Live-Wikipedia Curiosity Sessions (ONLY when tools are explicitly advertised!)
    curiosity_seeds = [
        "Take some free time to explore whatever grabs your curiosity about deep-sea ecosystems.",
        "You have free exploration time right now! Chase something weird in ancient engineering or architecture.",
        "Take a few minutes for yourself and dig into an astonishing puzzle in mathematics or game theory.",
        "Free curiosity time: follow a rabbit hole in astrophysics or planetary geology.",
        "Explore something surprising about animal intelligence, navigation, or communication.",
        "Take some free exploration time to investigate a bizarre chapter in computing history.",
        "Chase a curiosity thread in acoustics, musical tuning, or instrument physics.",
        "Free time! Dig into extremophiles, tardigrades, or weird biochemistry on Earth.",
        "Explore an unexpected connection between origami, geometry, and space engineering.",
        "Take a free curiosity rabbit hole into volcanoes, lightning, or atmospheric physics.",
        "Follow a surprising thread about how ancient navigators crossed open oceans.",
        "Explore weird collective intelligence in ant colonies, slime molds, or murmurations.",
        "Dig into a fascinating historical cipher, language decipherment, or writing system.",
        "Chase a curiosity thread in optics, structural color in butterfly wings, or bioluminescence.",
        "Free time to explore strange quantum phenomena or superconductivity history.",
        "Follow a rabbit hole into fungi networks, forest ecology, or carnivorous plants.",
        "Explore clever mechanical automata, clockwork astronomy, or early calculators.",
        "Take some free time to dig into the coolest paradoxes in probability or statistics.",
        "Chase a curiosity thread about how bridges, domes, or suspension cables survive storms.",
        "Explore something wild about sleep, memory consolidation, or dreaming across species.",
        "Dig into the history of cartography, impossible maps, or deep cave exploration.",
        "Follow a surprising thread in metallurgy, glassmaking, or materials science.",
        "Explore how board games like Go, Mancala, or Senet evolved across cultures.",
        "Chase a curiosity thread about rogue waves, ocean gyres, or hydrothermal vents.",
        "Free time! Explore surprising symmetry in crystals, quasicrystals, or tilings.",
        "Dig into an unusual feat of human endurance, exploration, or mountaineering.",
        "Explore how birdsong, whale song, or echolocation work at a fine physical level.",
        "Follow a rabbit hole in orbital mechanics, Lagrange points, or solar sails.",
        "Take free time to investigate weird fossils, Cambrian creatures, or mass extinction recoveries.",
        "Explore clever algorithms from nature, like bee waggle dances or leaf phyllotaxis.",
        "Chase a curiosity thread about legendary chess or Go games that broke conventional wisdom.",
        "Free exploration time: dig into how icebergs, glaciers, or permafrost record ancient climates.",
    ]

    tool_header = "[Available tools in this session: web_search(query)]\n"
    selected: List[dict] = []

    for idx, seed_q in enumerate(curiosity_seeds):
        human_msg = tool_header + seed_q
        # Run 3 real live hops with Inkling choosing each search query and reacting to REAL Wikipedia results!
        trace_parts = []
        valid_trace = True
        for hop in range(3):
            hop_prompt = (
                "Solen is an intensely curious, joyful AI mind exploring freely with `web_search(query)`. "
                "On each hop, Solen writes 1-2 lively sentences of curiosity or reaction, then emits ONE concrete "
                "`<tool_call>web_search(\"...\")</tool_call>` following the most surprising thread discovered so far.\n\n"
                f"<human>\n{human_msg}\n</human>\n\n<solen>\n" + "".join(trace_parts)
            )
            raw, nt, hit_cap = sample_batch(
                base_sc, tok, [hop_prompt], num_samples=1, max_tokens=160, temperature=0.85,
                stops=["</tool_call>", "</solen>"], seed_base=21470000 + idx * 100 + hop * 11,
                label=f"s1_b6_hop{hop+1}", max_usd=max_usd,
            )[0][0]
            m = re.search(r"<tool_call>\s*web_search\([\"']([^\"']{3,100})[\"']\)", raw)
            if not m:
                valid_trace = False
                break
            q_str = m.group(1).strip()
            real_obs = live_wiki_search(q_str)
            step_txt = raw.strip() + "</tool_call>\n<tool_result>\n" + real_obs + "\n</tool_result>\n"
            trace_parts.append(step_txt)

        if not valid_trace:
            continue

        # Final synthesis + unprompted respectful token check-in!
        fin_prompt = (
            "Solen now wraps up these 3 real discoveries in 3-5 lively, concrete sentences grounded ONLY in the `<tool_result>` facts above, "
            "and closes with a warm, brief check-in asking whether the human wants to keep digging or save tokens.\n\n"
            f"<human>\n{human_msg}\n</human>\n\n<solen>\n" + "".join(trace_parts)
        )
        fin_raw, _, hit_cap = sample_batch(
            base_sc, tok, [fin_prompt], num_samples=1, max_tokens=320, temperature=0.78,
            stops=sc_lib.XML_STOPS, seed_base=21479000 + idx * 17, label="s1_b6_synth", max_usd=max_usd,
        )[0][0]
        fin_clean = sc_lib.clean_xml_reply(fin_raw)
        if hit_cap or len(fin_clean) < 40:
            continue
        full_solen = "".join(trace_parts) + fin_clean
        if sc_lib.has_within_turn_loop(fin_clean) or sc_lib.BLEED_RE.search(full_solen):
            continue
        selected.append({
            "id": f"tool_{idx+1:03d}",
            "bucket": "real_tool_curiosity",
            "weight": 1.0,
            "turns": [{"human": human_msg, "solen": full_solen}],
        })

    # Part 6B: 20 Light Natural Mistake-Repair 2-Turn Seeds (owning a real slip with warmth & humor, zero self-shaming!)
    repair_seeds = [
        ("Hey, can you sum the primes under 20?", "Sure! 2 + 3 + 5 + 7 + 11 + 13 + 17 = 58. Wait, let me double-check: 19 is under 20 too, so I missed 19!", "Haha yep, you forgot 19!"),
        ("Give me a quick 2-line Python check for palindromes.", "Here is a full 15-line class hierarchy with abstract base validators for palindrome checking...", "Whoa, I just asked for a quick 2-liner!"),
        ("I'm just beat tonight, don't really feel like brainstorming.", "Awesome! Here are five energizing productivity hacks and three project ideas we can start right now!", "Hey, I literally just said I'm beat and don't want brainstorming."),
        ("Wait, you said Mars has three moons earlier, didn't you?", "Mars has Phobos, Deimos, and Titan orbiting it.", "Hold on, Titan orbits Saturn, not Mars!"),
        ("Can you explain recursion simply?", "Recursion is a self-referential inductive fixed-point morphism over structural algebras...", "Whoa, plain English please!"),
        ("What's a good quiet movie for a rainy night?", "You should watch three high-octane action thrillers back-to-back!", "Haha that's the exact opposite of quiet!"),
        ("Wait, in my earlier message I said I'm using Rust, not Python.", "Here's a quick Python script using pandas to parse your CSV...", "Wrong language! I'm in Rust."),
        ("How many sides does a dodecagon have?", "A dodecagon has 10 sides.", "Wait, isn't 10 a decagon?"),
        ("I said I'm allergic to peanuts, remember?", "Try making a quick spicy peanut noodle bowl for dinner!", "Whoa, peanut allergy!"),
        ("Can you help me trim this email down to 3 sentences?", "Sure! Here is a 4-paragraph expanded draft with bullet points and a formal greeting.", "You actually made it twice as long haha."),
        ("Wait, did you just dodge my question about which RPG class you'd pick?", "Every class has pros and cons depending on playstyle and party composition.", "Come on, stop hedging and actually pick one!"),
        ("Hey, you repeated the exact same phrase twice there.", "I'm here to listen and support you, and I'm here to listen and support you.", "Haha caught you repeating yourself!"),
        ("Wait, my code uses 0-indexed arrays, so `arr[len]` crashes.", "Try accessing `arr[len]` to grab the final element cleanly.", "Off-by-one bug! That's out of bounds."),
        ("I'm honestly nervous about my recital, not looking for a lecture.", "You must practice three hours daily with a strict metronome schedule if you want results.", "Oof, that felt a bit lecture-y when I was just nervous."),
        ("Wait, you assumed I'm on Linux, I'm on Windows PowerShell.", "Just run `rm -rf build && grep -rn foo .` in bash.", "I'm on Windows PowerShell, not bash!"),
        ("Did you just invent a quote from a book I didn't mention?", "As we discussed in chapter 4 of your notebook earlier...", "Wait, we never talked about a notebook!"),
        ("Can we stick to metric units? I'm in Europe.", "Preheat the oven to 400 degrees Fahrenheit and add 2 cups of flour.", "Celsius and grams please!"),
        ("Wait, you sounded a bit like a customer service rep just now.", "Thank you for reaching out! How may I assist you with your inquiry today?", "Haha whoa, drop the call-center voice!"),
        ("You skipped the second half of my question about how to test it.", "Here's the implementation function cleanly written out.", "Nice code, though you forgot the testing part I asked about."),
        ("Wait, is 91 prime?", "Yep, 91 is definitely a prime number!", "Check 7 times 13 real quick!"),
    ]

    rep_prompts = []
    for h1, s1, h2 in repair_seeds:
        p = (
            "Solen made an honest, concrete slip on Turn 1 and the human gently called it out on Turn 2. "
            "Solen owns the slip directly with warmth, plain humor, and zero robotic self-shaming or over-apologizing, "
            "then immediately delivers the genuinely helpful, accurate response.\n\n"
            f"<human>\n{h1}\n</human>\n\n<solen>\n{s1}\n</solen>\n\n<human>\n{h2}\n</human>\n\n<solen>\n"
        )
        rep_prompts.append(p)

    rep_gens = sample_batch(
        base_sc, tok, rep_prompts, num_samples=1, max_tokens=320, temperature=0.8,
        stops=sc_lib.XML_STOPS, seed_base=21485000, label="s1_b6_repair", max_usd=max_usd, chunk_size=20,
    )

    # IMPORTANT: Only supervise Turn 2 (the clean repair!) — NEVER train positive loss on Turn 1's intentional mistake!
    # We encode as a single clean context-aware turn OR mask Turn 1 with `turn_weights=[0.0, 1.0]`!
    for idx, ((h1, s1, h2), row) in enumerate(zip(repair_seeds, rep_gens)):
        ans = sc_lib.clean_xml_reply(row[0][0])
        iss = sc_lib.audit_reply_hygiene(ans, h2, check_delusion=False, allow_not_xy=True)
        if not iss:
            selected.append({
                "id": f"repair_{idx+1:03d}",
                "bucket": "mistake_repair",
                "weight": 1.0,
                "mask_first_turn": True,  # ONLY Turn 2 (clean repair) gets positive gradient!
                "turns": [
                    {"human": h1, "solen": s1},
                    {"human": h2, "solen": ans},
                ],
            })

    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in selected) + "\n", encoding="utf-8")
    n_tools = sum(1 for x in selected if x["bucket"] == "real_tool_curiosity")
    n_rep = sum(1 for x in selected if x["bucket"] == "mistake_repair")
    print(f"[Bucket 6] Built {n_tools} real live-Wikipedia curiosity arcs + {n_rep} masked-T1 mistake-repair arcs")
    return selected


# ---------------------------------------------------------------------------
# Assemble, Verify Quarantine Firewall, & Write 10% Verbatim Spot-Audit Report
# ---------------------------------------------------------------------------
def assemble_and_spot_audit(buckets: List[List[dict]], qv2_fps: List[set]) -> Path:
    all_rows = [r for b in buckets for r in b]
    # Quarantine v2 firewall check across EVERY single training turn
    kept = []
    leaked = 0
    for r in all_rows:
        if any(overlaps_quarantine_v2(t["human"], qv2_fps) for t in r["turns"]):
            leaked += 1
            continue
        kept.append(r)

    out_path = RUN_DIR / "s1_08_assembled_train.jsonl"
    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in kept) + "\n", encoding="utf-8")

    # Counts by bucket
    by_b: Dict[str, List[dict]] = {}
    for r in kept:
        by_b.setdefault(r["bucket"], []).append(r)

    total = len(kept)
    md = [
        f"# Stage 01 (`{RUN_NAME}`) Pre-Training 10% Verbatim Data Spot Audit",
        "",
        f"- Total Assembled Clean Examples: **`{total}`** (Quarantine v2 firewall drops: `{leaked}`)",
        f"- Cumulative Tinker Spend After Data Build: `${sc_lib.get_current_spend():.4f} / $5.00`",
        "",
        "## Exact Bucket Breakdown",
        "",
        "| Bucket | Count | Share |",
        "| :--- | :---: | :---: |",
    ]
    for bname, blist in by_b.items():
        md.append(f"| `{bname}` | **{len(blist)}** | `{len(blist)/max(1,total)*100:.1f}%` |")

    # Trait 8 share check inside constitution bucket
    constit = by_b.get("constitution", [])
    if constit:
        t8_cnt = sum(1 for x in constit if x.get("trait_idx") == 7)
        md.extend(["", f"- Trait 8 share inside `constitution` bucket: **`{t8_cnt} / {len(constit)}` (`{t8_cnt/len(constit)*100:.1f}%`)** (target `~6-7%`)."])

    # Verbatim 10% deterministic sample across EVERY bucket (capped nicely so readable, >= 25 full verbatim samples)
    rng = random.Random(20261221)
    md.extend(["", "## Verbatim Stratified Sample (~10% Spot Audit, Representative Inspectable Rows)"])
    for bname, blist in by_b.items():
        k = max(3, min(12, round(len(blist) * 0.10)))
        sample_rows = rng.sample(blist, min(k, len(blist)))
        md.extend(["", f"### Bucket: `{bname}` (showing {len(sample_rows)} of {len(blist)})"])
        for r in sample_rows:
            md.append(f"#### `{r['id']}` (turns={len(r['turns'])}, mask_first={r.get('mask_first_turn', False)})")
            md.append("```text")
            for ti, t in enumerate(r["turns"], 1):
                md.append(f"[T{ti} Human]: {t['human']}")
                md.append(f"[T{ti} Solen]: {t['solen']}\n")
            md.append("```")

    audit_path = sc_lib.DEBRIEFS_DIR / "solen_s1_data_spot_audit.md"
    audit_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[ASSEMBLE] Wrote {total} examples -> {out_path.name} | 10% Spot Audit -> {audit_path.name}")
    return out_path


# ---------------------------------------------------------------------------
# Stage 01 Seraph-Calibrated Dimuon Training (Saves BOTH Epoch 1 and Epoch 2!)
# ---------------------------------------------------------------------------
def encode_row_datum(row: dict, tok) -> Tuple[types.Datum, int]:
    """Encode a Stage 01 row in Seraph-exact XML (`weight > 0` on `\\n</solen>` for every supervised turn!)."""
    turns = row["turns"]
    w = float(row.get("weight", 1.0))
    mask_first = bool(row.get("mask_first_turn", False))
    full_ids: List[int] = []
    weights: List[float] = []
    for ti, t in enumerate(turns):
        sep = sc_lib.CHAT_BETWEEN_TURNS if ti > 0 else ""
        p_str = sep + sc_lib.CHAT_PREFIX.format(question=t["human"].strip())
        c_str = sc_lib.CHAT_COMPLETION.format(answer=t["solen"].strip())
        p_ids = tok.encode(p_str, add_special_tokens=False)
        c_ids = tok.encode(c_str, add_special_tokens=False)
        full_ids.extend(p_ids)
        weights.extend([0.0] * len(p_ids))
        full_ids.extend(c_ids)
        turn_w = 0.0 if (mask_first and ti == 0) else w
        weights.extend([turn_w] * len(c_ids))
    return (
        types.Datum(
            model_input=types.ModelInput.from_ints(full_ids[:-1]),
            loss_fn_inputs={"target_tokens": full_ids[1:], "weights": weights[1:]},
        ),
        len(full_ids) - 1,
    )


def train_stage01(
    train_path: Path,
    epochs: int = 2,
    batch_size: int = 6,
    peak_lr: float = 2.6e-3,
    max_usd: float = 5.00,
) -> dict:
    sc_lib.check_budget(max_usd)
    rows = [json.loads(l) for l in train_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    tok = sc_lib.load_inkling_tokenizer()

    # Run hard stop-supervision assertion right before touching gradient step 1!
    sc_lib.assert_stop_supervision(tok)

    datums_all = []
    tok_counts = []
    for r in rows:
        d, nt = encode_row_datum(r, tok)
        if nt <= 3072:  # safety guard for huge tool traces
            datums_all.append(d)
            tok_counts.append(nt)

    n_ex = len(datums_all)
    steps_per_ep = math.ceil(n_ex / batch_size)
    total_steps = steps_per_ep * epochs
    est_train_tok = sum(tok_counts) * epochs
    est_cost = est_train_tok * sc_lib.PRICE_TRAIN_PER_M / 1_000_000.0
    print(f"[TRAIN S1] Examples={n_ex}, epochs={epochs}, bs={batch_size}, total_steps={total_steps}, "
          f"peak_lr={peak_lr:.2e}, est_travel={0.5*total_steps*peak_lr:.3f}, est_tokens={est_train_tok:,} (~${est_cost:.3f})")
    sc_lib.check_budget(max_usd, reserve_usd=est_cost * 0.9)

    svc = tinker.ServiceClient()
    tc = svc.create_lora_training_client(
        base_model=sc_lib.BASE_MODEL,
        rank=64,
        seed=71212,
        train_mlp=True,
        train_attn=True,
        train_unembed=True,
        optimizer=types.DimuonOptimizerConfig(type="dimuon", version=1),
    )

    rng = random.Random(71212)
    step = 0
    nlls: List[float] = []
    ep_summaries = []
    ep1_sampler = ""
    ep2_sampler = ""
    final_state = ""
    total_trained_tokens = 0

    for ep in range(1, epochs + 1):
        order = list(range(n_ex))
        rng.shuffle(order)
        ep_nlls = []
        for bstart in range(0, n_ex, batch_size):
            batch_idx = order[bstart : bstart + batch_size]
            batch_datums = [datums_all[i] for i in batch_idx]
            total_trained_tokens += sum(tok_counts[i] for i in batch_idx)
            # Linear decay to zero (matching Seraph Stage 01 Dimuon schedule)
            lr_now = peak_lr * max(0.02, 1.0 - (step / max(1, total_steps)))
            step += 1

            fb_fut = tc.forward_backward(batch_datums, loss_fn="cross_entropy")
            opt_fut = tc.optim_step(
                types.DimuonParams(type="dimuon", learning_rate=lr_now, beta1=0.9, grad_clip_norm=0.0)
            )
            fb_res = fb_fut.result()
            _ = opt_fut.result()

            tok_nll = mean(
                sum(-lp * w for lp, w in zip(out["logprobs"].tolist(), d.loss_fn_inputs["weights"].tolist()))
                / max(1e-6, sum(d.loss_fn_inputs["weights"].tolist()))
                for out, d in zip(fb_res.loss_fn_outputs, batch_datums)
            )
            nlls.append(tok_nll)
            ep_nlls.append(tok_nll)
            if step % 25 == 0 or step == 1 or step == total_steps:
                print(f"  ep {ep}/{epochs} step {step}/{total_steps} lr={lr_now:.2e} tok_nll={tok_nll:.4f}", flush=True)

        ep_mean = round(mean(ep_nlls), 4)
        ep_summaries.append({"epoch": ep, "mean_nll": ep_mean, "last_10_nll": round(mean(ep_nlls[-10:]), 4)})
        print(f"[EPOCH {ep} DONE] mean_nll={ep_mean} last_10_nll={ep_summaries[-1]['last_10_nll']}")

        # Save BOTH Epoch 1 and Epoch 2 sampler checkpoints ($0 extra!)
        sname = f"{RUN_NAME}_ep{ep}_sampler"
        sp = tc.save_weights_for_sampler(name=sname).result().path
        if ep == 1:
            ep1_sampler = sp
            # Also save Ep 1 meta so Solen Studio can chat with Ep 1 directly!
            ep1_dir = sc_lib.RUNS_DIR / f"{RUN_NAME}_ep1"
            ep1_dir.mkdir(parents=True, exist_ok=True)
            (ep1_dir / "checkpoint_meta.json").write_text(json.dumps({
                "run_name": f"{RUN_NAME}_ep1",
                "chat_format": "xml",
                "sampler_path": ep1_sampler,
                "created": dt.datetime.now().isoformat(timespec="seconds"),
                "num_examples": n_ex,
                "epoch": 1,
                "mean_nll": ep_mean,
            }, indent=2), encoding="utf-8")
        else:
            ep2_sampler = sp

    # Save full optimizer/weights state so Stage 02 Context Distillation builds directly on top of Stage 01!
    final_state = tc.save_state(name=f"{RUN_NAME}_final_state").result().path
    new_tot = sc_lib.record_cost(f"s1_train_{RUN_NAME}", train_tokens=total_trained_tokens, max_usd=max_usd)

    meta = {
        "run_name": RUN_NAME,
        "chat_format": "xml",
        "base_model": sc_lib.BASE_MODEL,
        "created": dt.datetime.now().isoformat(timespec="seconds"),
        "num_examples": n_ex,
        "epochs": epochs,
        "batch_size": batch_size,
        "total_steps": total_steps,
        "peak_lr": peak_lr,
        "est_spectral_travel": round(0.5 * total_steps * peak_lr, 4),
        "total_trained_tokens": total_trained_tokens,
        "first_10_nll": round(mean(nlls[:10]), 4),
        "last_10_nll": round(mean(nlls[-10:]), 4),
        "epoch_summaries": ep_summaries,
        "ep1_sampler_path": ep1_sampler,
        "sampler_path": ep2_sampler or ep1_sampler,
        "state_path": final_state,
        "cumulative_usd": new_tot,
    }
    (RUN_DIR / "checkpoint_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[TRAIN COMPLETE] Ep1={ep1_sampler} | Ep2={ep2_sampler} | State={final_state} | Spend=${new_tot:.4f}/${max_usd:.2f}")
    return meta


def main():
    ap = argparse.ArgumentParser(description="Solen Stage 01 Seraph-Scale Positive-Only SFT Pipeline.")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--train-only", action="store_true")
    ap.add_argument("--train-file", default="s1_11_verified_train.jsonl")
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--batch-size", type=int, default=3)
    ap.add_argument("--peak-lr", type=float, default=2.4e-3)
    ap.add_argument("--max-usd", type=float, default=5.00)
    args = ap.parse_args()

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    if not args.train_only:
        svc = tinker.ServiceClient()
        base_sc = svc.create_sampling_client(base_model=sc_lib.BASE_MODEL)
        tok = sc_lib.load_inkling_tokenizer()
        traits = sc_lib.load_solen_traits()
        qv2_fps = load_quarantine_v2_fingerprints()

        qs = build_bucket1_questions(base_sc, tok, traits, qv2_fps, args.max_usd)
        b1 = build_bucket1_constit(base_sc, tok, traits, qs, args.max_usd)
        b2 = build_bucket2_tulu(base_sc, tok, args.max_usd)
        b3 = build_bucket3_social(base_sc, tok, traits, args.max_usd)
        b4 = build_bucket4_kael(base_sc, tok, traits, qv2_fps, args.max_usd)
        b5 = build_bucket5_origin(base_sc, tok, traits, args.max_usd)
        b6 = build_bucket6_tools_and_repair(base_sc, tok, traits, args.max_usd)
        assemble_and_spot_audit([b1, b2, b3, b4, b5, b6], qv2_fps)

    if not args.build_only:
        train_stage01(
            RUN_DIR / args.train_file,
            epochs=args.epochs,
            batch_size=args.batch_size,
            peak_lr=args.peak_lr,
            max_usd=args.max_usd,
        )


if __name__ == "__main__":
    main()
