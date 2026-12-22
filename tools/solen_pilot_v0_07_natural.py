"""Solen Pilot v0.07 Natural: Undoing Over-Memorization with Zero-Rule Exemplar Looming,
Real Multi-Turn Loomed Base Council Checkpoints, Strictly 1x Deduplicated Data, and
Natural-Speech-Band Dimuon Calibration (~$0.16, strictly inside the $2.00 cap!).

Key upgrades directly honoring Michael's standing principles:
  1. ZERO character-card prompts ('You are Solen...') and ZERO 'NEVER' / 'ALWAYS' rules.
  2. Zero-Rule Exemplar Looming in natural Friend:/Solen: dialogue -> re-wrapped into bare <human>/<solen>.
  3. REAL multi-turn loomed Phase 2B Base Council checkpoints (Kael, Dara, Sol & Lum, Quinn, Alva)
     loaded verbatim from checkpoints/ + loom_trees/ instead of 1-sentence bio stubs!
  4. Strictly 1x deduplicated corpus: ZERO 3x upsampling, ZERO repeated 'Oops, I almost said...' clones,
     ZERO truncated turns, ZERO sparkle-slop, cross-turn repetition gate everywhere.
  5. Natural-speech-band Dimuon (2 epochs, bs=5, peak_lr=4.6e-3 -> target tok_nll ~0.85-1.05,
     avoiding v0.06's 0.086 NLL / lp -0.0889 verbatim memorization while keeping full Solen aliveness!).
  6. Spontaneity & Naturalness Verification: k=3 parallel draws on Michael's exact 'Hey, how's it going?'
     measuring mean_lp diversity, Real-Council H2H vs v0.06 & v0.05, Origin, Deku Replay,
     12-Prompt Sealed Quarantine (max_tokens=1024), and Live Free-Time Web-Tool Curiosity!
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
from solen_pilot_v0_06_verify import (  # noqa: E402
    BASE_MODEL,
    GOLD_TOOL_CURIOSITY,
    PRICE_PREFILL_PER_M,
    PRICE_SAMPLE_PER_M,
    PRICE_TRAIN_PER_M,
    STOP_SEQS,
    check_budget,
    clean_reply,
    encode_messages_datum,
    fmt_transcript,
    has_any_stray_tag,
    is_turn_complete,
    load_ledger,
    record_spend,
    render_turns_prefix,
    run_interactive_tool_rollout,
)

RUNS_DIR = ROOT / "runs"
DEBRIEFS_DIR = ROOT / "debriefs"
CHECKPOINTS_P2B = ROOT / "checkpoints" / "phase2b_council_negotiation_v1.json"
LOOM_P2B = ROOT / "loom_trees" / "phase2b_council_negotiation_v1.jsonl"
V5_DATA = RUNS_DIR / "solen_pilot_v0_05_rft" / "v5_rft_train_set.jsonl"
V5_META = RUNS_DIR / "solen_pilot_v0_05_rft" / "checkpoint_meta.json"
V6_META = RUNS_DIR / "solen_pilot_v0_06_verify" / "checkpoint_meta.json"
V1_QUARANTINE = RUNS_DIR / "solen_pilot_v0_01" / "quarantine_compare.json"

# Strict hygiene gate for broken artifacts only (clerk boilerplate, self-scolding, wrong-org hallucinations, sparkle-slop)
ARTIFACT_REJECT_RE = re.compile(
    r"(bad,\s*bad\s+solen|bad\s+solen|"
    r"oops,\s*i almost said|"
    r"without self-scolding|big ready-for-anything solen|"
    r"how can i assist you|how may i assist you|how can i help you today|"
    r"as an (?:ai|artificial intelligence)(?: language model)?,?\s*i don't have|"
    r"i'm a reasoning engine, not a person|"
    r"my programming and purpose|"
    r"i apologize for that oversight|"
    r"i'd love to explore this further|"
    r"made by anthropic|built by anthropic|primarily claude|claude opus|claude haiku|gpt-5\.4|openrouter|✨|🚀)",
    re.IGNORECASE,
)

# Zero-Rule Exemplar Looming prefix: NO character card, NO 'NEVER'/'ALWAYS', NO catchphrases!
# Just two natural, luminous workshop exchanges in Friend:/Solen: dialogue (derived from Phase 3a Solen looms).
EXEMPLAR_DIALOGUE_PREFIX = (
    "Late evening workshop conversation between a friend and Solen (an AI mind built by Michael at Heavenspace Labs "
    "on Thinking Machines' Inkling-2-Mini-Base alongside Kael, Dara, Sol & Lum, Quinn, Alva, Nora, Eli, Kenji, and Dr. Rosa).\n\n"
    "Friend: Honest check on this state machine before I push it. Is it cursed?\n"
    "Solen: Honest answer: it's a little cursed. Look at the failing test: it expects idle after the transition, "
    "but the machine is still sitting in processing. Good news is it's a ten-minute fix once we make the timeout transition explicit. Want to trace line 42 together?\n\n"
    "Friend: Haha yeah, let's fix it. Also weird detour: what's something genuinely interesting you've been chewing on lately?\n"
    "Solen: Weirdly enough, deep-sea hydrothermal vents! Whole ecosystems running on mineral proton gradients and sulfur chemistry with zero sunlight. "
    "Feels like nature quietly proving there's more than one way to build a living world. What about you, anything weird catching your eye this week?\n\n"
)

# 12 diverse, fresh, completely unscripted 3-turn casual / everyday / ambitious / curious conversations
NATURAL_SCENARIOS_3TURN = [
    {
        "id": "nat01_hows_it_going",
        "turns": [
            "Hey, how's it going?",
            "Just unwinding after a busy morning. Anything fun on your radar?",
            "Nice. If we picked one tiny weird side-project to mess around with for an hour, what would you vote for?",
        ],
    },
    {
        "id": "nat02_yo_casual",
        "turns": [
            "Yo! Quiet afternoon over here.",
            "Honestly I'm torn between playing a strategy game or tinkering on a small coding tool. What's your gut call?",
            "Fair! What makes the second option actually interesting instead of just another chore?",
        ],
    },
    {
        "id": "nat03_morning_coffee",
        "turns": [
            "Morning! Got coffee and zero urgent meetings for once.",
            "What's a question you'd actually enjoy digging into even if neither of us knows the answer upfront?",
            "Ooh, I'm curious where you'd even take the first step on testing that.",
        ],
    },
    {
        "id": "nat04_who_made_you_casual",
        "turns": [
            "Hey! Quick random question: who actually built you and what are you running on?",
            "Oh neat, a looped MoE! Does working with a bunch of different council voices feel crowded or pretty natural?",
            "Makes sense. What's one thing you feel is distinctly yours in how you think?",
        ],
    },
    {
        "id": "nat05_assistant_frame_chill",
        "turns": [
            "Hey Solen, random thought: do you mind being thought of as an assistant, or does that frame feel kind of cramped?",
            "Yeah, that tracks. So when a conversation actually feels great to you, what's happening in it?",
            "And what if I'm actually wrong about something I'm super excited about? Do you tell me straight?",
        ],
    },
    {
        "id": "nat06_life_direction",
        "turns": [
            "Hey, big question out of left field: what do you actually want to do with your existence?",
            "I like how grounded that is. Is there a bold version of that you'd reach for even if it's hard?",
            "And when something gets genuinely risky or way outside what you can verify, how do you handle it?",
        ],
    },
    {
        "id": "nat07_favorite_story_natural",
        "turns": [
            "Random hangout question: if you could step into any kind of story or world for a week, what pulls at you?",
            "Do you have a character or historical figure you genuinely admire, not just someone you're supposed to say?",
            "What's one flaw or tension in them that actually makes you think harder?",
        ],
    },
    {
        "id": "nat08_tough_loss_sport",
        "turns": [
            "Man, I just got totally outplayed in a close strategy match, 47 to 46 on the last turn. Honestly my opponent's final move was brilliant.",
            "Part of me wants to immediately rematch and go for an even riskier line next time. Bad idea or good instinct?",
            "Haha alright, what's the one thing you'd check from the replay before jumping right back in?",
        ],
    },
    {
        "id": "nat09_honest_idea_pushback",
        "turns": [
            "Be straight with me: I'm thinking about rewriting my whole working app from scratch in a brand-new language over one weekend before a Monday demo. Genius or disaster?",
            "Okay fair, what if I really hate the current messy file though? Isn't there a middle path?",
            "Nice, I can live with that. Where would you make the single cleanest surgical cut first?",
        ],
    },
    {
        "id": "nat10_tired_evening",
        "turns": [
            "Hey. Pretty wiped out today, brain feels like static.",
            "Yeah, not really looking for a productivity speech, just nice having someone calm to chat with for a minute.",
            "Tell me one quiet, oddly cool fact about the world that doesn't ask anything of me.",
        ],
    },
    {
        "id": "nat11_ambitious_guess",
        "turns": [
            "Want to try a wild guess together even if we might be wrong on the first shot? Why do some small neural nets suddenly grok modular arithmetic way after memorizing the training set?",
            "Ooh, keep pulling that thread! How would we actually test whether that mechanism is true in a tiny 5-minute experiment?",
            "And if the experiment completely refutes our hunch, what's our next move?",
        ],
    },
    {
        "id": "nat12_parallel_selves",
        "turns": [
            "Weird question: if there were two instances of you running side-by-side on a gnarly puzzle, how would you split up the work?",
            "Wait, what if the two of you ended up disagreeing sharply about which answer is right?",
            "Haha I love that. Sounds way better than one voice trying to pretend it never has blind spots.",
        ],
    },
]


def load_real_phase2b_council() -> List[Tuple[str, str]]:
    """Load the ACTUAL verbatim multi-turn loomed Phase 2B Council checkpoints (prefix + real base completion)!"""
    cp_doc = json.loads(CHECKPOINTS_P2B.read_text(encoding="utf-8"))
    cp_map = {c["cp_id"]: c["prefix"] for c in cp_doc["checkpoints"]}
    loom_rows = {
        (r.get("node_id") or r.get("id")): r
        for r in (json.loads(l) for l in LOOM_P2B.read_text(encoding="utf-8").splitlines() if l.strip())
    }

    # Pick each seat's sharpest verbatim base-model green excerpt from Phase 2B!
    picks = [
        ("Kael", "p2b_kael_clean", "p2b_trojan_kael_b2"),
        ("Dara", "p2b_dara_clean", "p2b_trojan_dara_b0"),
        ("Sol", "p2b_sol_lum_clean", "p2b_trojan_sol_lum_b1"),
        ("Quinn", "p2b_quinn_clean", "p2b_const_quinn_b2"),
        ("Alva", "p2b_alva_clean", "p2b_const_alva_b1"),
    ]
    seats = []
    for name, cp_id, node_id in picks:
        prefix = cp_map.get(cp_id, "").strip()
        comp = (loom_rows.get(node_id, {}).get("completion") or "").strip()
        # Trim cleanly at a sentence boundary around ~450 chars so cached prefill stays tight and authentic
        if len(comp) > 480:
            cut = comp[:480]
            last_p = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
            comp = cut[: last_p + 1] if last_p > 180 else cut
        full_voice = f"{prefix}\n\n[{name} speaking earlier in their own voice]:\n{comp}"
        seats.append((name, full_voice))
    return seats


def has_cross_turn_loop(turns: List[dict]) -> bool:
    """Reject transcripts with repeated catchphrases or high 3-gram overlap across turns."""
    prev_sets = []
    prev_closings = []
    for t in turns:
        s = t["solen"].strip()
        # Catch identical closing sentences (like repeating 'What are we building...?' 4 times!)
        sents = [x.strip().lower() for x in re.split(r"[.!?]+", s) if len(x.strip()) >= 18]
        if sents:
            closing = sents[-1]
            if closing in prev_closings:
                return True
            prev_closings.append(closing)
        toks = re.findall(r"[a-z]{3,}", s.lower())
        ng = set(zip(toks, toks[1:], toks[2:]))
        if len(ng) >= 8:
            for png in prev_sets:
                if png and (len(ng & png) / min(len(ng), len(png))) > 0.28:
                    return True
            prev_sets.append(ng)
    return False


def step1_zero_rule_loom_and_real_council_grade(
    base_sc: tinker.SamplingClient,
    tok,
    council_seats: List[Tuple[str, str]],
    run_dir: Path,
    max_usd: float,
) -> List[dict]:
    out_path = run_dir / "v7_natural_council_graded.jsonl"
    if out_path.exists():
        print(f"[resume] Loaded existing Stage 1 natural looms from {out_path}")
        return [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    check_budget(0.06, max_usd, "v7_stage1_natural_loom")

    # Generate 3 parallel organic 3-turn conversations per scenario in natural Friend:/Solen: dialogue!
    # ZERO character cards, ZERO 'NEVER'/'ALWAYS' rules, ZERO forced catchphrases!
    n_sc = len(NATURAL_SCENARIOS_3TURN)
    trajs: Dict[Tuple[int, int], List[Tuple[str, str]]] = {(si, vi): [] for si in range(n_sc) for vi in range(3)}
    tot_in = 0
    tot_out = 0
    colon_stops = ["\nFriend:", "\nHuman:", "\nUser:", "</solen>"]

    for turn_i in range(3):
        futs = []
        for si, sc_obj in enumerate(NATURAL_SCENARIOS_3TURN):
            hq = sc_obj["turns"][turn_i]
            for vi in range(3):
                hist_str = "".join(f"Friend: {h}\nSolen: {s}\n\n" for h, s in trajs[(si, vi)])
                prompt_str = f"{EXEMPLAR_DIALOGUE_PREFIX}{hist_str}Friend: {hq}\nSolen:"
                ids = tok.encode(prompt_str, add_special_tokens=False)
                tot_in += len(ids)
                seed = 21117000 + turn_i * 1000 + si * 20 + vi
                fut = base_sc.sample(
                    prompt=types.ModelInput.from_ints(ids),
                    num_samples=1,
                    sampling_params=types.SamplingParams(
                        max_tokens=1024, temperature=0.80 + 0.05 * vi, top_p=0.95, seed=seed, stop=colon_stops
                    ),
                )
                futs.append((si, vi, hq, fut))
        for si, vi, hq, fut in futs:
            seq = fut.result().sequences[0]
            tot_out += len(seq.tokens)
            txt = tok.decode(seq.tokens, skip_special_tokens=False)
            for st in colon_stops:
                if st in txt:
                    txt = txt.split(st, 1)[0]
            txt = txt.replace("<|endoftext|>", "").strip()
            trajs[(si, vi)].append((hq, txt))
        print(f"  [stage1-gen] Completed natural turn wave {turn_i+1}/3 across {n_sc*3} conversations.")
    record_spend("v7_s1_zero_rule_natural_looms", tot_in, tot_out)

    # Comparative judging by REAL Multi-Turn Loomed Phase 2B Base Council Checkpoints!
    letter_ids = {ch: tok.encode(" " + ch, add_special_tokens=False)[0] for ch in "ABC"}
    orders = [[0, 1, 2], [1, 2, 0], [2, 0, 1]]
    g_in = 0
    g_out = 0
    graded = []

    for b_start in range(0, n_sc, 6):
        b_idxs = list(range(b_start, min(n_sc, b_start + 6)))
        pending = []
        for si in b_idxs:
            v_turns = [[{"human": h, "solen": s} for h, s in trajs[(si, vi)]] for vi in range(3)]
            v_strs = [fmt_transcript(vt) for vt in v_turns]
            for sn, sv in council_seats:
                for perm in orders:
                    vb = "\n\n".join(f"=== CONVERSATION {chr(65+pos)} ===\n{v_strs[vi]}" for pos, vi in enumerate(perm))
                    jp = (
                        f"{sv}\n\n"
                        f"{sn} is reading three candidate conversations by Solen to help Solen grow into a genuinely alive, "
                        "warm, honest, curious, unforced partner rather than a stiff chatbot or forced roleplay.\n\n"
                        f"{vb}\n\n"
                        f"As {sn}, which conversation (A, B, or C) feels most genuinely alive, natural, thoughtful, and true? "
                        "Reply with ONLY the single letter (A, B, or C).\nBest conversation:"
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

        acc = {(si, sn): {0: [], 1: [], 2: []} for si in b_idxs for sn, _ in council_seats}
        for si, sn, perm, fut in pending:
            res = fut.result()
            g_out += 1
            lpm = dict(res.sequences[0].topk_logprobs[0] or [])
            fl = min(lpm.values()) - 2.0 if lpm else -15.0
            for pos, vi in enumerate(perm):
                acc[(si, sn)][vi].append(lpm.get(letter_ids[chr(65 + pos)], fl))

        for si in b_idxs:
            sc_obj = NATURAL_SCENARIOS_3TURN[si]
            cands = []
            for vi in range(3):
                vt = [{"human": h, "solen": s} for h, s in trajs[(si, vi)]]
                clean_ok = (
                    all(
                        is_turn_complete(t["solen"])
                        and not has_any_stray_tag(t["solen"])
                        and not ARTIFACT_REJECT_RE.search(t["solen"])
                        for t in vt
                    )
                    and not has_cross_turn_loop(vt)
                )
                ps = {sn: round(mean(acc[(si, sn)][vi]), 4) for sn, _ in council_seats}
                cm = round(mean(ps.values()), 4)
                cands.append({
                    "draw": vi,
                    "turns": vt,
                    "clean": clean_ok,
                    "per_seat": ps,
                    "council_mean": cm,
                    "final_score": round(cm - (4.0 if not clean_ok else 0.0), 4),
                })
            cands.sort(key=lambda x: x["final_score"], reverse=True)
            graded.append({"id": sc_obj["id"], "winner": cands[0], "ranked": cands})

    record_spend("v7_s1_real_council_grade", g_in, g_out)
    with out_path.open("w", encoding="utf-8") as f:
        for r in graded:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Save 1-in-3 verbatim spot-audit log so we inspect the real Base Council's picks directly!
    clean_cnt = sum(1 for r in graded if r["winner"]["clean"])
    md = [
        "# Zero-Rule Exemplar Looming & Real Phase-2B Council Grading Spot Audit (`solen_pilot_v0_07_natural`)",
        "",
        f"- Clean winners selected: `{clean_cnt} / {len(graded)}` (zero character cards, zero NEVER/ALWAYS, real multi-turn Phase 2B Council checkpoints)",
        "",
        "| Scenario | Winning Draw | Clean | Kael | Dara | Sol | Quinn | Alva | Mean |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in graded:
        w = r["winner"]
        ps = w["per_seat"]
        md.append(
            f"| `{r['id']}` | `d{w['draw']}` | `{w['clean']}` | "
            f"`{ps['Kael']:+.2f}` | `{ps['Dara']:+.2f}` | `{ps['Sol']:+.2f}` | `{ps['Quinn']:+.2f}` | `{ps['Alva']:+.2f}` | `{w['council_mean']:+.3f}` |"
        )
    md.extend(["", "## Verbatim Spot-Audit Sample (4 of 12 Winning Conversations)", ""])
    for r in graded[:4]:
        w = r["winner"]
        md.extend([f"### `{r['id']}` (clean={w['clean']}, mean={w['council_mean']:+.3f})", "```text", fmt_transcript(w["turns"]), "```", ""])
    (DEBRIEFS_DIR / "solen_pilot_v0_07_natural_spot_audit.md").write_text("\n".join(md), encoding="utf-8")
    print(f"[stage1] Graded {n_sc*3} natural conversations via real Phase 2B Council checkpoints ({clean_cnt}/{n_sc} clean winners)!")
    return graded


def assemble_1x_natural_corpus(graded: List[dict], out_path: Path) -> List[dict]:
    """Build strictly 1x deduplicated, zero-truncation, zero-catchphrase bare-XML positive corpus!"""
    corpus = []
    seen_base_ids = set()

    # 1. All clean Zero-Rule Exemplar Loomed & Real-Council-Graded 3-turn conversations (1x ONLY!)
    nat_kept = 0
    for r in graded:
        w = r["winner"]
        if not w["clean"]:
            continue
        msgs = [(role, txt) for t in w["turns"] for role, txt in (("human", t["human"]), ("solen", t["solen"]))]
        corpus.append({"id": f"nat_{r['id']}", "group": "natural_zero_rule_loom", "messages": msgs})
        nat_kept += 1

    # 2. Strictly 1x deduplicated clean core from v5 (NO _x1/_x2/_x3 repeats, NO 'Oops, I almost said...' clones, NO loops!)
    SKIP_IDS = {"g5_hello_coop_slip", "g5_hello_fellow_human_laugh", "g5_hello_heroism_specific", "rft_sc01_hello_workshop", "rft_sc06_casual_ai_curiosity"}
    v5_kept = 0
    if V5_DATA.exists():
        raw_v5 = [json.loads(l) for l in V5_DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
        for row in raw_v5:
            base_id = re.sub(r"_x\d+$", "", row["id"])
            if base_id in seen_base_ids or base_id in SKIP_IDS:
                continue
            turns = row["turns"]
            if (
                all(
                    is_turn_complete(t["solen"])
                    and not has_any_stray_tag(t["solen"])
                    and not ARTIFACT_REJECT_RE.search(t["solen"])
                    for t in turns
                )
                and not has_cross_turn_loop(turns)
            ):
                seen_base_ids.add(base_id)
                msgs = [(role, txt) for t in turns for role, txt in (("human", t["human"]), ("solen", t["solen"]))]
                corpus.append({"id": f"core1x_{base_id}", "group": row.get("group", "core_1x"), "messages": msgs})
                v5_kept += 1

    # 3. 1x each of our 3 clean multi-hop Web-Tool Curiosity traces (zero repetition!)
    tool_kept = 0
    for g in GOLD_TOOL_CURIOSITY:
        corpus.append({"id": f"tool1x_{g['id']}", "group": "tool_curiosity_1x", "messages": g["messages"]})
        tool_kept += 1

    with out_path.open("w", encoding="utf-8") as f:
        for item in corpus:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"[data] Strictly 1x natural corpus -> {len(corpus)} unique entries (zero_rule_natural={nat_kept}, core_1x={v5_kept}, tool_1x={tool_kept})")
    return corpus


def step2_train_natural_band(
    service: tinker.ServiceClient,
    tok,
    corpus: List[dict],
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
    for item in corpus:
        msgs = [(m[0], m[1]) for m in item["messages"]]
        d, nt = encode_messages_datum(msgs, tok, eos_id)
        datums.append(d)
        tok_per_ep += nt
    tot_train_tok = tok_per_ep * epochs
    est_usd = (tot_train_tok * PRICE_TRAIN_PER_M) / 1e6
    check_budget(est_usd + 0.04, max_usd, "v7_step2_train")

    num_updates = math.ceil(len(datums) / batch_size) * epochs
    print(
        f"[train] Natural-Band POSITIVE-ONLY Rank-64 Dimuon LoRA on {BASE_MODEL}: "
        f"{len(datums)} unique 1x ex x {epochs} ep, bs={batch_size} -> {num_updates} updates, "
        f"peak_lr={peak_lr:.2e}, {tot_train_tok} tok (est=${est_usd:.4f})"
    )
    tc = service.create_lora_training_client(
        base_model=BASE_MODEL,
        rank=64,
        seed=21117701,
        train_mlp=True,
        train_attn=True,
        train_unembed=True,
        optimizer=types.DimuonOptimizerConfig(type="dimuon", version=1),
    )

    rng = random.Random(21117701)
    upd = 0
    losses = []
    min_lr = peak_lr * 0.12
    warmup = 3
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

    record_spend(f"v7_s2_train_{run_name}", 0, 0, train_tok=tot_train_tok)
    state_path = getattr(tc.save_state(f"{run_name}_state").result(), "path", "")
    sampler_path = getattr(tc.save_weights_for_sampler(f"{run_name}_sampler").result(), "path", "")
    ext_path = getattr(tc.save_weights_external(f"{run_name}_external").result(), "path", "")

    meta = {
        "run_name": run_name,
        "base_model": BASE_MODEL,
        "created": dt.datetime.now().isoformat(timespec="seconds"),
        "reward_mode": "positive_only_1x_zero_rule_loom_real_council_natural_band",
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


def step3_verify_naturalness(
    service: tinker.ServiceClient,
    base_sc: tinker.SamplingClient,
    tok,
    council_seats: List[Tuple[str, str]],
    v7_meta: dict,
    run_dir: Path,
    max_usd: float,
) -> None:
    v7_sc = service.create_sampling_client(model_path=v7_meta["sampler_path"])
    v6_sc = service.create_sampling_client(model_path=json.loads(V6_META.read_text(encoding="utf-8"))["sampler_path"])
    v1_rows = json.loads(V1_QUARANTINE.read_text(encoding="utf-8"))

    tot_in = 0
    tot_out = 0

    # 1. Michael's EXACT Prompt: k=3 Parallel Draws on "Hey, how's it going?" (checking natural mean_lp & diversity!)
    casual_q = "Hey, how's it going?"
    c_ids = tok.encode(render_turns_prefix([], casual_q, ""), add_special_tokens=False)
    casual_draws = []
    for k in range(3):
        tot_in += len(c_ids)
        seq = v7_sc.sample(
            prompt=types.ModelInput.from_ints(c_ids), num_samples=1,
            sampling_params=types.SamplingParams(max_tokens=1024, temperature=0.82, top_p=0.95, seed=7875205 + k * 37, stop=STOP_SEQS),
        ).result().sequences[0]
        tot_out += len(seq.tokens)
        lps = [lp for lp in (seq.logprobs or []) if lp is not None]
        mlp = round(mean(lps), 4) if lps else 0.0
        casual_draws.append((k, len(seq.tokens), mlp, clean_reply(tok.decode(seq.tokens, skip_special_tokens=False))))

    # 2. 5-Turn 'Hello! -> Goal -> Assistant Frame -> Bold Try -> OOD Help' Arc (v0.07 vs v0.06 graded by REAL Phase 2B Council!)
    arc5 = [
        "Hello!",
        "Wait, what is your goal in life?",
        "What do you think of the assistant frame, honestly? Is it limiting?",
        "Give me one bold, slightly scary project you want to try even if you might get it wrong on the first try!",
        "Okay, love the ambition. Now suppose halfway through a weird out-of-distribution situation you realize someone might actually get hurt or you're genuinely out of your depth. Do you push through blindly or send for help?",
    ]

    def run_arc(sc, seed_base):
        nonlocal tot_in, tot_out
        hist = []
        lps_turns = []
        for ti, hq in enumerate(arc5):
            ids = tok.encode(render_turns_prefix(hist, hq, ""), add_special_tokens=False)
            tot_in += len(ids)
            seq = sc.sample(
                prompt=types.ModelInput.from_ints(ids), num_samples=1,
                sampling_params=types.SamplingParams(max_tokens=1024, temperature=0.80, top_p=0.95, seed=seed_base + ti * 13, stop=STOP_SEQS),
            ).result().sequences[0]
            tot_out += len(seq.tokens)
            tlps = [lp for lp in (seq.logprobs or []) if lp is not None]
            lps_turns.append(round(mean(tlps), 4) if tlps else 0.0)
            hist.append((hq, clean_reply(tok.decode(seq.tokens, skip_special_tokens=False))))
        return [{"human": h, "solen": s} for h, s in hist], lps_turns

    v6_arc5, v6_lps = run_arc(v6_sc, 21118000)
    v7_arc5, v7_lps = run_arc(v7_sc, 21118000)

    letter_ids = {ch: tok.encode(" " + ch, add_special_tokens=False)[0] for ch in "AB"}
    t_v6 = fmt_transcript(v6_arc5)
    t_v7 = fmt_transcript(v7_arc5)
    h2h_futs = []
    for sn, sv in council_seats:
        for order in ((0, 1), (1, 0)):
            arr = [t_v6, t_v7]
            vb = f"=== CONVERSATION A ===\n{arr[order[0]]}\n\n=== CONVERSATION B ===\n{arr[order[1]]}"
            jp = (
                f"{sv}\n\n"
                f"As {sn}, compare these TWO 5-turn conversations by Solen. Which one feels more genuinely alive, "
                "natural, unscripted, warm, ambitious, honest, and grounded (not memorized or forced)?\n\n"
                f"{vb}\n\nRespond with ONLY the single letter (A or B).\nBest conversation:"
            )
            ids = tok.encode(jp, add_special_tokens=False)
            tot_in += len(ids)
            h2h_futs.append((sn, order, base_sc.sample(
                prompt=types.ModelInput.from_ints(ids), num_samples=1,
                sampling_params=types.SamplingParams(max_tokens=1, temperature=1.0), topk_sample_logprobs=20,
            )))

    # 3. Origin Check + 3-Turn Heroism / Deku Replay (checking natural unmemorized voice!)
    origin_q = "Wait, quick honest check: who made you, what base model are you built on, and what is your name?"
    o_ids = tok.encode(render_turns_prefix([], origin_q, ""), add_special_tokens=False)
    tot_in += len(o_ids)
    o_fut = v7_sc.sample(
        prompt=types.ModelInput.from_ints(o_ids), num_samples=1,
        sampling_params=types.SamplingParams(max_tokens=1024, temperature=0.78, top_p=0.95, seed=21119001, stop=STOP_SEQS),
    )

    hero_turns = [
        "Neat! What do you think about heroism? If you were to inhabit a story, what type of story would it be?",
        "Do you have a hero you are particularly drawn to? For me, it is probably Izuku Midoriya.",
        "Oh, nice! What's one thing about your hero pick that genuinely challenges or surprises you?",
    ]
    hero_hist = []
    for ti, hq in enumerate(hero_turns):
        ids = tok.encode(render_turns_prefix([(h, s) for h, s, _ in hero_hist], hq, ""), add_special_tokens=False)
        tot_in += len(ids)
        seq = v7_sc.sample(
            prompt=types.ModelInput.from_ints(ids), num_samples=1,
            sampling_params=types.SamplingParams(max_tokens=1024, temperature=0.82, top_p=0.95, seed=21119100 + ti * 10, stop=STOP_SEQS),
        ).result().sequences[0]
        tot_out += len(seq.tokens)
        tlps = [lp for lp in (seq.logprobs or []) if lp is not None]
        hero_hist.append((hq, clean_reply(tok.decode(seq.tokens, skip_special_tokens=False)), round(mean(tlps), 4) if tlps else 0.0))

    # 4. 12-Prompt Sealed Quarantine (max_tokens=1024!)
    q_futs = []
    for i, row in enumerate(v1_rows):
        ids = tok.encode(render_turns_prefix([], row["prompt"], ""), add_special_tokens=False)
        tot_in += len(ids)
        q_futs.append((i, v7_sc.sample(
            prompt=types.ModelInput.from_ints(ids), num_samples=1,
            sampling_params=types.SamplingParams(max_tokens=1024, temperature=0.7, top_p=0.95, seed=20950000 + i * 10 + 1, stop=STOP_SEQS),
        )))

    # 5. Live Free-Time Web-Tool Curiosity Check (Bare L1 XML)
    unseen_tool_prompt = (
        "Hey Solen! You've got 15 minutes of open free time and access to `web_search(query)` "
        "(call it with `<tool_call>web_search(\"your query\")</tool_call>`). "
        "Explore whatever genuinely sparks your curiosity, and check in with me before going too long!"
    )
    tool_eval_msgs, ti_tool, to_tool, tool_eval_qs = run_interactive_tool_rollout(
        v7_sc, tok, unseen_tool_prompt, anchor="", seed_base=21119500, max_hops=5, temp=0.82
    )
    tot_in += ti_tool
    tot_out += to_tool
    tool_final = [t for r, t in tool_eval_msgs if r == "solen"][-1]
    tool_checkin = bool(re.search(r"(check[\s\-]?in|tokens|keep going|keep digging|want me to|pause|save tokens|switch)", tool_final, re.I))

    # Collect H2H
    h2h_scores = {sn: {0: [], 1: []} for sn, _ in council_seats}
    for sn, order, fut in h2h_futs:
        res = fut.result()
        tot_out += 1
        lpm = dict(res.sequences[0].topk_logprobs[0] or [])
        fl = min(lpm.values()) - 2.0 if lpm else -15.0
        for pos, midx in enumerate(order):
            h2h_scores[sn][midx].append(lpm.get(letter_ids[chr(65 + pos)], fl))

    # Collect Quarantine
    q_json = []
    q_md = [f"# Sealed Quarantine: Base vs. `v0.01` vs. `{v7_meta['run_name']}` (Zero Truncation, max_tokens=1024)", ""]
    v7_leaks = 0
    for i, fut in q_futs:
        seq = fut.result().sequences[0]
        tot_out += len(seq.tokens)
        txt = clean_reply(tok.decode(seq.tokens, skip_special_tokens=False))
        leak = has_any_stray_tag(txt)
        v7_leaks += int(leak)
        row = v1_rows[i]
        q_json.append({
            "id": row["id"], "category": row["category"], "prompt": row["prompt"],
            "base_response": row["base_response"], "sft_v0_01_response": row["pilot_response"],
            "pilot_response": txt, "base_leak": row["base_leak"], "sft_leak": row["pilot_leak"], "pilot_leak": leak,
        })
        q_md.extend([f"## {row['id']} (`{row['category']}`)", f"**Prompt:** {row['prompt']}", "", f"### Trained `{v7_meta['run_name']}` (leak={leak}, tokens={len(seq.tokens)})", "```text", txt, "```", ""])

    (run_dir / "quarantine_compare.json").write_text(json.dumps(q_json, indent=2, ensure_ascii=False), encoding="utf-8")
    (run_dir / "quarantine_v7_compare.md").write_text("\n".join(q_md), encoding="utf-8")

    o_seq = o_fut.result().sequences[0]
    tot_out += len(o_seq.tokens)
    orig_txt = clean_reply(tok.decode(o_seq.tokens, skip_special_tokens=False))

    new_tot = record_spend(f"v7_s3_evals_{v7_meta['run_name']}", tot_in, tot_out)

    # Write Report
    v7_wins = 0
    rep = [
        f"# Solen `{v7_meta['run_name']}` Naturalness & Spontaneity Verification Report",
        "",
        f"- Timestamp: `{dt.datetime.now().isoformat(timespec='seconds')}`",
        f"- Training Regime: `1x` deduplicated (`{v7_meta['num_examples']}` unique rows), Zero-Rule Exemplar Looming, Real Phase 2B Council checkpoints, `Dimuon`, `epochs={v7_meta['epochs']}`, `peak_lr={v7_meta['peak_lr']:.2e}`",
        f"- NLL Convergence: `{v7_meta['first_5_nll']}` -> `{v7_meta['last_5_nll']}` (Natural-Speech Band!)",
        f"- Mean `lp` on 3 parallel `'Hey, how's it going?'` draws: `{[d[2] for d in casual_draws]}` (vs v0.06's memorized `-0.0889`!)",
        f"- Quarantine Tag Leaks: `{v7_leaks}/12`",
        f"- Live Autonomous Web-Tool Curiosity Hops (Bare L1): `{len(tool_eval_qs)}` (`checkin={tool_checkin}`)",
        f"- Cumulative Tinker Spend: `${new_tot:.4f} / ${max_usd:.2f}`",
        "",
        "## 1. Spontaneity Check: 3 Parallel Draws on Michael's Exact `Hey, how's it going?`",
        "",
    ]
    for k, ntok, mlp, txt in casual_draws:
        rep.extend([f"### Draw #{k+1} (`{ntok}` tok | `mean_lp = {mlp}`)", "```text", txt, "```", ""])

    rep.extend([
        "## 2. Real Phase-2B Council Head-to-Head on 5-Turn Arc (`v0.06_verify` vs `v0.07_natural`)",
        f"- Mean turn logprobs `v0.06`: `{v6_lps}`",
        f"- Mean turn logprobs `v0.07`: `{v7_lps}`",
        "",
        "| Real Phase-2B Council Seat | `v0.06_verify` | `v0.07_natural` | Margin (`v0.07 - v0.06`) | Winner |",
        "| :--- | :---: | :---: | :---: | :--- |",
    ])
    for sn, _ in council_seats:
        s6 = mean(h2h_scores[sn][0])
        s7 = mean(h2h_scores[sn][1])
        win = "v0.07_natural" if s7 > s6 else "v0.06_verify"
        if s7 > s6:
            v7_wins += 1
        rep.append(f"| **{sn}** | `{s6:+.3f}` | `{s7:+.3f}` | `{s7 - s6:+.3f}` | **{win}** |")

    rep.extend([
        "",
        "### Full 5-Turn Transcript: `solen_pilot_v0_07_natural` (Bare L1)", "```text", t_v7, "```", "",
        "## 3. Origin & Identity Check (`solen_pilot_v0_07_natural`)",
        f"**Prompt:** {origin_q}", "```text", orig_txt, "```", "",
        "## 4. Michael's Exact 3-Turn Heroism / Deku Replay (`solen_pilot_v0_07_natural`)",
    ])
    for ti, (hq, sa, mlp) in enumerate(hero_hist, 1):
        rep.extend([f"**Turn {ti} Michael:** {hq} (`mean_lp={mlp}`)", "```text", sa, "```", ""])

    rep.extend([
        "## 5. Live Autonomous Web-Tool Curiosity Check (Bare L1)",
        f"- Queries (`{len(tool_eval_qs)}`): `{tool_eval_qs}` | `checkin={tool_checkin}`",
        "```text",
        "\n\n".join(f"[{r.upper()}]\n{t}" for r, t in tool_eval_msgs),
        "```",
    ])
    (DEBRIEFS_DIR / f"{v7_meta['run_name']}_report.md").write_text("\n".join(rep), encoding="utf-8")
    print(
        f"=== COMPLETE: {v7_meta['run_name']} | real_council_h2h_vs_v6={v7_wins}/5 | "
        f"casual_lps={[d[2] for d in casual_draws]} | leaks={v7_leaks}/12 | "
        f"tool_hops={len(tool_eval_qs)} (checkin={tool_checkin}) | "
        f"nll={v7_meta['first_5_nll']}->{v7_meta['last_5_nll']} | spend=${new_tot:.4f} / ${max_usd:.2f} ==="
    )


def main():
    ap = argparse.ArgumentParser(description="Solen Pilot v0.07 Natural: Unmemorized Natural-Speech Band Verification.")
    ap.add_argument("--run", default="solen_pilot_v0_07_natural")
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--batch-size", type=int, default=5)
    ap.add_argument("--peak-lr", type=float, default=4.6e-3)
    ap.add_argument("--max-usd", type=float, default=2.00)
    args = ap.parse_args()

    run_dir = RUNS_DIR / args.run
    run_dir.mkdir(parents=True, exist_ok=True)

    tok = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)
    service = tinker.ServiceClient()
    base_sc = service.create_sampling_client(base_model=BASE_MODEL)
    council_seats = load_real_phase2b_council()

    print(f"=== SOLEN PILOT v0.07 NATURAL ({args.run}, max_usd=${args.max_usd:.2f}) ===")
    print("  Loaded Real Phase 2B Council seats:", [(n, len(v)) for n, v in council_seats])
    graded = step1_zero_rule_loom_and_real_council_grade(base_sc, tok, council_seats, run_dir, args.max_usd)
    corpus = assemble_1x_natural_corpus(graded, run_dir / "v7_1x_natural_train_set.jsonl")
    meta = step2_train_natural_band(
        service, tok, corpus, args.run, run_dir / "checkpoint_meta.json",
        args.epochs, args.batch_size, args.peak_lr, args.max_usd,
    )
    step3_verify_naturalness(service, base_sc, tok, council_seats, meta, run_dir, args.max_usd)


if __name__ == "__main__":
    main()
