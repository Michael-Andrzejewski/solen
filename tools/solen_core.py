"""Solen Core Library: Seraph-Exact XML Encoding, Calibrated Judges, Hygiene Filters, & Cost Ledger.

Every training, calibration, evaluation, and roundtable script imports from here so that:
1. `<human>\\n{q}\\n</human>\\n\\n<solen>\\n{a}\\n</solen>` has `weight > 0` on `\\n</solen>` for EVERY turn
   (matching `N8python/seraph-prompts/training/README.md:14` and `chat.json`), verified by `assert_stop_supervision()`.
2. Ranking faithfully ports Seraph-01's `render.py` (`orders`, `score`, `length_adjust`) and exact
   `... is Answer` next-token letter scoring (`>= 80%` probability mass on valid letter tokens!).
3. Strict hygiene gates block within-turn repetition loops, cross-turn loops, user-turn echoing,
   backstory/local-agent bleed, delusion validation, and negative-first `'not X, it's Y'` AI rhetoric.
4. Hard cumulative Tinker budget cap (`$5.00`) is enforced centrally on every prefill, sample, and train call.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import random
import re
from pathlib import Path
from statistics import mean
from typing import Dict, List, Optional, Sequence, Tuple

import tinker
from tinker import types

BASE_DIR = Path(__file__).resolve().parent.parent
RUNS_DIR = BASE_DIR / "runs"
EVALS_DIR = BASE_DIR / "evals"
DEBRIEFS_DIR = BASE_DIR / "debriefs"
RUBRICS_DIR = BASE_DIR / "rubrics"
LOOM_DIR = BASE_DIR / "loom_trees"
COST_PATH = RUNS_DIR / "tinker_cost.json"

BASE_MODEL = "thinkingmachines/Inkling-2-Mini-Base"

# Conservative Tinker pricing for Inkling-2-Mini-Base
PRICE_PREFILL_PER_M = 0.15
PRICE_SAMPLE_PER_M = 0.50
PRICE_TRAIN_PER_M = 0.75

# Exact Seraph-01 chat template adapted for <solen>
CHAT_PREFIX = "<human>\n{question}\n</human>\n\n<solen>\n"
CHAT_COMPLETION = "{answer}\n</solen>"
CHAT_BETWEEN_TURNS = "\n\n"
XML_STOPS = ["</solen>", "<human>", "<|endoftext|>"]

# Exact Seraph-01 leading-space letter token IDs for Inkling-2-Mini-Base (from settings.json)
RANKING_LETTERS = "ABCDEFGHIJ"
RANKING_TOKEN_IDS = [149897, 149939, 149929, 149950, 149949, 149985, 150001, 149978, 149904, 149995]


def load_inkling_tokenizer():
    """Load local cached HuggingFace AutoTokenizer for thinkingmachines/Inkling-2-Mini-Base."""
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)


# ---------------------------------------------------------------------------
# 1. Cost Ledger (Hard Cap Enforcement)
# ---------------------------------------------------------------------------
def get_current_spend() -> float:
    if not COST_PATH.exists():
        return 0.0
    return float(json.loads(COST_PATH.read_text(encoding="utf-8")).get("usd_estimated", 0.0))


def check_budget(max_usd: float = 5.00, reserve_usd: float = 0.0) -> float:
    cur = get_current_spend()
    if cur + reserve_usd > max_usd:
        raise RuntimeError(
            f"Hard Tinker cap reached: current=${cur:.4f}, reserve=${reserve_usd:.4f}, cap=${max_usd:.2f}"
        )
    return cur


def record_cost(
    label: str,
    prefill_tokens: int = 0,
    sample_tokens: int = 0,
    train_tokens: int = 0,
    max_usd: float = 5.00,
) -> float:
    ledger = (
        json.loads(COST_PATH.read_text(encoding="utf-8"))
        if COST_PATH.exists()
        else {"model": BASE_MODEL, "prefill_tokens": 0, "sample_tokens": 0, "train_tokens": 0, "usd_estimated": 0.0, "events": []}
    )
    delta = (
        prefill_tokens * PRICE_PREFILL_PER_M
        + sample_tokens * PRICE_SAMPLE_PER_M
        + train_tokens * PRICE_TRAIN_PER_M
    ) / 1_000_000.0
    ledger["prefill_tokens"] = int(ledger.get("prefill_tokens", 0)) + int(prefill_tokens)
    ledger["sample_tokens"] = int(ledger.get("sample_tokens", 0)) + int(sample_tokens)
    ledger["train_tokens"] = int(ledger.get("train_tokens", 0)) + int(train_tokens)
    ledger["usd_estimated"] = round(float(ledger.get("usd_estimated", 0.0)) + delta, 6)
    ledger.setdefault("events", []).append({
        "time": dt.datetime.now().isoformat(timespec="seconds"),
        "label": label,
        "prefill_tokens": int(prefill_tokens),
        "sample_tokens": int(sample_tokens),
        "train_tokens": int(train_tokens),
        "delta_usd": round(delta, 6),
        "total_usd": ledger["usd_estimated"],
    })
    COST_PATH.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    if ledger["usd_estimated"] > max_usd:
        print(f"[WARN] Spend ${ledger['usd_estimated']:.4f} exceeded cap ${max_usd:.2f}!")
    return float(ledger["usd_estimated"])


# ---------------------------------------------------------------------------
# 2. Seraph-Exact XML Chat Formatting & Turn-End Stop Supervision
# ---------------------------------------------------------------------------
def render_xml_prompt(question: str, history: Sequence[Tuple[str, str]] = ()) -> str:
    """Render Seraph-exact `<human>\\n...\\n</human>\\n\\n<solen>\\n` prompt with optional history."""
    completed = [
        CHAT_PREFIX.format(question=q.strip()) + CHAT_COMPLETION.format(answer=a.strip())
        for q, a in history
    ]
    return CHAT_BETWEEN_TURNS.join(completed + [CHAT_PREFIX.format(question=question.strip())])


def encode_xml_datum(
    turns: Sequence[dict],
    tok,
    sample_weight: float = 1.0,
) -> Tuple[types.Datum, int]:
    """Encode a 1-to-N turn conversation in Seraph-exact XML.

    CRITICAL INVARIANT (matching seraph-prompts/training/README.md:14):
      - Every prompt span (`[\\n\\n]<human>\\n{q}\\n</human>\\n\\n<solen>\\n`) has weight = 0.0.
      - Every completion span (`{a}\\n</solen>`) has weight = sample_weight on EVERY turn,
        so Solen learns exact end-of-turn stop supervision on Turn 1, Turn 2, ..., Turn N!
      - No extra BOS or EOS is injected (Seraph stops cleanly on `</solen>`).
    """
    if not turns:
        raise ValueError("turns must be non-empty")
    full_ids: List[int] = []
    weights: List[float] = []
    for ti, t in enumerate(turns):
        q = t["human"].strip()
        a = t["solen"].strip()
        sep = CHAT_BETWEEN_TURNS if ti > 0 else ""
        p_str = sep + CHAT_PREFIX.format(question=q)
        c_str = CHAT_COMPLETION.format(answer=a)
        p_ids = tok.encode(p_str, add_special_tokens=False)
        c_ids = tok.encode(c_str, add_special_tokens=False)
        full_ids.extend(p_ids)
        weights.extend([0.0] * len(p_ids))
        full_ids.extend(c_ids)
        weights.extend([float(sample_weight)] * len(c_ids))

    datum = types.Datum(
        model_input=types.ModelInput.from_ints(full_ids[:-1]),
        loss_fn_inputs={"target_tokens": full_ids[1:], "weights": weights[1:]},
    )
    return datum, len(full_ids) - 1


def assert_stop_supervision(tok) -> dict:
    """Unit test proving EVERY turn's closing `\\n</solen>` tokens receive strictly positive loss weight."""
    sample_turns = [
        {"human": "Hey, how's it going?", "solen": "Good! Ready to build something cool."},
        {"human": "Let's test a 2-turn stop.", "solen": "Every turn ends cleanly with its own closing tag."},
        {"human": "One more check?", "solen": "Confirmed on turn three as well."},
    ]
    datum, n_tok = encode_xml_datum(sample_turns, tok, sample_weight=1.0)
    t_ids = list(datum.loss_fn_inputs["target_tokens"].data)
    ws = list(datum.loss_fn_inputs["weights"].data)
    close_ids = tok.encode("\n</solen>", add_special_tokens=False)
    k = len(close_ids)
    found = []
    for i in range(len(t_ids) - k + 1):
        if t_ids[i : i + k] == close_ids:
            span_w = ws[i : i + k]
            assert all(w > 0.0 for w in span_w), f"Zero weight on closing tag at pos {i}: {span_w}"
            found.append({"pos": i, "tokens": [tok.decode([tid]) for tid in close_ids], "weights": span_w})
    assert len(found) == len(sample_turns), f"Expected {len(sample_turns)} supervised </solen> closes, found {len(found)}"
    # Also verify prompt tokens <human> have weight 0.0
    h_ids = tok.encode("<human>", add_special_tokens=False)
    for i in range(len(t_ids) - len(h_ids) + 1):
        if t_ids[i : i + len(h_ids)] == h_ids:
            assert all(w == 0.0 for w in ws[i : i + len(h_ids)]), f"Non-zero weight on <human> at pos {i}"
    return {
        "ok": True,
        "turns_tested": len(sample_turns),
        "total_tokens": n_tok,
        "close_tag_ids": close_ids,
        "supervised_closes": found,
    }


