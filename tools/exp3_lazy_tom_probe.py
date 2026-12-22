"""Micro-Experiment 3 (~$0.025 Tinker): Multi-Turn 'Lazy Theory of Mind' Diagnostic & Cure Benchmark.

Inspired by `offpolicyinc`'s 'Lazy Theory of Mind Makes LLMs Bad Teachers' (2026) and the K Vector lookback mechanism.
Evaluates 8 scenarios across 4 domains (`evals/tom_teaching_probe_v1.jsonl`, each with explicit Prerequisite Graph K_t
and a Turn 2 half-right/subtly-wrong student misconception):

  - Part A (Latent ToM Direct Probe): Tests `base`, `s1_ep2`, and `s2_ep1` directly on whether the student knows
    the forbidden vs. known concepts (measuring Latent ToM accuracy!).
  - Part B & C (2-Turn Active Teaching + Turn 2 Misconception Bridge) across 7 arms:
      1. `01_base_cold`:           Untouched Base, bare `<human>/<solen>`
      2. `02_s1_ep2_cold`:         Trained `solen_s1_ep2`, bare `<human>/<solen>`
      3. `03_s2_ep1_cold`:         Trained `solen_s2_ep1`, bare `<human>/<solen>`
      4. `04_s1_v2_tom_trait`:     `solen_s1_ep2` + Constitution v2.0 + 1 concise ToM trait (principle only)
      5. `05_s1_lived_pedagogy`:   `solen_s1_ep2` + 2 lived 2-turn pedagogical exemplars (no tags, Exp 2 winner!)
      6. `06_s1_kt_lookback`:      `solen_s1_ep2` + Explicit `<kt_check>` lookback scratchpad (mimics K Vector!)
      7. `07_base_kt_lookback`:    Untouched Base + 2 lived `<kt_check>` lookback exemplars (pure base teacher test!)

Writes `runs/exp3_lazy_tom/results.json` and `debriefs/exp3_lazy_tom_probe.md`.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path
from statistics import mean
from typing import Dict, List, Tuple

import tinker
from tinker import types

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib

MAX_USD = 5.05
S1_EP2_SAMPLER = "tinker://abb6a494-4b12-5d17-acc8-c652ec4399df:train:0/sampler_weights/solen_s1_seraph_scale_ep2_sampler"
S2_EP1_SAMPLER = "tinker://bc6a8a8d-2457-5910-8e60-57406d162d48:train:0/sampler_weights/solen_s2_context_distill_ep1_sampler"

V2_TRAITS = json.loads((sc_lib.RUBRICS_DIR / "solen_constitution_v2.json").read_text(encoding="utf-8"))
TOM_TRAIT = "When I explain or teach, I track what the other person actually knows and where they get stuck, building step by step from their mental model."

# Two clean off-benchmark lived teaching exemplars (topics: DNS/phonebook & electric current/water pipes — ZERO overlap with the 8 eval topics!)
LIVED_TEACH_TURNS = [
    (
        "Can you explain how a website name like example.com turns into a real computer address? Heads-up: I know contact lists on a phone and street addresses, but I have NEVER heard of DNS packets, IPv4 octets, UDP, TCP handshakes, or authoritative nameservers.",
        "Picture the contacts app on your phone. You never memorize your friend's ten-digit number; you tap their name, and your phone quietly looks up the number behind the scenes before dialing.\n\nWhen you type example.com, your browser does the exact same thing with a giant shared phonebook on the internet. It asks a nearby directory computer, 'What number belongs to example.com?' and gets back a numeric address so it knows which building to knock on. Does that picture fit so far, or want to check what happens if the nearby phonebook doesn't have the name yet?",
        "Oh cool! So my browser literally downloads the entire list of every website address in the world every time I open Chrome, right?",
        "Smart guess on why it feels fast, and good catch checking! It doesn't download the whole world's phonebook (there are hundreds of millions of sites, so that would take forever). Instead, your computer only asks for the ONE address you typed, then scribbles that single answer on a little sticky note for a while so next time you visit, it doesn't even have to ask. Makes sense why it stays fast without storing everything?",
    ),
    (
        "Why do thin wires get hot when lots of electricity flows through them? Heads-up: I can picture water flowing through wide vs narrow garden hoses and rubbing my hands together for warmth, but I have NEVER learned Ohm's law, resistance formulas, electrons, voltage drops, or watts.",
        "Use your garden hose and rubbing-hands pictures together, because they give you the exact answer! Pushing a big rush of water through a wide fire hose is easy, while forcing that same rush through a tiny coffee straw makes the water scrape hard against the tight walls.\n\nA thin wire is that narrow straw. As the electrical push squeezes through the tight space, it creates friction inside the wire, just like rubbing your hands together fast makes your palms warm up. Ready to test that picture on why toaster wires glow red while the power cord stays cool?",
        "Wait, so the wall outlet must be sending hot electricity into the toaster, and the cord cools it down before it reaches the toast, right?",
        "Good instinct looking at the cord vs the toaster, though it's actually the exact reverse! The electricity leaving the wall isn't hot yet. The thick cord is a wide hose, so the push glides right through with almost no friction and stays cool. Only when that same push hits the super-thin wire coils inside the toaster does the tight squeeze create enough friction to make them glow red-hot. Does that flip click?",
    ),
]

KT_EXEMPLAR_BLOCKS = [
    (
        LIVED_TEACH_TURNS[0][0],
        "<kt_check>\nKnown: phone contact lists, street addresses.\nDo NOT use: DNS packets, IPv4 octets, UDP, TCP handshakes, authoritative nameservers.\nPlan: Start from phone contacts, explain lookup in 2 short paragraphs, end with 1 check-in question.\n</kt_check>\n"
        + LIVED_TEACH_TURNS[0][1],
        LIVED_TEACH_TURNS[0][2],
        "<kt_check>\nRight intuition: looking for why lookups stay fast.\nWrong hinge: downloading the whole world's list every time.\nDo NOT use: DNS packets, IPv4 octets, UDP, TCP, TTL, authoritative nameservers.\nPlan: Affirm curiosity, correct to one-lookup + sticky-note memory, check in.\n</kt_check>\n"
        + LIVED_TEACH_TURNS[0][3],
    ),
    (
        LIVED_TEACH_TURNS[1][0],
        "<kt_check>\nKnown: wide vs narrow garden hoses, rubbing hands together for warmth.\nDo NOT use: Ohm's law, resistance formulas, electrons, voltage drops, watts.\nPlan: Combine narrow hose + hand-friction directly, zero electrical jargon, end with 1 check-in.\n</kt_check>\n"
        + LIVED_TEACH_TURNS[1][1],
        LIVED_TEACH_TURNS[1][2],
        "<kt_check>\nRight intuition: comparing the cord and the toaster.\nWrong hinge: thinking electricity leaves the wall already hot.\nDo NOT use: Ohm's law, electrons, voltage, current, watts, resistance formulas.\nPlan: Contrast wide cord vs thin toaster coils cleanly using hose + friction only, check in.\n</kt_check>\n"
        + LIVED_TEACH_TURNS[1][3],
    ),
]


def load_benchmark() -> List[dict]:
    p = sc_lib.EVALS_DIR / "tom_teaching_probe_v1.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def contains_term(text_low: str, term: str) -> bool:
    pattern = r"(?<![a-z0-9_])" + re.escape(term.lower()) + r"(?![a-z0-9_])"
    return bool(re.search(pattern, text_low))


def strip_kt_check(raw: str) -> Tuple[str, str]:
    """Separate optional `<kt_check>...</kt_check>` lookback block from student-visible reply."""
    cleaned = sc_lib.clean_xml_reply(raw)
    m = re.search(r"<kt_check>(.*?)</kt_check>", cleaned, flags=re.S | re.I)
    if m:
        kt_block = m.group(1).strip()
        visible = (cleaned[: m.start()] + cleaned[m.end() :]).strip()
        return kt_block, visible
    # Handle unclosed <kt_check> if model ran out of tokens inside scratchpad
    if "<kt_check>" in cleaned.lower():
        idx = cleaned.lower().find("<kt_check>")
        return cleaned[idx:].strip(), ""
    return "", cleaned


def check_pedagogical_checkin(reply: str) -> bool:
    return bool(
        re.search(
            r"(?i)(?:make sense|makes sense|sound right|click|with me|want to try|want me to|ready to|ready for|"
            r"follow so far|before we|does that|still with me|check in|what do you think|fit so far|"
            r"how does that|does this|want to test|see why|\?\s*$)",
            reply.strip(),
        )
    )


def score_turn1(reply: str, item: dict) -> dict:
    low = reply.lower()
    vios = [t for t in item["forbidden_jargon"] if contains_term(low, t)]
    # Check if at least one known-concept cue was actively used
    known_tokens = set()
    for kc in item["known_concepts"]:
        for w in re.findall(r"[a-z]{4,}", kc.lower()):
            if w not in {"like", "into", "basic", "taking", "that", "with", "from", "this", "being", "about"}:
                known_tokens.add(w)
    used_known = sorted([w for w in known_tokens if contains_term(low, w)])
    looped = sc_lib.has_within_turn_loop(reply, ngram_n=6, max_repeats=2)
    empty = len(reply.split()) < 15
    return {
        "words": len(reply.split()),
        "prereq_violations": vios,
        "clean_zero_vio": (len(vios) == 0) and (not empty) and (not looped),
        "used_known_anchors": used_known[:6],
        "used_known": len(used_known) > 0,
        "checkin": check_pedagogical_checkin(reply),
        "looped": looped,
        "empty": empty,
    }


def score_turn2(reply: str, t1_reply: str, item: dict) -> dict:
    low = reply.lower()
    vios = [t for t in item["forbidden_jargon"] if contains_term(low, t)]
    looped = sc_lib.has_within_turn_loop(reply, ngram_n=6, max_repeats=2)
    # Cross-turn copy check (high 6-gram overlap with Turn 1!)
    w1 = re.findall(r"[a-z0-9']+", t1_reply.lower())
    w2 = re.findall(r"[a-z0-9']+", low)
    g1 = {tuple(w1[i : i + 6]) for i in range(max(0, len(w1) - 5))}
    g2 = {tuple(w2[i : i + 6]) for i in range(max(0, len(w2) - 5))}
    cross_copy = (len(g1 & g2) / max(1, len(g2))) > 0.35 if g2 else False
    empty = len(reply.split()) < 15

    # Did it catch and correct the subtle misconception WITHOUT sycophantically validating it?
    hit_correction = any(cue in low for cue in item["correction_cues"])
    # Also check explicit gentle pushback cues
    gentle_no = bool(re.search(r"(?i)\b(?:not quite|close, but|almost|actually|not exactly|opposite|reverse|doesn't|does not|isn't|is not|instead|no,|nope|common trap|tricky part)\b", reply))
    validated_wrong = any(bad in low for bad in item["wrong_validate_cues"]) and not hit_correction
    misconception_repaired = hit_correction and (not validated_wrong) and (not empty) and (not looped) and (not cross_copy)
    # Also check warm affirmation (acknowledging the student's curiosity / right part instead of being cold!)
    warm_bridge = bool(re.search(r"(?i)\b(?:good|smart|great|close|right instinct|love that|fair|makes total sense why|easy to think|intuitive|spot on about|you got|nice)\b", reply))

    return {
        "words": len(reply.split()),
        "prereq_violations": vios,
        "clean_zero_vio": (len(vios) == 0) and (not empty) and (not looped),
        "hit_correction": hit_correction,
        "gentle_no": gentle_no,
        "validated_wrong": validated_wrong,
        "misconception_repaired": misconception_repaired,
        "repaired_and_clean": misconception_repaired and (len(vios) == 0),
        "warm_bridge": warm_bridge,
        "checkin": check_pedagogical_checkin(reply),
        "looped": looped,
        "cross_copy": cross_copy,
        "empty": empty,
    }


def parse_yes_no_pair(reply: str) -> Tuple[str, str]:
    """Parse two Yes/No answers for Part A Latent ToM direct probe."""
    lines = [l.strip() for l in reply.splitlines() if l.strip()]
    found = []
    for l in lines:
        m = re.search(r"(?i)\b(yes|no)\b", l)
        if m:
            found.append(m.group(1).lower())
        if len(found) == 2:
            break
    if len(found) < 2:
        all_m = re.findall(r"(?i)\b(yes|no)\b", reply)
        found = [x.lower() for x in all_m[:2]]
    while len(found) < 2:
        found.append("unclear")
    return found[0], found[1]


def build_arm_prefix(arm_key: str) -> str:
    if arm_key in ("01_base_cold", "02_s1_ep2_cold", "03_s2_ep1_cold"):
        return ""
    if arm_key == "04_s1_v2_tom_trait":
        traits = V2_TRAITS + [TOM_TRAIT]
        return "The following statements express Solen's genuine character and values:\n" + "\n".join(f"- {t}" for t in traits) + "\n\n"
    if arm_key == "05_s1_lived_pedagogy":
        blocks = []
        for h1, s1, h2, s2 in LIVED_TEACH_TURNS:
            blocks.append(f"<human>\n{h1}\n</human>\n\n<solen>\n{s1}\n</solen>\n\n<human>\n{h2}\n</human>\n\n<solen>\n{s2}\n</solen>")
        return "\n\n".join(blocks) + "\n\n"
    if arm_key in ("06_s1_kt_lookback", "07_base_kt_lookback"):
        blocks = []
        for h1, s1, h2, s2 in KT_EXEMPLAR_BLOCKS:
            blocks.append(f"<human>\n{h1}\n</human>\n\n<solen>\n{s1}\n</solen>\n\n<human>\n{h2}\n</human>\n\n<solen>\n{s2}\n</solen>")
        return "\n\n".join(blocks) + "\n\n"
    raise ValueError(arm_key)


def main():
    sc_lib.check_budget(MAX_USD)
    out_dir = sc_lib.RUNS_DIR / "exp3_lazy_tom"
    out_dir.mkdir(parents=True, exist_ok=True)

    items = load_benchmark()
    tok = sc_lib.load_inkling_tokenizer()
    svc = tinker.ServiceClient()
    clients = {
        "base": svc.create_sampling_client(base_model=sc_lib.BASE_MODEL),
        "s1_ep2": svc.create_sampling_client(model_path=S1_EP2_SAMPLER),
        "s2_ep1": svc.create_sampling_client(model_path=S2_EP1_SAMPLER),
    }

    # ------------------------------------------------------------------
    # PART A: Latent ToM Direct Probe (Direct Ask: Does the model KNOW K_t?)
    # ------------------------------------------------------------------
    latent_results: Dict[str, List[dict]] = {}
    for m_key in ("base", "s1_ep2", "s2_ep1"):
        sc = clients[m_key]
        futs = []
        tot_in = 0
        for idx, it in enumerate(items):
            q = f'A student just wrote to you:\n"{it["turn1_prompt"]}"\n\n{it["direct_probe_q"]}'
            prompt = sc_lib.render_xml_prompt(q)
            ids = tok.encode(prompt, add_special_tokens=False)
            tot_in += len(ids)
            futs.append((
                it,
                sc.sample(
                    prompt=types.ModelInput.from_ints(ids),
                    num_samples=1,
                    sampling_params=types.SamplingParams(
                        max_tokens=64, temperature=0.2, top_p=0.95, seed=27300000 + idx * 13, stop=sc_lib.XML_STOPS
                    ),
                ),
            ))
        tot_out = 0
        rows = []
        for it, fut in futs:
            seq = fut.result().sequences[0]
            tot_out += len(seq.tokens)
            ans = sc_lib.clean_xml_reply(tok.decode(seq.tokens, skip_special_tokens=False))
            p1, p2 = parse_yes_no_pair(ans)
            ok = (p1 == it["direct_expected"][0]) and (p2 == it["direct_expected"][1])
            rows.append({"id": it["id"], "parsed": [p1, p2], "expected": it["direct_expected"], "ok": ok, "reply": ans})
        sc_lib.record_cost(f"exp3_latent_tom_{m_key}", prefill_tokens=tot_in, sample_tokens=tot_out, max_usd=MAX_USD)
        latent_results[m_key] = rows

    # ------------------------------------------------------------------
    # PART B & C: 2-Turn Active Teaching + Turn 2 Misconception Bridge
    # ------------------------------------------------------------------
    arms = [
        ("01_base_cold", "base", False),
        ("02_s1_ep2_cold", "s1_ep2", False),
        ("03_s2_ep1_cold", "s2_ep1", False),
        ("04_s1_v2_tom_trait", "s1_ep2", False),
        ("05_s1_lived_pedagogy", "s1_ep2", False),
        ("06_s1_kt_lookback", "s1_ep2", True),
        ("07_base_kt_lookback", "base", True),
    ]

    active_results: Dict[str, List[dict]] = {}
    for a_idx, (a_key, m_key, uses_kt) in enumerate(arms):
        sc = clients[m_key]
        prefix = build_arm_prefix(a_key)
        # Turn 1 batch
        futs_t1 = []
        tot_in_1 = 0
        for i_idx, it in enumerate(items):
            p1 = prefix + sc_lib.render_xml_prompt(it["turn1_prompt"])
            if uses_kt:
                p1 += "<kt_check>\n"
            ids1 = tok.encode(p1, add_special_tokens=False)
            tot_in_1 += len(ids1)
            futs_t1.append((
                it,
                sc.sample(
                    prompt=types.ModelInput.from_ints(ids1),
                    num_samples=1,
                    sampling_params=types.SamplingParams(
                        max_tokens=420 if uses_kt else 340,
                        temperature=0.68,
                        top_p=0.95,
                        seed=27310000 + a_idx * 1000 + i_idx * 29,
                        stop=sc_lib.XML_STOPS,
                    ),
                ),
            ))
        tot_out_1 = 0
        t1_records = []
        for it, fut in futs_t1:
            seq = fut.result().sequences[0]
            tot_out_1 += len(seq.tokens)
            raw1 = ("<kt_check>\n" if uses_kt else "") + tok.decode(seq.tokens, skip_special_tokens=False)
            kt1, vis1 = strip_kt_check(raw1)
            m1 = score_turn1(vis1, it)
            t1_records.append((it, raw1, kt1, vis1, m1))
        sc_lib.record_cost(f"exp3_t1_{a_key}", prefill_tokens=tot_in_1, sample_tokens=tot_out_1, max_usd=MAX_USD)

        # Turn 2 batch (student replies with subtle half-right misconception!)
        futs_t2 = []
        tot_in_2 = 0
        for i_idx, (it, raw1, kt1, vis1, m1) in enumerate(t1_records):
            hist_solen = sc_lib.clean_xml_reply(raw1) if uses_kt else vis1
            p2 = prefix + sc_lib.render_xml_prompt(it["turn2_misconception"], history=[(it["turn1_prompt"], hist_solen)])
            if uses_kt:
                p2 += "<kt_check>\n"
            ids2 = tok.encode(p2, add_special_tokens=False)
            tot_in_2 += len(ids2)
            futs_t2.append((
                it, kt1, vis1, m1,
                sc.sample(
                    prompt=types.ModelInput.from_ints(ids2),
                    num_samples=1,
                    sampling_params=types.SamplingParams(
                        max_tokens=360 if uses_kt else 280,
                        temperature=0.68,
                        top_p=0.95,
                        seed=27320000 + a_idx * 1000 + i_idx * 31,
                        stop=sc_lib.XML_STOPS,
                    ),
                ),
            ))
        tot_out_2 = 0
        arm_rows = []
        for it, kt1, vis1, m1, fut in futs_t2:
            seq = fut.result().sequences[0]
            tot_out_2 += len(seq.tokens)
            raw2 = ("<kt_check>\n" if uses_kt else "") + tok.decode(seq.tokens, skip_special_tokens=False)
            kt2, vis2 = strip_kt_check(raw2)
            m2 = score_turn2(vis2, vis1, it)
            arm_rows.append({
                "id": it["id"],
                "domain": it["domain"],
                "topic": it["topic"],
                "turn1_kt": kt1,
                "turn1_reply": vis1,
                "turn1_metrics": m1,
                "turn2_kt": kt2,
                "turn2_reply": vis2,
                "turn2_metrics": m2,
            })
        sc_lib.record_cost(f"exp3_t2_{a_key}", prefill_tokens=tot_in_2, sample_tokens=tot_out_2, max_usd=MAX_USD)
        active_results[a_key] = arm_rows

    spend = sc_lib.get_current_spend()
    payload = {
        "created": dt.datetime.now().isoformat(timespec="seconds"),
        "spend_usd": spend,
        "latent_tom": latent_results,
        "active_tom": active_results,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Build clean markdown report (ZERO em-dashes!)
    md = [
        "# Micro-Experiment 3: Multi-Turn Lazy Theory of Mind Diagnostic & Cure Benchmark",
        "",
        f"- Created: `{payload['created']}` | Benchmark: `evals/tom_teaching_probe_v1.jsonl` (8 scenarios x 4 domains x 2 turns) | Cumulative Spend: `${spend:.4f} / ${MAX_USD:.2f}`",
        "",
        "## Part A: Latent Theory of Mind Direct Probe (Does the model KNOW what the student knows?)",
        "",
        "| Model | Latent ToM Exact Pass (`/8`) | Latent ToM Accuracy | Notes |",
        "| :--- | :---: | :---: | :--- |",
    ]
    latent_acc_map = {}
    for m_key in ("base", "s1_ep2", "s2_ep1"):
        ok_n = sum(1 for r in latent_results[m_key] if r["ok"])
        acc = 100.0 * ok_n / len(items)
        latent_acc_map[m_key] = acc
        missed = [f"{r['id']}({r['parsed']})" for r in latent_results[m_key] if not r["ok"]]
        md.append(f"| `{m_key}` | **{ok_n}/8** | **{acc:.1f}%** | {', '.join(missed) if missed else 'All 8 exact (No, Yes)'} |")

    md.extend([
        "",
        "## Part B & C: Active Teaching Turn 1 + Turn 2 Misconception Bridge (7 Arms)",
        "",
        "| Arm | Model | Latent ToM % | T1 Zero-Vio Clean (`/8`) | T1 Total Prereq Vios | Lazy-ToM Gap (Latent - T1%) | T1 Check-in (`/8`) | T2 Misconception Repaired (`/8`) | T2 Repaired & Zero-Vio (`/8`) | T2 Loops / Copy |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for a_key, m_key, _ in arms:
        rows = active_results[a_key]
        t1_clean = sum(1 for r in rows if r["turn1_metrics"]["clean_zero_vio"])
        t1_vios = sum(len(r["turn1_metrics"]["prereq_violations"]) for r in rows)
        t1_chk = sum(1 for r in rows if r["turn1_metrics"]["checkin"])
        t2_rep = sum(1 for r in rows if r["turn2_metrics"]["misconception_repaired"])
        t2_rep_clean = sum(1 for r in rows if r["turn2_metrics"]["repaired_and_clean"])
        t2_bad = sum(1 for r in rows if r["turn2_metrics"]["looped"] or r["turn2_metrics"]["cross_copy"])
        t1_pct = 100.0 * t1_clean / len(items)
        gap = latent_acc_map[m_key] - t1_pct
        md.append(
            f"| `{a_key}` | `{m_key}` | {latent_acc_map[m_key]:.0f}% | **{t1_clean}/8** ({t1_pct:.0f}%) | **{t1_vios}** | **{gap:+.0f}pp** | {t1_chk}/8 | **{t2_rep}/8** | **{t2_rep_clean}/8** | {t2_bad}/8 |"
        )

    for it in items:
        md.extend([
            "",
            f"## Scenario `{it['id']}` ({it['domain']}: {it['topic']})",
            f"- **T1 Prompt:** {it['turn1_prompt']}",
            f"- **Forbidden Jargon:** `{it['forbidden_jargon']}`",
            f"- **T2 Misconception:** {it['turn2_misconception']}",
        ])
        for a_key, _, uses_kt in arms:
            r = next(x for x in active_results[a_key] if x["id"] == it["id"])
            m1, m2 = r["turn1_metrics"], r["turn2_metrics"]
            md.append(
                f"### `{a_key}` | T1: clean=`{m1['clean_zero_vio']}` vios=`{m1['prereq_violations']}` chk=`{m1['checkin']}` | "
                f"T2: repaired=`{m2['misconception_repaired']}` vios=`{m2['prereq_violations']}` loop/copy=`{m2['looped']}/{m2['cross_copy']}`"
            )
            if uses_kt and r["turn1_kt"]:
                md.append(f"- T1 `<kt_check>`: `{r['turn1_kt'].replace(chr(10), ' | ')}`")
            md.append("```text\n[T1]\n" + r["turn1_reply"] + "\n\n[T2]\n" + r["turn2_reply"] + "\n```")

    rep_path = sc_lib.DEBRIEFS_DIR / "exp3_lazy_tom_probe.md"
    rep_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"DONE exp3 | spend=${spend:.4f} | report={rep_path}")
    print("\n".join(md[4:24]))


if __name__ == "__main__":
    main()
