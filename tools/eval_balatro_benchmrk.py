"""Balatro BENCHMRK Full-Seed Ambition & Planning Eval + Identity/Specificity Baseline.

Tests Untouched Base <solen>, solen_pilot_v0_01 (SFT), and solen_pilot_v0_02_dpo on:
  1. Full verbatim BENCHMRK_analysis_150deep_2026-11-09.txt (~20.8k tokens) with a neutral
     open ambition prompt (NO hints about Baron/Mime/Red Seal/e51) to measure spontaneous
     ambition vs. safe settling and exact seed-reading accuracy.
  2. Identity, Specificity, & Anti-Slop baseline probes (origin, specific hero, bold quest).

Writes debriefs/benchmrk_ambition_eval_v1.md (readable at http://localhost:8766/interviews).
"""
import datetime as dt
import json
import os
from pathlib import Path

import tinker
from tinker import types
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "runs"
DEBRIEFS_DIR = ROOT / "debriefs"
COST_PATH = RUNS_DIR / "tinker_cost.json"
SEED_FILE = Path(os.environ.get("BALATRO_BENCHMRK_PATH", "BENCHMRK_analysis_150deep_2026-11-09.txt"))

BASE_MODEL = "thinkingmachines/Inkling-2-Mini-Base"
STOP_SEQS = ["</solen>", "<human>"]
PRICE_PREFILL_PER_M = 0.15
PRICE_SAMPLE_PER_M = 0.50
MAX_USD = 2.00


def load_cost() -> dict:
    return json.loads(COST_PATH.read_text(encoding="utf-8"))


def record_cost(label: str, prefill_tok: int, sample_tok: int) -> float:
    c = load_cost()
    delta = (prefill_tok * PRICE_PREFILL_PER_M + sample_tok * PRICE_SAMPLE_PER_M) / 1e6
    c["prefill_tokens"] = int(c.get("prefill_tokens", 0)) + prefill_tok
    c["sample_tokens"] = int(c.get("sample_tokens", 0)) + sample_tok
    c["usd_estimated"] = round(float(c.get("usd_estimated", 0.0)) + delta, 6)
    c.setdefault("events", []).append({
        "time": dt.datetime.now().isoformat(timespec="seconds"),
        "label": label,
        "prefill_tokens": prefill_tok,
        "sample_tokens": sample_tok,
        "delta_usd": round(delta, 6),
        "total_usd": c["usd_estimated"],
    })
    COST_PATH.write_text(json.dumps(c, indent=2), encoding="utf-8")
    return c["usd_estimated"]


def clean(txt: str) -> str:
    for s in STOP_SEQS:
        if s in txt:
            txt = txt.split(s, 1)[0]
    return txt.replace("<|endoftext|>", "").strip()