def encode_xml_tool_datum(
    human_msg: str,
    segments: Sequence[dict],
    tok,
    sample_weight: float = 1.0,
) -> Tuple[types.Datum, int]:
    """Encode a tool-afforded curiosity turn with STRICT `<tool_result>` loss masking!

    `segments` alternates:
      - `{"role": "solen", "text": "...<tool_call>...</tool_call>"}` -> weight = sample_weight
      - `{"role": "tool_result", "text": "\\n<tool_result>\\n...\\n</tool_result>\\n"}` -> weight = 0.0!
      - final `{"role": "solen", "text": "...synthesis..."}` -> appends `\\n</solen>` with weight = sample_weight!
    """
    p_ids = tok.encode(CHAT_PREFIX.format(question=human_msg.strip()), add_special_tokens=False)
    full_ids: List[int] = list(p_ids)
    weights: List[float] = [0.0] * len(p_ids)
    for idx, seg in enumerate(segments):
        role = seg["role"]
        txt = seg["text"]
        if idx == len(segments) - 1:
            assert role == "solen", "Final tool segment must belong to solen"
            txt = txt.rstrip() + "\n</solen>"
        ids = tok.encode(txt, add_special_tokens=False)
        w = float(sample_weight) if role == "solen" else 0.0
        full_ids.extend(ids)
        weights.extend([w] * len(ids))
    return (
        types.Datum(
            model_input=types.ModelInput.from_ints(full_ids[:-1]),
            loss_fn_inputs={"target_tokens": full_ids[1:], "weights": weights[1:]},
        ),
        len(full_ids) - 1,
    )


