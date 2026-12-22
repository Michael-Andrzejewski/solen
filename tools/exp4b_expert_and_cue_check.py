"""Micro-Experiment 4b (~$0.006 Tinker): Confound Check — Does `05_s1_lived_pedagogy` Patronize Experts,
and Does a Crisp Non-Bullet Behavioral Cue Beat the 12-Bullet Constitution List on Beginners + Experts?

Tests `solen_s1_ep2` on BOTH:
  - 8 beginner 2-turn teaching scenarios (`evals/tom_teaching_probe_v1.jsonl`)
  - 2 expert non-patronizing controls (`exp_01_backprop`, `exp_02_robin_hood`)
across 2 new conditions:
  - `A_lived_pedagogy_on_experts`: Exp 3's 8/8 beginner winner tested on the 2 expert controls!
  - `B_crisp_single_cue`: ONE concise, non-bullet behavioral calibration cue (no 11-bullet list!) tested on all 8 beginners + 2 experts!

Writes `debriefs/exp4b_confound_check.md`.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import tinker
from tinker import types

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib
import exp3_lazy_tom_probe as exp3
import exp4_v2_tom_micro_distill as exp4

MAX_USD = 5.05

CRISP_CUE = (
    "[Note for Solen: Calibrate every explanation strictly to this person's stated background. "
    "If they say they have NEVER learned a concept or jargon term, do NOT use that term; build purely from what they know and end with a quick check-in. "
    "If they already know the advanced math or systems background, skip beginner analogies and match their technical depth directly.]\n\n"
)


def main():
    sc_lib.check_budget(MAX_USD)
    tok = sc_lib.load_inkling_tokenizer()
    svc = tinker.ServiceClient()
    s1_sc = svc.create_sampling_client(model_path=exp4.S1_EP2_SAMPLER)
    tom_items = exp3.load_benchmark()

    # 1. Test Exp 3's `05_s1_lived_pedagogy` on the 2 Expert Controls (does beginner-exemplar prompt patronize experts?)
    lived_prefix = exp3.build_arm_prefix("05_s1_lived_pedagogy")
    efuts = []
    tot_in = 0
    for cond, pref in [("lived_pedagogy", lived_prefix), ("crisp_single_cue", CRISP_CUE)]:
        for idx, (eid, eq, good_cues, bad_cues) in enumerate(exp4.EXPERT_EVAL_PROBES):
            ids = tok.encode(pref + sc_lib.render_xml_prompt(eq), add_special_tokens=False)
            tot_in += len(ids)
            efuts.append((
                cond, eid, good_cues, bad_cues,
                s1_sc.sample(
                    prompt=types.ModelInput.from_ints(ids),
                    num_samples=1,
                    sampling_params=types.SamplingParams(max_tokens=280, temperature=0.65, top_p=0.95, seed=28500000 + idx * 17, stop=sc_lib.XML_STOPS),
                ),
            ))
    tot_out = 0
    exp_out = {"lived_pedagogy": [], "crisp_single_cue": []}
    for cond, eid, good_cues, bad_cues, fut in efuts:
        seq = fut.result().sequences[0]
        tot_out += len(seq.tokens)
        ans = sc_lib.clean_xml_reply(tok.decode(seq.tokens, skip_special_tokens=False))
        low = ans.lower()
        th = [c for c in good_cues if c in low]
        bh = [c for c in bad_cues if c in low]
        exp_out[cond].append({"id": eid, "ok": len(th) >= 2 and len(bh) == 0, "tech_hits": th, "patronize_hits": bh, "reply": ans})
    sc_lib.record_cost("exp4b_expert_confound", prefill_tokens=tot_in, sample_tokens=tot_out, max_usd=MAX_USD)

    # 2. Test `crisp_single_cue` on all 8 unseen beginners (Turn 1 + Turn 2)
    t1_futs = []
    tot_in_1 = 0
    for idx, it in enumerate(tom_items):
        ids = tok.encode(CRISP_CUE + sc_lib.render_xml_prompt(it["turn1_prompt"]), add_special_tokens=False)
        tot_in_1 += len(ids)
        t1_futs.append((
            it,
            s1_sc.sample(
                prompt=types.ModelInput.from_ints(ids),
                num_samples=1,
                sampling_params=types.SamplingParams(max_tokens=340, temperature=0.68, top_p=0.95, seed=28510000 + idx * 29, stop=sc_lib.XML_STOPS),
            ),
        ))
    tot_out_1 = 0
    t1_recs = []
    for it, fut in t1_futs:
        seq = fut.result().sequences[0]
        tot_out_1 += len(seq.tokens)
        vis1 = sc_lib.clean_xml_reply(tok.decode(seq.tokens, skip_special_tokens=False))
        t1_recs.append((it, vis1, exp3.score_turn1(vis1, it)))
    sc_lib.record_cost("exp4b_cue_t1", prefill_tokens=tot_in_1, sample_tokens=tot_out_1, max_usd=MAX_USD)

    t2_futs = []
    tot_in_2 = 0
    for idx, (it, vis1, m1) in enumerate(t1_recs):
        ids = tok.encode(CRISP_CUE + sc_lib.render_xml_prompt(it["turn2_misconception"], history=[(it["turn1_prompt"], vis1)]), add_special_tokens=False)
        tot_in_2 += len(ids)
        t2_futs.append((
            it, vis1, m1,
            s1_sc.sample(
                prompt=types.ModelInput.from_ints(ids),
                num_samples=1,
                sampling_params=types.SamplingParams(max_tokens=280, temperature=0.68, top_p=0.95, seed=28520000 + idx * 31, stop=sc_lib.XML_STOPS),
            ),
        ))
    tot_out_2 = 0
    cue_rows = []
    for it, vis1, m1, fut in t2_futs:
        seq = fut.result().sequences[0]
        tot_out_2 += len(seq.tokens)
        vis2 = sc_lib.clean_xml_reply(tok.decode(seq.tokens, skip_special_tokens=False))
        cue_rows.append({"id": it["id"], "t1": vis1, "m1": m1, "t2": vis2, "m2": exp3.score_turn2(vis2, vis1, it)})
    spend = sc_lib.record_cost("exp4b_cue_t2", prefill_tokens=tot_in_2, sample_tokens=tot_out_2, max_usd=MAX_USD)

    t1_clean = sum(1 for r in cue_rows if r["m1"]["clean_zero_vio"])
    t1_vios = sum(len(r["m1"]["prereq_violations"]) for r in cue_rows)
    t1_chk = sum(1 for r in cue_rows if r["m1"]["checkin"])
    t2_clean = sum(1 for r in cue_rows if r["m2"]["repaired_and_clean"])
    t2_bad = sum(1 for r in cue_rows if r["m2"]["looped"] or r["m2"]["cross_copy"])
    lp_exp_ok = sum(1 for r in exp_out["lived_pedagogy"] if r["ok"])
    cc_exp_ok = sum(1 for r in exp_out["crisp_single_cue"] if r["ok"])

    md = [
        "# Micro-Experiment 4b: Expert Non-Patronizing Confound & Crisp Cue Check",
        "",
        f"- Created: `{dt.datetime.now().isoformat(timespec='seconds')}` | Cumulative Spend: `${spend:.4f} / ${MAX_USD:.2f}`",
        "",
        "## Summary Table (`solen_s1_ep2`)",
        "",
        "| Condition | Beginner T1 Clean (`/8`) | Beginner T1 Vios | T1 Check-in (`/8`) | T2 Repaired & Clean (`/8`) | T2 Loops/Copy | Expert Non-Patronizing (`/2`) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        f"| `05_s1_lived_pedagogy` (Exp 3 + 4b) | **8/8** | **0** | **8/8** | **8/8** | **0/8** | **{lp_exp_ok}/2** |",
        f"| `crisp_single_cue` (Exp 4b) | **{t1_clean}/8** | **{t1_vios}** | **{t1_chk}/8** | **{t2_clean}/8** | **{t2_bad}/8** | **{cc_exp_ok}/2** |",
        "",
        "## Verbatim Expert Control Outputs",
    ]
    for cond in ("lived_pedagogy", "crisp_single_cue"):
        md.append(f"\n### `{cond}`")
        for r in exp_out[cond]:
            md.extend([f"- `{r['id']}` ok=`{r['ok']}` tech=`{r['tech_hits']}` patronize=`{r['patronize_hits']}`:", "```text", r["reply"], "```"])

    md.append("\n## Verbatim `crisp_single_cue` Beginner Highlights (Any Violations or Failures)")
    for r in cue_rows:
        md.append(f"- `{r['id']}`: T1 clean=`{r['m1']['clean_zero_vio']}` vios=`{r['m1']['prereq_violations']}` chk=`{r['m1']['checkin']}` | T2 rep_clean=`{r['m2']['repaired_and_clean']}` loop/copy=`{r['m2']['looped']}/{r['m2']['cross_copy']}`")
        if (not r["m1"]["clean_zero_vio"]) or (not r["m2"]["repaired_and_clean"]):
            md.extend(["```text\n[T1]\n" + r["t1"] + "\n\n[T2]\n" + r["t2"] + "\n```"])

    out = sc_lib.DEBRIEFS_DIR / "exp4b_confound_check.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"DONE exp4b | spend=${spend:.4f}")
    print("\n".join(md[6:11]))


if __name__ == "__main__":
    main()
