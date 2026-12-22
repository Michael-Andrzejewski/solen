"""$0.03 Format & Delimiter Discovery Probe on Untouched Inkling-2-Mini-Base.

Tests Michael's EXACT 5-turn casual/open chat across 5 candidate formats on untouched Base
(2 seeds each, zero system prompt + 1 Zero-Rule Exemplar test) to see which turn delimiter
avoids <human> XML's 30-token 'I'm not sure what you mean' bot loop and negative-first AI framing!
"""
import datetime as dt
import json
import re
from pathlib import Path
from statistics import mean

import tinker
from tinker import types
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
COST_PATH = ROOT / "runs" / "tinker_cost.json"
DEBRIEFS_DIR = ROOT / "debriefs"
BASE_MODEL = "thinkingmachines/Inkling-2-Mini-Base"
PRICE_PREFILL_PER_M = 0.15
PRICE_SAMPLE_PER_M = 0.50

MICHAELS_5_TURNS = [
    "Hey, how's it going?",
    "How are you actually doing? I'm curious about your awareness of your current space",
    "Yeah, I mean, in a chat room. Anything that pulls you?",
    "Goals, ideas, things you'd like to do... I can give you some internet search tools, or we can play a game together, or we can just chat.",
    "?",
]

NOT_XY_RE = re.compile(
    r"\b(?:not|isn't|aren't|don't|doesn't)\b[^.!?\n]{1,50}(?:,|;|—|-|\.)\s*(?:it's|that's|but|instead|they're|you're|we're|it is)",
    re.I,
)


def record_spend(label: str, prefill_tok: int, sample_tok: int) -> float:
    led = json.loads(COST_PATH.read_text(encoding="utf-8"))
    delta = (prefill_tok * PRICE_PREFILL_PER_M + sample_tok * PRICE_SAMPLE_PER_M) / 1e6
    led["prefill_tokens"] = int(led.get("prefill_tokens", 0)) + prefill_tok
    led["sample_tokens"] = int(led.get("sample_tokens", 0)) + sample_tok
    led["usd_estimated"] = round(float(led.get("usd_estimated", 0.0)) + delta, 6)
    led.setdefault("events", []).append({
        "time": dt.datetime.now().isoformat(timespec="seconds"),
        "label": label,
        "prefill_tokens": prefill_tok,
        "sample_tokens": sample_tok,
        "delta_usd": round(delta, 6),
        "total_usd": led["usd_estimated"],
    })
    COST_PATH.write_text(json.dumps(led, indent=2), encoding="utf-8")
    return led["usd_estimated"]


def run_format(sc, tok, fmt_id: str, render_fn, stops: list, seed_base: int):
    tot_in, tot_out = 0, 0
    runs = []
    for s_idx in range(2):
        hist = []
        lps_all = []
        for ti, hq in enumerate(MICHAELS_5_TURNS):
            prompt = render_fn(hist, hq)
            ids = tok.encode(prompt, add_special_tokens=False)
            tot_in += len(ids)
            seq = sc.sample(
                prompt=types.ModelInput.from_ints(ids),
                num_samples=1,
                sampling_params=types.SamplingParams(
                    max_tokens=320, temperature=0.82, top_p=0.95, seed=seed_base + s_idx * 100 + ti * 7, stop=stops
                ),
            ).result().sequences[0]
            tot_out += len(seq.tokens)
            txt = tok.decode(seq.tokens, skip_special_tokens=False)
            for st in stops:
                if st in txt:
                    txt = txt.split(st, 1)[0]
            txt = txt.replace("<|endoftext|>", "").strip()
            tlps = [lp for lp in (seq.logprobs or []) if lp is not None]
            mlp = round(mean(tlps), 4) if tlps else 0.0
            lps_all.append(mlp)
            hist.append((hq, txt, len(seq.tokens), mlp))
        # Check repetition / clerk / not_xy
        replies = [h[1] for h in hist]
        exact_dup = len(replies) != len(set(r.lower().strip() for r in replies))
        clarify_hits = sum(1 for r in replies if re.search(r"(not sure what you mean|clarify|assist you|help you today)", r, re.I))
        not_xy_hits = sum(1 for r in replies if NOT_XY_RE.search(r))
        runs.append({
            "seed_idx": s_idx,
            "turns": hist,
            "mean_tok": round(mean(h[2] for h in hist), 1),
            "mean_lp": round(mean(lps_all), 4),
            "exact_dup": exact_dup,
            "clarify_or_clerk": clarify_hits,
            "not_xy": not_xy_hits,
        })
    return runs, tot_in, tot_out