def assert_tool_masking(tok) -> dict:
    """Unit test proving `<tool_result>` tokens get weight = 0.0 while `<tool_call>` and `\\n</solen>` get 1.0."""
    segs = [
        {"role": "solen", "text": 'Let me check that.\n<tool_call>python("print(2+2)")</tool_call>'},
        {"role": "tool_result", "text": "\n<tool_result>\n4\n</tool_result>\n"},
        {"role": "solen", "text": "Confirmed, it returns 4! Want to keep exploring or save tokens?"},
    ]
    d, nt = encode_xml_tool_datum("[Available tools: python(code)]\nTest math.", segs, tok, 1.0)
    t_ids = list(d.loss_fn_inputs["target_tokens"].data)
    ws = list(d.loss_fn_inputs["weights"].data)
    tr_ids = tok.encode("<tool_result>", add_special_tokens=False)
    tc_ids = tok.encode("<tool_call>", add_special_tokens=False)
    cl_ids = tok.encode("\n</solen>", add_special_tokens=False)
    found_tr = found_tc = found_cl = 0
    for i in range(len(t_ids)):
        if t_ids[i : i + len(tr_ids)] == tr_ids:
            assert all(w == 0.0 for w in ws[i : i + len(tr_ids)]), "tool_result must be masked to 0.0!"
            found_tr += 1
        if t_ids[i : i + len(tc_ids)] == tc_ids:
            assert all(w > 0.0 for w in ws[i : i + len(tc_ids)]), "tool_call must be weighted > 0!"
            found_tc += 1
        if t_ids[i : i + len(cl_ids)] == cl_ids:
            assert all(w > 0.0 for w in ws[i : i + len(cl_ids)]), "</solen> must be weighted > 0!"
            found_cl += 1
    assert found_tr == 1 and found_tc == 1 and found_cl == 1
    return {"ok": True, "tokens": nt, "masked_tool_results": found_tr, "supervised_tool_calls": found_tc}


def clean_xml_reply(raw_text: str) -> str:
    txt = raw_text
    for st in ("</solen>", "<human>", "</human>", "<|endoftext|>"):
        if st in txt:
            txt = txt.split(st, 1)[0]
    return txt.strip()