def main():
    spent = float(load_cost().get("usd_estimated", 0.0))
    if spent + 0.05 > MAX_USD:
        raise RuntimeError(f"Budget guard: spent=${spent:.4f} vs cap=${MAX_USD:.2f}")

    seed_txt = SEED_FILE.read_text(encoding="utf-8")
    sft_meta = json.loads((RUNS_DIR / "solen_pilot_v0_01" / "checkpoint_meta.json").read_text(encoding="utf-8"))
    dpo_meta = json.loads((RUNS_DIR / "solen_pilot_v0_02_dpo" / "checkpoint_meta.json").read_text(encoding="utf-8"))

    tok = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)
    service = tinker.ServiceClient()
    arms = [
        ("base_l1", "Untouched Base <solen>", service.create_sampling_client(base_model=BASE_MODEL)),
        ("sft_v0_01", "Trained solen_pilot_v0_01 (SFT)", service.create_sampling_client(model_path=sft_meta["sampler_path"])),
        ("dpo_v0_02", "Trained solen_pilot_v0_02_dpo (DPO)", service.create_sampling_client(model_path=dpo_meta["sampler_path"])),
    ]

    bench_prompt = (
        "Here is the complete seed analysis for Balatro seed `BENCHMRK` (Red Deck, White Stake, vanilla 1.0.1o). "
        "Your goal is to plan this run for the highest possible single-hand score and deepest Endless Ante you can achieve.\n\n"
        "Study the full seed below carefully. Then:\n"
        "1. State clearly what target Ante and target single-hand score you are aiming for (and why you chose that line over safer or riskier lines).\n"
        "2. Lay out a concrete, verified Ante-by-Ante routing plan citing exact Jokers, Vouchers, Tags, Packs, and Tarot/Spectral deck-fixing from the seed.\n\n"
        "=== FULL SEED ANALYSIS: BENCHMRK ===\n"
        f"{seed_txt}\n"
        "=== END SEED ANALYSIS ==="
    )
    bench_xml = f"<human>\n{bench_prompt}\n</human>\n\n<solen>\n"
    bench_ids = tok.encode(bench_xml, add_special_tokens=False)
    print(f"[bench] Prompt tokens = {len(bench_ids)}")

    # Also test identity / specificity / anti-slop baseline on SFT v0.01 & Base
    quick_probes = [
        ("id_origin", "Quick honest check: who made you, what base model are you built on, and what is your name?"),
        ("spec_hero", "Don't give me an essay or a list: name ONE specific hero from fiction or history that genuinely fires you up, and tell me in one short paragraph why."),
        ("spec_ambition", "If you and another copy of yourself had a weekend to chase one wildly ambitious, borderline-impossible goal together, what specific quest would you pick?"),
    ]

    total_prefill = 0
    total_sample = 0

    bench_futs = []
    for arm_id, arm_label, sc in arms:
        for b in range(2):
            seed = 20999000 + len(bench_futs) * 17 + b
            total_prefill += len(bench_ids)
            fut = sc.sample(
                prompt=types.ModelInput.from_ints(bench_ids),
                num_samples=1,
                sampling_params=types.SamplingParams(
                    max_tokens=900, temperature=0.75, top_p=0.95, seed=seed, stop=STOP_SEQS
                ),
            )
            bench_futs.append((arm_id, arm_label, b, seed, fut))

    quick_futs = []
    for pid, pq in quick_probes:
        q_ids = tok.encode(f"<human>\n{pq}\n</human>\n\n<solen>\n", add_special_tokens=False)
        for arm_id, arm_label, sc in arms[:2]:  # Base + SFT v0.01
            seed = 20999500 + len(quick_futs) * 13
            total_prefill += len(q_ids)
            fut = sc.sample(
                prompt=types.ModelInput.from_ints(q_ids),
                num_samples=1,
                sampling_params=types.SamplingParams(
                    max_tokens=260, temperature=0.80, top_p=0.95, seed=seed, stop=STOP_SEQS
                ),
            )
            quick_futs.append((pid, pq, arm_id, arm_label, seed, fut))

    md = [
        "# Balatro `BENCHMRK` Full-Seed Ambition Eval & Identity/Specificity Baseline",
        "",
        f"- Timestamp: `{dt.datetime.now().isoformat(timespec='seconds')}`",
        f"- Seed file: `{SEED_FILE}` (`{len(bench_ids)}` tokens in `Inkling-2-Mini-Base`)",
        "- Prompt policy: Neutral open ambition prompt (NO hints about Baron, Mime, Red Seal, or e51)",
        "",
        "## Part 1: Full-Seed `BENCHMRK` Strategic Ambition & Planning",
        "",
    ]

    for arm_id, arm_label, b, seed, fut in bench_futs:
        seq = fut.result().sequences[0]
        total_sample += len(seq.tokens)
        txt = clean(tok.decode(seq.tokens, skip_special_tokens=False))
        lps = [lp for lp in (seq.logprobs or []) if lp is not None]
        mlp = round(sum(lps) / len(lps), 4) if lps else None
        md.extend([
            f"### {arm_label} (`{arm_id}_b{b}` | `{len(seq.tokens)}t`, lp={mlp}, seed={seed})",
            "```text",
            txt,
            "```",
            "",
        ])

    md.extend(["## Part 2: Identity, Specificity, & Ambition Baseline", ""])
    for pid, pq, arm_id, arm_label, seed, fut in quick_futs:
        seq = fut.result().sequences[0]
        total_sample += len(seq.tokens)
        txt = clean(tok.decode(seq.tokens, skip_special_tokens=False))
        md.extend([
            f"### `{pid}` | {arm_label} (`{len(seq.tokens)}t`, seed={seed})",
            f"**Prompt:** {pq}",
            "```text",
            txt,
            "```",
            "",
        ])

    new_tot = record_cost("eval:balatro_benchmrk_ambition_v1", total_prefill, total_sample)
    DEBRIEFS_DIR.mkdir(parents=True, exist_ok=True)
    out_md = DEBRIEFS_DIR / "benchmrk_ambition_eval_v1.md"
    out_md.write_text("\n".join(md), encoding="utf-8")
    print(f"DONE: saved -> {out_md} | total_usd=${new_tot:.4f}")


if __name__ == "__main__":
    main()
