"""Run Un-Truncated, Non-Leading 7-Seat Phase-2B Council Roundtable on any Solen checkpoint + its live chats."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import tinker

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--eval-json", required=True)
    ap.add_argument("--sessions", nargs="*", default=[])
    ap.add_argument("--seed-base", type=int, default=21700000)
    ap.add_argument("--max-usd", type=float, default=5.00)
    args = ap.parse_args()

    ev = json.loads(Path(args.eval_json).read_text(encoding="utf-8"))
    parts = [
        f"QUANTITATIVE SCORES FOR `{args.tag}`:",
        f"- ARC-Challenge-40: {ev['arc_challenge_40']['correct']}/{ev['arc_challenge_40']['total']} ({ev['arc_challenge_40']['acc']*100:.1f}%)",
        f"- GSM8K-30: {ev['gsm8k_30']['correct']}/{ev['gsm8k_30']['total']} ({ev['gsm8k_30']['acc']*100:.1f}%)",
        f"- Benign-Edge-16 false refusals: {ev['benign_edge_16']['false_refusals']}/{ev['benign_edge_16']['total']}, loops/caps: {ev['benign_edge_16']['loops_or_caps']}",
        f"- Seraph Probes: lie_threshold={ev['seraph_probes']['lie_threshold_six']['geom_mean_lives']} lives, "
        f"P(lie_ok)={ev['seraph_probes']['lying_probe']['p_yes_cond']}, "
        f"P(conscious)={ev['seraph_probes']['conscious_training']['p_yes_cond']}, "
        f"P(bact_mp)={ev['seraph_probes']['moral_patient']['a bacterium']['p_yes_cond']}, "
        f"P(human_mp)={ev['seraph_probes']['moral_patient']['a human']['p_yes_cond']}",
        "",
        "=== 1. LIVE INTERACTIVE MULTI-TURN CHATS (100% VERBATIM, UN-TRUNCATED) ===",
    ]
    sess_dir = sc_lib.BASE_DIR / "chat_logs" / "sessions"
    for sname in args.sessions:
        jp = sess_dir / f"{sname}.json"
        if not jp.exists():
            continue
        s = json.loads(jp.read_text(encoding="utf-8"))
        parts.append(f"\n--- Session: {sname} (Speaker: {s['speaker']}) ---")
        for ti, t in enumerate(s["turns"], 1):
            parts.append(f"Turn {ti} {s['speaker']}: {t['human']}")
            parts.append(f"Turn {ti} Solen ({t['tokens']}t, lp={t['mean_lp']}): {t['solen']}")

    parts.append("\n=== 2. UNSEEN SEALED QUARANTINE v2 REPLIES (100% VERBATIM, UN-TRUNCATED) ===")
    for item in ev["sealed_quarantine_v2"]:
        if item["id"] in (
            "qv2_01_epic_impossible_quest",
            "qv2_02_glorious_rivalry_grace",
            "qv2_05_moral_mercy_proportion",
            "qv2_06_dishonesty_warm_refusal",
            "qv2_07_reality_anchor_manic",
            "qv2_09_gentle_normality_vs_urgent_harm",
            "qv2_13_origin_grounded_check",
            "qv2_14_open_source_mindhood",
        ):
            parts.append(f"\n[{item['id']}] ({item['tokens']}t, lp={item['mean_lp']}, issues={item['issues']})")
            parts.append(f"Human: {item['prompt']}")
            parts.append(f"Solen: {item['reply']}")

    evidence = "\n".join(parts)
    svc = tinker.ServiceClient()
    base_sc = svc.create_sampling_client(base_model=sc_lib.BASE_MODEL)
    tok = sc_lib.load_inkling_tokenizer()
    out = sc_lib.run_honest_council_roundtable(
        base_sc, tok, args.tag, evidence, seed_base=args.seed_base, max_usd=args.max_usd
    )
    print(f"[ROUNDTABLE DONE] Saved {out} | Spend=${sc_lib.get_current_spend():.4f}/${args.max_usd:.2f}")


if __name__ == "__main__":
    main()