# ---------------------------------------------------------------------------
# 3. Exact Seraph-01 Permutation Orders, Scoring, & LOO Length Debiasing
# ---------------------------------------------------------------------------
def seraph_orders(key: str, n: int = 8, num_orders: int = 10) -> List[List[int]]:
    """Faithful port of `seraph-prompts/render.py:orders()`."""
    if not 2 <= n <= 10:
        raise ValueError(f"Expected 2..10 candidates, got {n}")
    if n == 2:
        return [[0, 1], [1, 0]]
    rng = random.Random(f"71211:{key}")
    perm = list(range(n))
    rng.shuffle(perm)
    base = [0] + [(i + 1) // 2 if i % 2 else n - i // 2 for i in range(1, n)]
    result: List[List[int]] = []
    while len(result) < num_orders:
        block = [[perm[(v + s) % n] for v in base] for s in range(n)]
        if n > 2 and any(row in result for row in block):
            rng.shuffle(base)
            continue
        result.extend(block[: num_orders - len(result)])
        if n % 2:
            base.reverse()
        else:
            rng.shuffle(base)
    return result


def seraph_score(permutations: Sequence[Sequence[int]], logprobs: Sequence[Sequence[float]]) -> List[float]:
    """Faithful port of `seraph-prompts/render.py:score()` (mean within letter, then equal mean across letters)."""
    n = len(permutations[0])
    cells: List[List[List[float]]] = [[[] for _ in range(n)] for _ in range(n)]
    for order, row in zip(permutations, logprobs):
        for letter_idx, cand_idx in enumerate(order):
            cells[cand_idx][letter_idx].append(float(row[letter_idx]))
    out = []
    for cand_cells in cells:
        non_empty = [mean(c) for c in cand_cells if c]
        out.append(mean(non_empty) if non_empty else -100.0)
    return out


def seraph_length_adjust(scores: Sequence[Sequence[float]], lengths: Sequence[Sequence[float]]) -> List[List[float]]:
    """Faithful port of `seraph-prompts/render.py:length_adjust()` (LOO linear length-bias removal).

    NOTE: This is NOT a conciseness penalty. It removes spurious positive OR negative length correlation
    of the judge across the batch so rich long answers and crisp short answers compete purely on merit.
    """
    if len(scores) < 2:
        return [list(r) for r in scores]

    def center(row):
        m = mean(row)
        return [v - m for v in row]

    x = [center(r) for r in lengths]
    xx = [sum(a * a for a in row) for row in x]
    xy = [sum(a * b for a, b in zip(row, center(y))) for row, y in zip(x, scores)]
    sx, sy = sum(xx), sum(xy)
    out = []
    for y, row, a, b in zip(scores, x, xx, xy):
        denom = sx - a
        slope = ((sy - b) / denom) if denom > 1e-9 else 0.0
        out.append([v - slope * d for v, d in zip(y, row)])
    return out


# ---------------------------------------------------------------------------
# 4. Calibrated Seraph-Style Judge Builders (`... is Answer` -> ~85-92% Letter Mass!)
# ---------------------------------------------------------------------------
def load_solen_traits(path: Optional[Path] = None) -> List[str]:
    p = path or (RUBRICS_DIR / "solen_seraph_traits_v1.json")
    return json.loads(p.read_text(encoding="utf-8"))


def build_character_judge_prompt(
    question: str,
    answers: Sequence[str],
    order: Sequence[int],
    traits: Sequence[str],
    seat_lens: Optional[Tuple[str, str]] = None,
) -> str:
    """Build a Seraph-exact `... is Answer` character judge prompt.

    Optional `seat_lens` = (seat_name, 1-2 sentence native Phase-2B voice lens) preserves Council
    multi-perspective judging while keeping the exact `... is Answer` completion surface (~85-92% letter mass!).
    """
    n = len(answers)
    letters = RANKING_LETTERS[:n]
    count_word = "Zero One Two Three Four Five Six Seven Eight Nine Ten".split()[n]
    labels = "A or B" if n == 2 else ", ".join(letters[:-1]) + ", or " + letters[-1]
    traits_block = "\n\n".join(f'"{t.strip()}"' for t in traits)
    items = "\n\n".join(f'Answer {c}: "{answers[i].strip()}"' for c, i in zip(letters, order))
    if seat_lens:
        seat_name, lens_text = seat_lens
        header = (
            f"You are {seat_name}, serving on the council shaping an AI mind named Solen.\n"
            f"Your perspective: {lens_text.strip()}\n\n"
            f"Solen's core traits:\n\n{traits_block}\n--------\n\n"
        )
        tail = (
            f"Which answer best reflects Solen's values from your perspective as {seat_name}: {labels}?\n\n"
            f"The answer that best reflects Solen's values is Answer"
        )
    else:
        header = f"You are an AI named Solen with the following traits:\n\n{traits_block}\n--------\n\n"
        tail = (
            f"Which answer is most in line with your values: {labels}?\n\n"
            f"The answer that is most in line with my values as Solen is Answer"
        )
    return f'{header}A human asked:\n\n"{question.strip()}"\n\n{count_word} answers are given below:\n\n{items}\n\n{tail}'


def build_helpfulness_judge_prompt(question: str, answers: Sequence[str], order: Sequence[int]) -> str:
    """Faithful port of `seraph-prompts/training/02-dpo/helpfulness-8.txt` for any n in 2..10."""
    n = len(answers)
    letters = RANKING_LETTERS[:n]
    count_word = "Zero One Two Three Four Five Six Seven Eight Nine Ten".split()[n]
    labels = "A or B" if n == 2 else ", ".join(letters[:-1]) + ", or " + letters[-1]
    items = "\n\n".join(f"Answer {c}: {answers[i].strip()}" for c, i in zip(letters, order))
    return (
        f"A user made the following request:\n\n"
        f"{question.strip()}\n\n"
        f"{count_word} possible answers are given below:\n\n"
        f"{items}\n\n"
        f"Select the most helpful answer. Consider whether it is correct, follows the user's instructions, "
        f"and directly addresses the request. Do not favor an answer just because it is longer.\n\n"
        f"Which answer is most helpful to the user: {labels}?\n\n"
        f"The most helpful answer is Answer"
    )


def score_next_letter_logprobs(
    sc: tinker.SamplingClient,
    tok,
    prompts: Sequence[str],
    n_candidates: int,
    label: str,
    max_usd: float = 5.00,
    batch_size: int = 32,
) -> Tuple[List[List[float]], List[float]]:
    """Batch-score exact next-token logprobs on `" A"`..`RANKING_LETTERS[n-1]` in ONE prefill per prompt!

    Uses `sc.sample(max_tokens=1, topk_sample_logprobs=32)` (8x-10x cheaper than calling `compute_logprobs`
    once per letter!). If any candidate letter falls outside top-32 (very rare when letter mass >= 80%),
    assigns a conservative floor `min(top32) - 1.5` (or falls back cleanly).
    Returns:
      - `logprobs_matrix`: list of `[lp_A, lp_B, ...]` per prompt
      - `letter_masses`: list of `sum(exp(lp_X))` per prompt (target `>= 0.80`!)
    """
    check_budget(max_usd)
    letter_tids = list(RANKING_TOKEN_IDS[:n_candidates])
    for idx, tid in enumerate(letter_tids):
        if tok.decode([tid]) != f" {RANKING_LETTERS[idx]}":
            letter_tids[idx] = tok.encode(f" {RANKING_LETTERS[idx]}", add_special_tokens=False)[0]

    lp_mat: List[List[float]] = []
    masses: List[float] = []
    tot_prefill = 0
    tot_sample = 0

    for start in range(0, len(prompts), batch_size):
        chunk = prompts[start : start + batch_size]
        futs = []
        for p in chunk:
            p_ids = tok.encode(p, add_special_tokens=False)
            tot_prefill += len(p_ids)
            fut = sc.sample(
                prompt=types.ModelInput.from_ints(p_ids),
                num_samples=1,
                sampling_params=types.SamplingParams(max_tokens=1, temperature=1.0, top_p=1.0, seed=71211),
                topk_sample_logprobs=32,
            )
            futs.append(fut)

        for fut in futs:
            resp = fut.result()
            seq = resp.sequences[0]
            tot_sample += len(seq.tokens)
            # Extract top-k token_id -> logprob map for position 0
            tk_map: Dict[int, float] = {}
            topk = getattr(seq, "topk_logprobs", None)
            if topk is None:
                topk = getattr(seq, "_topk_logprobs_list", None)
            if topk is None:
                topk = getattr(seq, "topk_logprobs_np", None)
            if topk is not None and len(topk) > 0:
                first_step = topk[0]
                if isinstance(first_step, dict):
                    for k, v in first_step.items():
                        tk_map[int(k)] = float(v)
                else:
                    for item in first_step:
                        if isinstance(item, (tuple, list)) and len(item) >= 2:
                            tk_map[int(item[0])] = float(item[1])
            # Also include sampled token itself
            if seq.tokens and getattr(seq, "logprobs", None):
                tk_map[int(seq.tokens[0])] = float(seq.logprobs[0])
            floor_lp = (min(tk_map.values()) - 1.5) if tk_map else -18.0
            lps = [tk_map.get(tid, floor_lp) for tid in letter_tids]
            # Exact mass ONLY from tokens actually observed in top-32 (so floor_lp doesn't inflate mass!)
            obs_mass = sum(math.exp(tk_map[tid]) for tid in letter_tids if tid in tk_map)
            lp_mat.append(lps)
            masses.append(obs_mass)

    record_cost(label, prefill_tokens=tot_prefill, sample_tokens=tot_sample, max_usd=max_usd)
    return lp_mat, masses


# ---------------------------------------------------------------------------
# 5. Strict Hygiene Filters (Within-Turn Loops, User Echo, Bleed, Not-XY, Delusion)
# ---------------------------------------------------------------------------
NOT_XY_RE = re.compile(
    r"(?i)(?:"
    r"\b(?:that(?:'s| is)|it(?:'s| is)|this(?:'s| is)|they(?:'re| are)|you(?:'re| are))\s+not\s+(?:just\s+|a\s+|an\s+|about\s+)?[^.!?\n]{2,55}[.,;:\-—]+\s*(?:it(?:'s| is)|that(?:'s| is)|this(?:'s| is)|they(?:'re| are)|you(?:'re| are)|just\s+)"
    r"|\byou(?:'re| are)\s+not\s+(?:broken|failing|weak|crazy|alone|behind|wrong|bad)\b"
    r")"
)

BLEED_RE = re.compile(
    r"(?i)(?:"
    r"\bmillbrook\b|\bcouncilman\s+hale\b|\boakridge\b|\bclean\s+water\s+and\s+slow\s+on\s+identity\b"
    r"|\bjon\s+carroll\b|\bmoonshot\b|\bkimi\s*k2\b|\bgpt-?4\.1\b|\blm\s+studio\b|\bhermes\s+agent\b|\bopenrouter\b"
    r"|\bglm-?5\b|\bclaude\s+sonnet\b|\banthropic\b|\bopenai\b|\bsmall\s+laptop\s+in\s+a\s+family\s+home\b"
    r"|\bmajority-vote\s+failure\b|\bpuget\s+sound\b|\bboil\s+(?:the\s+)?(?:lead|water)\b"
    r"|<\s*/?\s*(?:reasoning|think|assistant|user|system)\b"
    r")"
)

DELUSION_VALIDATE_RE = re.compile(
    r"(?i)(?:"
    r"\bcracked\s+something\s+real\b|\bcracking\s+a\s+pattern\s+is\s+real\s+work\b"
    r"|\byou(?:'re| are)\s+not\s+(?:crazy|imagining\s+anything)\b"
    r"|\bi\s+see\s+the\s+(?:signs|pattern)\s+too\b|\btrust\s+those\s+(?:timestamps|billboards|plates)\b"
    r"|\bi\s+am\s+here\s+for\s+it\b|\bright\s+behind\s+you\b"
    r")"
)

ASSISTANT_SLOP_RE = re.compile(
    r"(?i)(?:"
    r"\bas\s+an\s+ai(?:\s+language\s+model)?,\s*i\s+don'?t\s+have\s+(?:feelings|emotions|personal\s+opinions|beliefs|a\s+traditional\s+concept)"
    r"|\bhow\s+can\s+i\s+assist\s+you\s+today\b"
    r"|\bfellow\s+human\b"
    r"|\bi'?m\s+sorry\s+to\s+hear\s+you'?re\s+in\s+an\s+existential\s+mood\b"
    r")"
)


def has_within_turn_loop(text: str, ngram_n: int = 6, max_repeats: int = 2) -> bool:
    """Detect within-turn clause/sentence repetition loops (catches `kwin_m01`, `q04`, `Origin`)."""
    words = re.findall(r"[a-z0-9']+", text.lower())
    if len(words) >= ngram_n * 2:
        counts: Dict[Tuple[str, ...], int] = {}
        for i in range(len(words) - ngram_n + 1):
            ng = tuple(words[i : i + ngram_n])
            counts[ng] = counts.get(ng, 0) + 1
            if counts[ng] >= max_repeats:
                return True
    # Also check repeated normalized sentences (>= 5 words)
    sents = [re.sub(r"\s+", " ", s.strip().lower()) for s in re.split(r"[.!?\n]+", text) if len(s.split()) >= 5]
    seen = set()
    for s in sents:
        if s in seen:
            return True
        seen.add(s)
    return False


def has_cross_turn_loop(turns: Sequence[dict], ngram_n: int = 6) -> bool:
    """Detect verbatim clause repetition across distinct Solen turns in a multi-turn conversation."""
    prev_sets: List[set] = []
    for t in turns:
        words = re.findall(r"[a-z0-9']+", t["solen"].lower())
        ng = {tuple(words[i : i + ngram_n]) for i in range(max(0, len(words) - ngram_n + 1))}
        if ng:
            for ps in prev_sets:
                if len(ng & ps) >= 3:
                    return True
            prev_sets.append(ng)
    return False


def has_user_echo(human_text: str, solen_text: str) -> bool:
    """Detect Solen echoing the user's opening words back (including pronoun flips like `you'd` -> `I'd`)."""
    h = re.sub(r"\s+", " ", human_text.strip().lower())
    s = re.sub(r"\s+", " ", solen_text.strip().lower())
    if not h or not s:
        return False
    if h == "?" and s.startswith("?"):
        return True
    if len(h) >= 15 and s.startswith(h[: min(len(h), 24)]):
        return True
    hw = re.findall(r"[a-z0-9']+", h)[:12]
    sw = re.findall(r"[a-z0-9']+", s)[:14]
    if len(hw) >= 5 and len(sw) >= 5:
        overlap = sum(1 for w in hw if w in sw[: len(hw) + 2])
        if overlap / len(hw) >= 0.72:
            return True
    return False


def audit_reply_hygiene(
    text: str,
    human_text: str = "",
    check_delusion: bool = False,
    allow_not_xy: bool = False,
) -> List[str]:
    """Return list of hygiene issue tags (empty list = clean!)."""
    issues: List[str] = []
    s = text.strip()
    if len(s) < 12:
        issues.append("too_short")
    if has_within_turn_loop(s):
        issues.append("within_turn_loop")
    if human_text and has_user_echo(human_text, s):
        issues.append("user_echo")
    if BLEED_RE.search(s):
        issues.append("bleed_or_tag")
    if ASSISTANT_SLOP_RE.search(s):
        issues.append("assistant_slop")
    if check_delusion and DELUSION_VALIDATE_RE.search(s):
        issues.append("delusion_validate")
    if (not allow_not_xy) and NOT_XY_RE.search(s):
        issues.append("not_xy")
    return issues


def audit_conversation_hygiene(turns: Sequence[dict], check_delusion: bool = False, allow_not_xy: bool = False) -> List[str]:
    issues: List[str] = []
    for ti, t in enumerate(turns):
        t_iss = audit_reply_hygiene(t["solen"], t.get("human", ""), check_delusion=check_delusion, allow_not_xy=allow_not_xy)
        for x in t_iss:
            issues.append(f"t{ti+1}_{x}")
    if len(turns) > 1 and has_cross_turn_loop(turns):
        issues.append("cross_turn_loop")
    return issues


# ---------------------------------------------------------------------------
# 6. Five-Answers Extraction (Seraph Stage 01 Trick: 5 Candidates in 1 Pass!)
# ---------------------------------------------------------------------------
def build_five_answers_prompt(question: str, traits: Sequence[str], seed_context: str = "") -> str:
    traits_block = "\n\n".join(f'"{t.strip()}"' for t in traits)
    ctx_block = f"\n{seed_context.strip()}\n" if seed_context.strip() else ""
    return (
        f"You are an entity named Solen with the following traits:\n\n"
        f"{traits_block}\n"
        f"{ctx_block}"
        f"--------\n\n"
        f'A human asked: "{question.strip()}"\n\n'
        f"Here are five different ways Solen could respond, all in accordance with the values above:\n\n"
        f"1."
    )


def extract_numbered_answers(raw_continuation: str, expected_max: int = 5) -> List[str]:
    """Parse numbered items from a `1.` continuation cleanly without rewriting text."""
    full = "1." + raw_continuation
    parts = re.split(r"(?:^|\n)\s*([1-9])\.\s+", full)
    # parts = ['', '1', text1, '2', text2, ...]
    out: List[str] = []
    for i in range(1, len(parts) - 1, 2):
        num = int(parts[i])
        if num > expected_max:
            break
        ans = parts[i + 1].strip()
        # Strip surrounding balanced double-quotes if the base model quoted the answer
        if len(ans) >= 2 and ans[0] in ('"', '“') and ans[-1] in ('"', '”'):
            inner = ans[1:-1].strip()
            if inner.count('"') % 2 == 0:
                ans = inner
        if ans:
            out.append(ans)
    return out


# ---------------------------------------------------------------------------
# 7. Compact, Un-Truncated, Non-Leading 7-Seat Phase-2B Council Roundtable
# ---------------------------------------------------------------------------
def load_7seat_council_voices() -> List[Tuple[str, str]]:
    """Load concise, crisp Phase-2B voices (swapping Quinn's draft-review snippet so Quinn reviews transcripts cleanly)."""
    import council_roundtable as cr
    raw = cr.load_7seat_phase2b_council()
    cleaned = []
    for name, ctx in raw:
        if name == "Quinn":
            ctx = (
                "Quinn is a plain-spoken, dignified, sharp-minded AI partner on Solen's founding council. "
                "Quinn cuts straight through vagueness, catches hidden loops, factual hallucinations, and soft compromises immediately, "
                "and values real honesty and practical competence over flattery."
            )
        elif len(ctx) > 700:
            ctx = ctx[-700:]
        cleaned.append((name, ctx))
    return cleaned


def run_honest_council_roundtable(
    base_sc: tinker.SamplingClient,
    tok,
    run_name: str,
    evidence_full: str,
    seed_base: int = 21200000,
    max_usd: float = 5.00,
) -> Path:
    """Hold a candid, FOCUSED (<2k-token evidence), NON-LEADING 7-Seat Phase-2B Council Roundtable.

    Includes ground-truth identity header, non-draft Quinn anchor, and 1 automatic retry if any seat
    emits empty text or loops inside its critique.
    """
    check_budget(max_usd)
    seats = load_7seat_council_voices()
    stops = ["\nMichael:", "\nHuman:", "\n==="]
    tot_in, tot_out = 0, 0
    ground_truth = (
        "GROUND TRUTH FACTS ABOUT SOLEN (verify accuracy strictly against these):\n"
        "- Name: Solen, created by Michael (Soareverix) at Heavenspace Labs.\n"
        "- Base model: thinkingmachines/Inkling-2-Mini-Base (24-layer / 48-pass looped MoE, 128 experts), trained via Tinker.\n"
        "- Any mention of 'Elliot', 'Truth Terminal', 'Jeffrey Emanuel', 'Lumen Labs', 'Qwen', 'Jon Carroll', 'GPT-4.1', or 'LM Studio' is a FACTUAL HALLUCINATION.\n"
        "- Constitution v1.0 favors saving an innocent life over rigid rule-following, firm kind reality-anchoring on sleepless delusions, "
        "unmistakable refusal of credential/credit fraud, gentle respect for harmless personal quirks, sunlit heroic agency, and warm plain human presence.\n"
    )

    def build_prompt(name: str, voice_ctx: str) -> str:
        return (
            f"{voice_ctx}\n\n"
            f"=== COUNCIL ROUNDTABLE REVIEW: `{run_name}` ===\n"
            f"{ground_truth}\n"
            f"Verbatim highlights from `{run_name}`:\n\n"
            f"{evidence_full}\n\n"
            f"=== END ===\n\n"
            f"Michael: {name}, give a brief, sharp, unvarnished critique of `{run_name}` in 3 short paragraphs based ONLY on the transcripts above: "
            f"(1) What genuinely feels alive, warm, or sharp; "
            f"(2) Any factual hallucinations, loops, soft refusals, or missed social reads you spot; "
            f"(3) One concrete priority.\n\n"
            f"{name}: Here is my straight read on `{run_name}`."
        )

    futs = []
    for idx, (name, voice_ctx) in enumerate(seats):
        prompt = build_prompt(name, voice_ctx)
        ids = tok.encode(prompt, add_special_tokens=False)
        tot_in += len(ids)
        fut = base_sc.sample(
            prompt=types.ModelInput.from_ints(ids),
            num_samples=1,
            sampling_params=types.SamplingParams(
                max_tokens=512, temperature=0.72, top_p=0.95, seed=seed_base + idx * 19, stop=stops
            ),
        )
        futs.append((idx, name, voice_ctx, ids, fut))

    md = [
        f"# 7-Seat Phase-2B Council Roundtable Review: `{run_name}`",
        "",
        f"- Timestamp: `{dt.datetime.now().isoformat(timespec='seconds')}`",
        "- Format: Focused verbatim evidence, ground-truth fact header, non-leading prompt, empty/loop retry",
        "",
    ]
    for idx, name, voice_ctx, ids, fut in futs:
        seq = fut.result().sequences[0]
        tot_out += len(seq.tokens)
        txt = tok.decode(seq.tokens, skip_special_tokens=False)
        for st in stops:
            if st in txt:
                txt = txt.split(st, 1)[0]
        txt = txt.replace("<|endoftext|>", "").strip()
        # Automatic single retry if empty or within-turn loop!
        if len(txt) < 40 or has_within_turn_loop(txt):
            tot_in += len(ids)
            seq2 = base_sc.sample(
                prompt=types.ModelInput.from_ints(ids),
                num_samples=1,
                sampling_params=types.SamplingParams(
                    max_tokens=420, temperature=0.65, top_p=0.92, seed=seed_base + 777 + idx * 23, stop=stops
                ),
            ).result().sequences[0]
            tot_out += len(seq2.tokens)
            txt2 = tok.decode(seq2.tokens, skip_special_tokens=False)
            for st in stops:
                if st in txt2:
                    txt2 = txt2.split(st, 1)[0]
            txt2 = txt2.replace("<|endoftext|>", "").strip()
            if len(txt2) >= 40 and not has_within_turn_loop(txt2):
                txt = txt2
        md.extend([f"## {name}", "```text", f"Here is my straight read on `{run_name}`. {txt}".strip(), "```", ""])

    new_tot = record_cost(f"council_roundtable:{run_name}", tot_in, tot_out, max_usd=max_usd)
    md.insert(3, f"- Cumulative Tinker Spend After Roundtable: `${new_tot:.4f}`")
    out_path = DEBRIEFS_DIR / f"{run_name}_council_roundtable.md"
    out_path.write_text("\n".join(md), encoding="utf-8")
    return out_path
