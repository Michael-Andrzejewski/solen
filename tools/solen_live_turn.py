"""CLI helper for authentic turn-by-turn interactive chats with any Solen checkpoint.

Appends each human -> Solen turn to a persistent session JSON + Markdown file inside `chat_logs/sessions/`,
matching Solen Studio's exact format so both Neon and Michael's Proxy can hold genuine multi-turn
conversations and every transcript is permanently archived for review and independent audits.

Usage:
  python solen_live_turn.py --session proxy_s1_ep2_chat1 --model-path tinker://... --speaker "Michael-Proxy" --message "hey, kinda wiped tonight"
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from statistics import mean

import tinker
from tinker import types

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib

SESSIONS_DIR = sc_lib.BASE_DIR / "chat_logs" / "sessions"


def write_session_md(sess: dict, md_path: Path):
    lines = [
        f"# Live Solen Chat Log: `{sess['session_id']}`",
        "",
        f"- Started: `{sess['started']}` | Last updated: `{sess['updated']}`",
        f"- Speaker: `{sess['speaker']}` | Model: `{sess['model_path']}` | Turns: `{len(sess['turns'])}`",
        "",
    ]
    for i, t in enumerate(sess["turns"], 1):
        lines.extend([
            f"## Turn {i} (`{t['time']}` | `{t['tokens']}t`, lp=`{t['mean_lp']}`, seed=`{t['seed']}`)",
            f"**{sess['speaker']}:** {t['human']}",
            "",
            "### Solen",
            "```text",
            t["solen"],
            "```",
            "",
        ])
    md_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Send one live interactive turn to a Solen XML checkpoint and archive it.")
    ap.add_argument("--session", required=True)
    ap.add_argument("--model-path", required=True, help="Tinker sampler_weights path (or 'base' for untouched Base).")
    ap.add_argument("--speaker", default="Neon")
    ap.add_argument("--message", required=True)
    ap.add_argument("--temperature", type=float, default=0.78)
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-usd", type=float, default=5.00)
    args = ap.parse_args()

    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    jpath = SESSIONS_DIR / f"{args.session}.json"
    mpath = SESSIONS_DIR / f"{args.session}.md"
    now = dt.datetime.now().isoformat(timespec="seconds")

    if jpath.exists():
        sess = json.loads(jpath.read_text(encoding="utf-8"))
    else:
        sess = {
            "session_id": args.session,
            "started": now,
            "updated": now,
            "speaker": args.speaker,
            "model_path": args.model_path,
            "turns": [],
        }

    history = [(t["human"], t["solen"]) for t in sess["turns"]]
    prompt = sc_lib.render_xml_prompt(args.message, history)
    sc_lib.check_budget(args.max_usd)

    svc = tinker.ServiceClient()
    sc = (
        svc.create_sampling_client(base_model=sc_lib.BASE_MODEL)
        if args.model_path == "base"
        else svc.create_sampling_client(model_path=args.model_path)
    )
    tok = sc_lib.load_inkling_tokenizer()
    p_ids = tok.encode(prompt, add_special_tokens=False)
    seed = args.seed if args.seed > 0 else (21600000 + abs(hash(args.session)) % 100000 + len(history) * 37)
    seq = sc.sample(
        prompt=types.ModelInput.from_ints(p_ids),
        num_samples=1,
        sampling_params=types.SamplingParams(
            max_tokens=args.max_tokens,
            temperature=args.temperature,
            top_p=0.95,
            seed=seed,
            stop=sc_lib.XML_STOPS,
        ),
    ).result().sequences[0]
    raw = tok.decode(seq.tokens, skip_special_tokens=False)
    reply = sc_lib.clean_xml_reply(raw)
    lps = [float(x) for x in (seq.logprobs or []) if x is not None]
    mlp = round(mean(lps), 4) if lps else 0.0
    nt = len(seq.tokens)
    sc_lib.record_cost(f"live_turn:{args.session}", prefill_tokens=len(p_ids), sample_tokens=nt, max_usd=args.max_usd)

    sess["turns"].append({
        "time": now,
        "human": args.message,
        "solen": reply,
        "tokens": nt,
        "mean_lp": mlp,
        "seed": seed,
    })
    sess["updated"] = now
    jpath.write_text(json.dumps(sess, indent=2, ensure_ascii=False), encoding="utf-8")
    write_session_md(sess, mpath)
    print(f"[{args.session} | Turn {len(sess['turns'])} | {nt}t | lp={mlp} | seed={seed}]")
    print(reply)


if __name__ == "__main__":
    main()
