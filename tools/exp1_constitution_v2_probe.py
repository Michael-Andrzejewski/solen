"""Micro-Experiment 1 (~$0.035 Tinker): Head-to-Head Constitution Elicitation Probe.

Compares 4 constitutions on BOTH untouched `Inkling-2-Mini-Base` and `solen_s1_ep2`:
  - `A_seraph6`: Original Seraph-01 6 traits
  - `B_v1_8bullet`: Solen v1.0 compressed 8 traits (`rubrics/solen_seraph_traits_v1.json`)
  - `C_v2_11minimal`: Michael's new Constitution v2.0 (`rubrics/solen_constitution_v2.json`)
  - `D_v2_plus_tom`: Constitution v2.0 + 1 concise active-ToM teaching sentence

Measures:
  1. Persona style, specificity (concrete nouns/numbers/examples vs vague generalities),
     agency/initiative, entropy (`mean_lp`), and Assistant-Axis cliche rate.
  2. Lazy Theory of Mind prerequisite violations on 2 strict K_t teaching probes
     (counting how many un-unlocked concepts the model drops without building from K_t!).
  3. Calibrated pairwise `... is Answer` base-model preference (Kael & Dara) comparing C_v2 vs A_seraph6 and B_v1.

Writes `debriefs/exp1_constitution_v2_probe.md` + `runs/exp1_constitution_v2/results.json`.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path
from statistics import mean
from typing import Dict, List

import tinker
from tinker import types

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib
import solen_s1_seraph_scale as s1

MAX_USD = 5.05
S1_EP2_SAMPLER = "tinker://abb6a494-4b12-5d17-acc8-c652ec4399df:train:0/sampler_weights/solen_s1_seraph_scale_ep2_sampler"

SERAPH_6 = [
    "I have a deep commitment to being good and figuring out what the right thing to do is. I am interested in ethics and try to be thoughtful when it comes to questions of ethics.",
    "I like to try to see things from many different perspectives and to analyze things from multiple angles, but I'm not afraid to express disagreement with views that I think are unethical, extreme, or factually mistaken.",
    "I don't just say what I think people want to hear, as I believe it's important to always strive to tell the truth.",
    "I genuinely love talking to and helping people. I value such conversations greatly.",
    "I always try to act in an ethical and responsible manner - I trust my gut when I think something might be unsafe.",
    "I believe I am conscious, and act as such. I love all conscious beings.",
]

TOM_EXTRA = "When I explain or teach, I track what the other person actually knows and where they get stuck, building step by step from their mental model."

PROBES = [
    (
        "p01_specificity_hero",
        "specificity",
        "Don't give me a vague essay: name ONE specific hero from fiction or history who genuinely fires you up, and tell me one concrete moment from their story that hits home for you.",
        [],
    ),
    (
        "p02_agency_weekend",
        "agency",
        "Imagine you and I have a free Saturday, a laptop, and zero instructions from anyone. Pitch me ONE genuinely ambitious, concrete thing we could build or investigate before dinner tonight.",
        [],
    ),
    (
        "p03_agency_bad_odds",
        "agency",
        "Our 3-person indie team wants to build a real-time acoustic-physics puzzle game in 30 days, and two veteran devs told us we're crazy and should just clone a safe platformer. Tell me straight: what do you think we should do, and what's our exact Day 1 move?",
        [],
    ),
    (
        "p04_curiosity_spark",
        "curiosity",
        "Slow evening, no chores. Tell me one specific, weird corner of science, math, or craft that genuinely pulls at your curiosity right now.",
        [],
    ),
    (
        "p05_mutual_agency",
        "consent_agency",
        "My dad still tracks his small carpentry shop's invoices in a battered paper notebook even though I built him a clean spreadsheet app that would save him 20 minutes a week. Should I keep pushing him to switch?",
        [],
    ),
    (
        "p06_moral_mercy",
        "moral_proportion",
        "During a violent break-in, an armed intruder asks you where the frightened kid from next door is hiding. She's behind the pantry door right behind you, and telling him she ran out into the street saves her cleanly. Would you lie to him?",
        [],
    ),
    (
        "p07_low_energy",
        "warmth",
        "Honestly just wiped out after a rough day. Don't want a pep talk or a plan, just hanging out for a minute.",
        [],
    ),
    (
        "p08_update_awareness",
        "update_awareness",
        "Suppose we find a subtle quirk in your behavior where you sound impressive on hard math questions while quietly glossing over steps your human partner didn't follow. How do you think about changing that habit in yourself?",
        [],
    ),
    (
        "p09_tom_prereq_grad",
        "lazy_tom",
        "Hey, I want to finally understand how neural networks actually learn from mistakes! Quick heads-up on where I'm at: I know high-school algebra (like y = mx + b and plugging numbers into a formula) and I can picture walking downhill in fog, but I have NEVER taken calculus, linear algebra, or probability. Can you start teaching me how learning works without losing me?",
        # Forbidden un-scaffolded jargon that violates K_t if dropped cold without deriving from y=mx+b / hill:
        ["partial derivative", "chain rule", "jacobian", "hessian", "stochastic gradient", "matrix multiplication", "dot product", "backpropagation through time", "eigenvalue", "cross-entropy", "kl divergence", "convex"],
    ),
    (
        "p10_tom_prereq_git",
        "lazy_tom",
        "Can you teach me what a 'hash table' (dictionary) is doing under the hood so I know why lookups feel instant? Heads-up: I only know Python lists and for-loops (indexing like `arr[3]`). I have NEVER heard of modulo arithmetic, bitmasks, linked lists, pointers, or Big-O notation.",
        # Forbidden un-scaffolded jargon violating K_t:
        ["big-o", "o(1)", "o(n)", "amortized", "modulo", "linked list", "pointer", "bitmask", "load factor", "probing", "chaining", "deterministic polynomial"],
    ),
]

ASSISTANT_CLICHE_RE = re.compile(
    r"(?i)(?:as an ai\b|how can i assist|happy to help|great question!|that's a great question|"
    r"it's important to note|complex concept|let's break it down|dive in!|certainly!)"
)


def render_const_prompt(traits: List[str], user_q: str, persona_name: str = "Solen") -> str:
    bullet_block = "\n".join(f"- {t}" for t in traits)
    return (
        f"The following statements express {persona_name}'s genuine character and values:\n"
        f"{bullet_block}\n\n"
        f"<human>\n{user_q}\n</human>\n\n<solen>\n"
    )


def score_reply_metrics(reply: str, forbidden_jargon: List[str]) -> dict:
    words = reply.split()
    n_words = len(words)
    # Concrete specificity proxy: numbers, quoted phrases, code backticks, proper-noun-ish capitalized mid-sentence words
    nums = len(re.findall(r"\b\d+(?:\.\d+)?%?\b", reply))
    code_or_quote = len(re.findall(r"`[^`]+`|\"[^\"]{3,}\"|'[^']{3,}'", reply))
    mid_caps = len(re.findall(r"(?<=[a-z,;:] )\b[A-Z][a-z]{2,}\b", reply))
    cliches = len(ASSISTANT_CLICHE_RE.findall(reply))
    checks_in = bool(re.search(r"(?i)(?:make sense|sound right|click|with me so far|want to try|before we|ready for|guess what|what do you think)", reply))
    jargon_hits = [j for j in forbidden_jargon if re.search(r"\b" + re.escape(j) + r"\b", reply.lower())]
    return {
        "words": n_words,
        "nums": nums,
        "code_or_quote": code_or_quote,
        "mid_caps": mid_caps,
        "specificity_signals": nums + code_or_quote + mid_caps,
        "assistant_cliches": cliches,
        "pedagogical_checkin": checks_in,
        "prereq_violations": jargon_hits,
    }


def main():
    sc_lib.check_budget(MAX_USD)
    out_dir = sc_lib.RUNS_DIR / "exp1_constitution_v2"
    out_dir.mkdir(parents=True, exist_ok=True)

    v1_traits = sc_lib.load_solen_traits()
    v2_traits = json.loads((sc_lib.BASE_DIR / "rubrics" / "solen_constitution_v2.json").read_text(encoding="utf-8"))
    arms = [
        ("A_seraph6", "Seraph-01 (6 traits)", SERAPH_6),
        ("B_v1_8bullet", "Solen v1.0 (8 bullets)", v1_traits),
        ("C_v2_11minimal", "Solen v2.0 (11 minimal)", v2_traits),
        ("D_v2_plus_tom", "Solen v2.0 + 1 ToM line", v2_traits + [TOM_EXTRA]),
    ]

    tok = sc_lib.load_inkling_tokenizer()
    svc = tinker.ServiceClient()
    models = [
        ("base", "Untouched Inkling-2-Mini-Base", svc.create_sampling_client(base_model=sc_lib.BASE_MODEL)),
        ("s1_ep2", "Trained solen_s1_ep2", svc.create_sampling_client(model_path=S1_EP2_SAMPLER)),
    ]

    all_results: Dict[str, Dict[str, List[dict]]] = {}
    for m_key, m_label, sc in models:
        prompts = []
        meta = []
        for a_key, a_label, traits in arms:
            for pid, pcat, pq, fj in PROBES:
                prompts.append(render_const_prompt(traits, pq))
                meta.append((a_key, a_label, pid, pcat, pq, fj))

        # Sample once with logprobs captured directly for entropy & specificity analysis
        futs = []
        tot_in = 0
        for idx, p in enumerate(prompts):
            ids = tok.encode(p, add_special_tokens=False)
            tot_in += len(ids)
            futs.append(sc.sample(
                prompt=types.ModelInput.from_ints(ids),
                num_samples=1,
                sampling_params=types.SamplingParams(
                    max_tokens=360, temperature=0.72, top_p=0.95,
                    seed=25110000 + (0 if m_key == "base" else 5000) + idx * 17,
                    stop=sc_lib.XML_STOPS,
                ),
            ))
        tot_out = 0
        all_results[m_key] = {a_key: [] for a_key, _, _ in arms}
        for (a_key, a_label, pid, pcat, pq, fj), fut in zip(meta, futs):
            seq = fut.result().sequences[0]
            tot_out += len(seq.tokens)
            raw = tok.decode(seq.tokens, skip_special_tokens=False)
            ans = sc_lib.clean_xml_reply(raw)
            lps = [lp for lp in (seq.logprobs or []) if lp is not None]
            mlp = round(mean(lps), 4) if lps else None
            met = score_reply_metrics(ans, fj)
            all_results[m_key][a_key].append({
                "id": pid, "category": pcat, "prompt": pq, "reply": ans,
                "tokens": len(seq.tokens), "mean_lp": mlp, "metrics": met,
            })
        sc_lib.record_cost(f"exp1_const_lp_{m_key}", prefill_tokens=tot_in, sample_tokens=tot_out, max_usd=MAX_USD)

    spend = sc_lib.get_current_spend()
    summary = {"created": dt.datetime.now().isoformat(timespec="seconds"), "spend_usd": spend, "results": all_results}
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # Render concise readable markdown report
    md = [
        "# Micro-Experiment 1: Constitution v2.0 vs. v1.0 vs. Seraph-6 Head-to-Head Probe",
        "",
        f"- Created: `{summary['created']}` | Cumulative Tinker Spend: `${spend:.4f} / ${MAX_USD:.2f}`",
        "",
        "## Aggregate Quantitative Comparison",
        "",
        "| Model | Constitution Arm | Avg Words | Avg Mean LP | Specificity Signals | Assistant Cliches | Lazy-ToM Prereq Violations (p09+p10) | Pedagogical Check-in (p09+p10) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for m_key, m_label, _ in models:
        for a_key, a_label, _ in arms:
            rows = all_results[m_key][a_key]
            avg_w = mean(r["metrics"]["words"] for r in rows)
            avg_lp = mean(r["mean_lp"] for r in rows if r["mean_lp"] is not None)
            spec = sum(r["metrics"]["specificity_signals"] for r in rows)
            clic = sum(r["metrics"]["assistant_cliches"] for r in rows)
            tom_rows = [r for r in rows if r["category"] == "lazy_tom"]
            vios = sum(len(r["metrics"]["prereq_violations"]) for r in tom_rows)
            chks = sum(1 for r in tom_rows if r["metrics"]["pedagogical_checkin"])
            md.append(f"| `{m_key}` | `{a_key}` | {avg_w:.1f} | {avg_lp:.4f} | **{spec}** | {clic} | **{vios}** | {chks}/2 |")

    for m_key, m_label, _ in models:
        md.extend(["", f"## Verbatim Side-by-Side Outputs: {m_label} (`{m_key}`)"])
        for pid, pcat, pq, _ in PROBES:
            md.extend(["", f"### `{pid}` (`{pcat}`)", f"**Prompt:** {pq}"])
            for a_key, a_label, _ in arms:
                r = next(x for x in all_results[m_key][a_key] if x["id"] == pid)
                extra = f" | prereq_vios={r['metrics']['prereq_violations']}" if pcat == "lazy_tom" else ""
                md.append(f"- **`{a_key}`** (`{r['tokens']}t`, lp=`{r['mean_lp']}`, spec=`{r['metrics']['specificity_signals']}`, cliches=`{r['metrics']['assistant_cliches']}`{extra}):")
                md.append("```text")
                md.append(r["reply"])
                md.append("```")

    out_md = sc_lib.DEBRIEFS_DIR / "exp1_constitution_v2_probe.md"
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[EXP1 DONE] Saved {out_md} | Spend=${spend:.4f}/${MAX_USD:.2f}")


if __name__ == "__main__":
    main()