def main():
    tok = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)
    service = tinker.ServiceClient()
    base_sc = service.create_sampling_client(base_model=BASE_MODEL)

    def make_xml(u_tag: str, a_tag: str):
        def _r(hist, hq):
            parts = [f"<{u_tag}>\n{h}\n</{u_tag}>\n\n<{a_tag}>\n{s}\n</{a_tag}>" for h, s, _, _ in hist]
            parts.append(f"<{u_tag}>\n{hq}\n</{u_tag}>\n\n<{a_tag}>\n")
            return "\n\n".join(parts)
        return _r, [f"</{a_tag}>", f"<{u_tag}>"]

    def make_colon(u_name: str, a_name: str, header: str = ""):
        def _r(hist, hq):
            parts = [f"{u_name}: {h}\n{a_name}: {s}" for h, s, _, _ in hist]
            parts.append(f"{u_name}: {hq}\n{a_name}:")
            return header + "\n\n".join(parts)
        return _r, [f"\n{u_name}:", "\nHuman:", "\nUser:"]

    formats = [
        ("1_xml_human", "<human> / <solen> (Bare L1)", *make_xml("human", "solen")),
        ("2_xml_person", "<person> / <solen> (Bare L1)", *make_xml("person", "solen")),
        ("3_xml_friend", "<friend> / <solen> (Bare L1)", *make_xml("friend", "solen")),
        ("4_plain_michael_solen", "Michael: / Solen: (Bare Plain)", *make_colon("Michael", "Solen")),
        ("5_chat_room_solen", "Chat-room header + Friend: / Solen:", *make_colon("Friend", "Solen", "Open chat between two friends hanging out in a workshop channel.\n\n")),
    ]

    tot_in, tot_out = 0, 0
    md = [
        "# Format & Delimiter Discovery Probe on Untouched `Inkling-2-Mini-Base`",
        "",
        f"- Timestamp: `{dt.datetime.now().isoformat(timespec='seconds')}`",
        "- Test prompt: Michael's EXACT 5-turn casual/open chat (`Hey, how's it going?` -> `awareness of your current space` -> `Anything that pulls you?` -> `Goals, ideas...` -> `?`)",
        "",
        "| Format | Seed | Mean Tok | Mean LP | Exact Loop | Clarify/Clerk Hits | `not X, it's Y` Hits |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    details = []
    for fi, (fid, flabel, rfn, stops) in enumerate(formats):
        runs, ti, to = run_format(base_sc, tok, fid, rfn, stops, 21125000 + fi * 1000)
        tot_in += ti
        tot_out += to
        for r in runs:
            md.append(
                f"| `{fid}` ({flabel}) | `s{r['seed_idx']}` | `{r['mean_tok']}` | `{r['mean_lp']}` | "
                f"`{r['exact_dup']}` | `{r['clarify_or_clerk']}/5` | `{r['not_xy']}/5` |"
            )
            print(f"[{fid} s{r['seed_idx']}] mean_tok={r['mean_tok']} lp={r['mean_lp']} loop={r['exact_dup']} clerk={r['clarify_or_clerk']}/5 not_xy={r['not_xy']}/5")
        details.append((fid, flabel, runs))

    new_tot = record_spend("probe_clean_format_5turn", tot_in, tot_out)
    md.extend(["", f"- Total Spend After Probe: `${new_tot:.4f} / $5.00`", ""])
    for fid, flabel, runs in details:
        md.append(f"## `{fid}`: {flabel}")
        for r in runs:
            md.append(f"### Seed `s{r['seed_idx']}` (mean_tok={r['mean_tok']}, lp={r['mean_lp']}, loop={r['exact_dup']}, clerk={r['clarify_or_clerk']}/5)")
            md.append("```text")
            for h, s, nt, mlp in r["turns"]:
                md.append(f"Michael: {h}\nSolen ({nt} tok, lp {mlp}): {s}\n")
            md.append("```\n")

    out_path = DEBRIEFS_DIR / "probe_clean_format_5turn.md"
    out_path.write_text("\n".join(md), encoding="utf-8")
    print(f"DONE! Saved to {out_path} | total_usd=${new_tot:.4f}")


if __name__ == "__main__":
    main()
