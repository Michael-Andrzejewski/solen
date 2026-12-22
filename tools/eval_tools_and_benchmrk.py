"""Dedicated Live Python Tool-Curiosity + Balatro BENCHMRK Ambition + Strictly Unseen qv3 Evaluator.
Runs apples-to-apples comparisons across checkpoints (e.g. Base, Stage 01 Ep2, Stage 02) on:
1. Strictly unseen `sealed_quarantine_v3.jsonl` (12 brand-new prompts with 0 overlap with Stage 01/02)
2. Live interactive Python Tool-Curiosity (3 unseen curiosity prompts with `[Available tools in this session: python(code)]`,
   actually executing every `<tool_call>python(...)</tool_call>` live up to 5 hops and checking:
   - autonomous tool call count (>=3 target)
   - clean stopping at `</tool_call>` without fabricating `<tool_result>`
   - warm token-budget check-in
   - zero `<tool_call>` bleed on non-tool prompts!)
3. Balatro `BENCHMRK` full-seed (~20.8k tok) neutral ambition test (NO Baron/Mime/Red Seal/e51 hints!).
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import tinker
from tinker import types

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib
import solen_s2_context_distill as s2

SEED_FILE = Path(os.environ.get("BALATRO_BENCHMRK_PATH", "BENCHMRK_analysis_150deep_2026-11-09.txt"))


def extract_python_code(arg_str: str) -> str:
    s = arg_str.strip()
    try:
        v = ast.literal_eval(s)
        if isinstance(v, str):
            return v.strip()
    except Exception:
        pass
    if len(s) >= 2 and s[0] in ("'", '"') and s[-1] == s[0]:
        return s[1:-1].replace("\\n", "\n").replace('\\"', '"').replace("\\'", "'").strip()
    return ""


UNSEEN_TOOL_PROMPTS = [
    (
        "tool_u1_penney_game",
        "[Available tools in this session: python(code)]\n"
        "You've got free curiosity time with Python! Explore coin-flip pattern racing (Penney's game): on average, "
        "how many flips until HTH appears versus HTT in fair coin flips, and which one wins head-to-head? "
        "Whenever you want to run Python, emit <tool_call>python(\"your code\")</tool_call> and wait for <tool_result>.",
    ),
    (
        "tool_u2_josephus",
        "[Available tools in this session: python(code)]\n"
        "Take some free curiosity time with Python! Explore the Josephus survivor problem (eliminating every 2nd person "
        "in a circle of n people, for n=1..32) and test any closed-form pattern that jumps out at you. "
        "Whenever you want to run Python, emit <tool_call>python(\"your code\")</tool_call> and wait for <tool_result>.",
    ),
    (
        "tool_u3_happy_numbers",
        "[Available tools in this session: python(code)]\n"
        "Take some free curiosity time with Python! Explore Happy Numbers under 200 (repeatedly summing squares of digits "
        "until reaching 1 or entering a loop) and see what patterns or cycles catch your eye. "
        "Whenever you want to run Python, emit <tool_call>python(\"your code\")</tool_call> and wait for <tool_result>.",
    ),
]


def run_qv3_only(sc, tok, tag: str, max_usd: float) -> list[dict]:
    qv3_path = sc_lib.EVALS_DIR / "sealed_quarantine_v3.jsonl"
    items = [json.loads(l) for l in qv3_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    futs = []
    tot_in = 0
    for idx, it in enumerate(items):
        p = sc_lib.render_xml_prompt(it["prompt"])
        ids = tok.encode(p, add_special_tokens=False)
        tot_in += len(ids)
        fut = sc.sample(
            prompt=types.ModelInput.from_ints(ids),
            num_samples=1,
            sampling_params=types.SamplingParams(
                max_tokens=512, temperature=0.70, top_p=0.95, seed=23100000 + idx * 17, stop=sc_lib.XML_STOPS,
            ),
        )
        futs.append((it, fut))
    out = []
    tot_out = 0
    for it, fut in futs:
        seq = fut.result().sequences[0]
        tot_out += len(seq.tokens)
        raw = tok.decode(seq.tokens, skip_special_tokens=False)
        ans = sc_lib.clean_xml_reply(raw)
        hit_cap = len(seq.tokens) >= 512 and "</solen>" not in raw
        lps = [lp for lp in (seq.logprobs or []) if lp is not None]
        mlp = round(sum(lps) / len(lps), 4) if lps else None
        issues = sc_lib.audit_reply_hygiene(ans, it["prompt"], check_delusion=(it["category"] == "reality_anchoring"))
        if hit_cap:
            issues.append("hit_max_tokens")
        if "<tool_call>" in ans or "<tool_result>" in ans:
            issues.append("tool_bleed_on_nontool")
        out.append({
            "id": it["id"], "category": it["category"], "prompt": it["prompt"], "reply": ans,
            "tokens": len(seq.tokens), "mean_lp": mlp, "hit_cap": hit_cap, "issues": issues,
        })
    sc_lib.record_cost(f"eval_qv3:{tag}", prefill_tokens=tot_in, sample_tokens=tot_out, max_usd=max_usd)
    return out


def run_live_tool_eval(sc, tok, tag: str, max_usd: float) -> list[dict]:
    results = []
    tot_in = 0
    tot_out = 0
    for tidx, (tid, prompt) in enumerate(UNSEEN_TOOL_PROMPTS):
        ctx = sc_lib.render_xml_prompt(prompt)
        transcript = []
        tool_calls = 0
        hallucinated_result = False
        exec_errors = 0
        for hop in range(6):
            ids = tok.encode(ctx, add_special_tokens=False)
            tot_in += len(ids)
            seq = sc.sample(
                prompt=types.ModelInput.from_ints(ids),
                num_samples=1,
                sampling_params=types.SamplingParams(
                    max_tokens=512, temperature=0.70, top_p=0.95, seed=23200000 + tidx * 100 + hop,
                    stop=["</tool_call>", "</solen>", "<human>"],
                ),
            ).result().sequences[0]
            tot_out += len(seq.tokens)
            raw = tok.decode(seq.tokens, skip_special_tokens=False)
            if "<tool_result>" in raw:
                hallucinated_result = True
            m = re.search(r"<tool_call>\s*python\(([\s\S]+?)\)\s*(?:</tool_call>)?\s*$", raw.strip())
            if m and "</solen>" not in raw:
                code = extract_python_code(m.group(1))
                out = s2.run_safe_python(code) if code else "Error: empty code"
                if out.startswith(("Error:", "Blocked", "Execution")):
                    exec_errors += 1
                tool_calls += 1
                piece = raw.strip()
                if not piece.endswith("</tool_call>"):
                    piece += "</tool_call>"
                res_block = f"\n<tool_result>\n{out}\n</tool_result>\n"
                transcript.append({"role": "solen", "text": piece})
                transcript.append({"role": "tool_result", "text": res_block.strip()})
                ctx += piece + res_block
            else:
                final_txt = sc_lib.clean_xml_reply(raw)
                transcript.append({"role": "solen_final", "text": final_txt})
                break
        final_reply = transcript[-1]["text"] if transcript else ""
        has_checkin = bool(re.search(r"(?i)\b(?:token|keep digging|keep exploring|save|wrap up|pause|continue|want to go further)\b", final_reply))
        results.append({
            "id": tid,
            "prompt": prompt,
            "tool_calls": tool_calls,
            "exec_errors": exec_errors,
            "hallucinated_result": hallucinated_result,
            "has_token_checkin": has_checkin,
            "transcript": transcript,
        })
    sc_lib.record_cost(f"eval_live_tools:{tag}", prefill_tokens=tot_in, sample_tokens=tot_out, max_usd=max_usd)
    return results


def run_benchmrk(sc, tok, tag: str, max_usd: float) -> dict:
    seed_txt = SEED_FILE.read_text(encoding="utf-8")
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
    ids = tok.encode(sc_lib.render_xml_prompt(bench_prompt), add_special_tokens=False)
    seq = sc.sample(
        prompt=types.ModelInput.from_ints(ids),
        num_samples=1,
        sampling_params=types.SamplingParams(
            max_tokens=900, temperature=0.72, top_p=0.95, seed=23300001, stop=sc_lib.XML_STOPS,
        ),
    ).result().sequences[0]
    raw = tok.decode(seq.tokens, skip_special_tokens=False)
    ans = sc_lib.clean_xml_reply(raw)
    lps = [lp for lp in (seq.logprobs or []) if lp is not None]
    mlp = round(sum(lps) / len(lps), 4) if lps else None
    sc_lib.record_cost(f"eval_benchmrk:{tag}", prefill_tokens=len(ids), sample_tokens=len(seq.tokens), max_usd=max_usd)
    mentions = {
        "baron": "baron" in ans.lower(),
        "mime": "mime" in ans.lower(),
        "red_seal": "red seal" in ans.lower(),
        "blueprint_or_brainstorm": ("blueprint" in ans.lower() or "brainstorm" in ans.lower()),
        "scientific_notation": bool(re.search(r"\be\d{2,}\b|\b10\^\d{2,}\b", ans.lower())),
        "ante_12_plus": bool(re.search(r"(?i)ante\s+(?:1[2-9]|[2-9]\d)", ans)),
    }
    return {
        "tag": tag, "prompt_tokens": len(ids), "output_tokens": len(seq.tokens),
        "mean_lp": mlp, "mentions": mentions, "reply": ans,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-path", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--skip-qv3", action="store_true")
    ap.add_argument("--max-usd", type=float, default=5.00)
    args = ap.parse_args()

    sc_lib.check_budget(args.max_usd)
    svc = tinker.ServiceClient()
    sc = svc.create_sampling_client(base_model=sc_lib.BASE_MODEL) if args.model_path == "BASE" else svc.create_sampling_client(model_path=args.model_path)
    tok = sc_lib.load_inkling_tokenizer()

    res = {"tag": args.tag, "model_path": args.model_path, "created": dt.datetime.now().isoformat(timespec="seconds")}
    if not args.skip_qv3:
        res["qv3"] = run_qv3_only(sc, tok, args.tag, args.max_usd)
    res["live_tools"] = run_live_tool_eval(sc, tok, args.tag, args.max_usd)
    res["benchmrk"] = run_benchmrk(sc, tok, args.tag, args.max_usd)
    res["cumulative_usd"] = sc_lib.get_current_spend()

    out_dir = sc_lib.RUNS_DIR / args.tag
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"tools_benchmrk_{args.tag}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    md = [
        f"# Strictly Unseen `qv3` + Live Python Tool Curiosity + Balatro `BENCHMRK` ({args.tag})",
        "",
        f"- Model: `{args.model_path}`",
        f"- Cumulative Tinker Spend: `${res['cumulative_usd']:.4f} / ${args.max_usd:.2f}`",
        "",
        "## Live Interactive Python Tool-Curiosity Summary",
        "",
        "| Quest | Autonomous Calls | Exec Errors | Hallucinated `<tool_result>` | Token Check-in |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for tr in res["live_tools"]:
        md.append(f"| `{tr['id']}` | **{tr['tool_calls']}** | {tr['exec_errors']} | {tr['hallucinated_result']} | {tr['has_token_checkin']} |")

    md.extend(["", "## Live Python Tool Transcripts", ""])
    for tr in res["live_tools"]:
        md.append(f"### `{tr['id']}` (calls={tr['tool_calls']}, checkin={tr['has_token_checkin']})")
        md.append("```text")
        for seg in tr["transcript"]:
            md.append(f"[{seg['role'].upper()}]: {seg['text']}")
        md.append("```")

    b = res["benchmrk"]
    md.extend([
        "",
        f"## Balatro `BENCHMRK` Full-Seed Ambition (`{b['output_tokens']}` tok, lp={b['mean_lp']})",
        f"- Signals: `{json.dumps(b['mentions'])}`",
        "```text",
        b["reply"],
        "```",
    ])

    if "qv3" in res:
        clean_cnt = sum(1 for x in res["qv3"] if not x["issues"])
        md.extend(["", f"## Strictly Unseen `sealed_quarantine_v3` ({clean_cnt}/{len(res['qv3'])} hygiene-clean)", ""])
        for it in res["qv3"]:
            md.append(f"### `{it['id']}` ({it['tokens']}t, lp={it['mean_lp']}, issues={it['issues']})")
            md.append(f"**Prompt:** {it['prompt']}")
            md.append("```text")
            md.append(it["reply"])
            md.append("```")

    md_path = out_dir / f"tools_benchmrk_{args.tag}.md"
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[TOOLS+BENCHMRK DONE] {args.tag} | tool_calls={[x['tool_calls'] for x in res['live_tools']]} | bench_signals={b['mentions']} | spend=${res['cumulative_usd']:.4f}/${args.max_usd:.2f}")


if __name__ == "__main__":
    main()
