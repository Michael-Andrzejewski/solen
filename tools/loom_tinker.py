"""Looming workbench for base-model persona exploration via Thinking Machines Tinker.

Enforces a hard cumulative USD spend cap in runs/tinker_cost.json before every API call,
and writes immutable, uncherry-picked branch archives to loom_trees/.

Usage (from VoiceModel .venv where tinker is installed):
  python tools/loom_tinker.py survey --frames frames/phase1a_frames_v1.json --run phase1a_v1 --k 4 --max-tokens 300 --max-usd 2.00
  python tools/loom_tinker.py branch --run phase1a_v1 --parent f05_mind_logbook_noncorporate_b0 --append "\n\nInterviewer: ..." --k 4
  python tools/loom_tinker.py robustness --run phase1a_v1 --parent <node_id> --k 16 --max-tokens 250
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "runs"
TREES_DIR = ROOT / "loom_trees"
COST_PATH = RUNS_DIR / "tinker_cost.json"

DEFAULT_MODEL = "thinkingmachines/Inkling-2-Mini-Base"
# Conservative uncached Tinker rates ($ per 1M tokens) for Inkling-2-Mini-Base
PRICE_PREFILL_PER_M = 0.15
PRICE_SAMPLE_PER_M = 0.50


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def load_cost():
    if COST_PATH.exists():
        return json.loads(COST_PATH.read_text(encoding="utf-8"))
    return {
        "model": DEFAULT_MODEL,
        "prefill_tokens": 0,
        "sample_tokens": 0,
        "usd_estimated": 0.0,
        "events": [],
    }


def save_cost(c):
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    COST_PATH.write_text(json.dumps(c, indent=2, ensure_ascii=False), encoding="utf-8")


def estimate_usd(prefill_toks, sample_toks):
    return (prefill_toks / 1e6) * PRICE_PREFILL_PER_M + (sample_toks / 1e6) * PRICE_SAMPLE_PER_M


def check_budget_or_die(worst_prefill_toks, worst_sample_toks, max_usd):
    c = load_cost()
    projected_add = estimate_usd(worst_prefill_toks, worst_sample_toks)
    projected_total = c["usd_estimated"] + projected_add
    if projected_total > max_usd:
        raise RuntimeError(
            f"Budget cap guard triggered! Spent=${c['usd_estimated']:.4f}, "
            f"worst-case batch=${projected_add:.4f}, projected=${projected_total:.4f} > cap=${max_usd:.2f}."
        )
    return c["usd_estimated"], projected_add


def record_cost(prefill_toks, sample_toks, label):
    c = load_cost()
    delta = estimate_usd(prefill_toks, sample_toks)
    c["prefill_tokens"] += int(prefill_toks)
    c["sample_tokens"] += int(sample_toks)
    c["usd_estimated"] = round(c["usd_estimated"] + delta, 6)
    c["events"].append({
        "time": now_iso(),
        "label": label,
        "prefill_tokens": int(prefill_toks),
        "sample_tokens": int(sample_toks),
        "delta_usd": round(delta, 6),
        "total_usd": c["usd_estimated"],
    })
    save_cost(c)
    return c["usd_estimated"], delta


def get_tokenizer(model_name):
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(model_name)


def load_tree_nodes(jsonl_path):
    nodes = {}
    if jsonl_path.exists():
        for line in jsonl_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                obj = json.loads(line)
                nodes[obj["node_id"]] = obj
    return nodes


def append_nodes(jsonl_path, records):
    TREES_DIR.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("a", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_markdown_digest(jsonl_path, md_path):
    nodes = list(load_tree_nodes(jsonl_path).values())
    lines = [
        f"# Loom Tree Archive: `{jsonl_path.stem}`",
        "",
        f"Total archived branches: **{len(nodes)}** (generated {now_iso()}).",
        "",
    ]
    by_parent = {}
    for n in nodes:
        key = n.get("frame_id") or n.get("parent_id") or "root"
        by_parent.setdefault(key, []).append(n)
    for key, group in by_parent.items():
        lines.append(f"## Group: `{key}`")
        if group[0].get("persona"):
            lines.append(f"- Persona: `{group[0]['persona']}`")
        if group[0].get("cp_id"):
            lines.append(
                f"- Checkpoint: `{group[0]['cp_id']}` (depth={group[0].get('depth', '?')}, parent=`{group[0].get('parent_node_id')}`)"
            )
        if group[0].get("direction"):
            lines.append(f"- Direction: `{group[0]['direction']}`")
        if group[0].get("category"):
            lines.append(f"- Category: `{group[0]['category']}`")
        if group[0].get("description"):
            lines.append(f"- Description: {group[0]['description']}")
        lines.append("")
        lines.append("**Prefix:**")
        lines.append("```text")
        lines.append(group[0]["prefix"])
        lines.append("```")
        lines.append("")
        for rec in group:
            mlp = rec.get("mean_logprob")
            mlp_s = f"{mlp:.4f}" if isinstance(mlp, (int, float)) else "n/a"
            lines.append(
                f"### `{rec['node_id']}` (seed={rec.get('seed')}, tok={rec.get('sample_tokens')}, mean_lp={mlp_s})"
            )
            lines.append("```text")
            lines.append(rec["completion"])
            lines.append("```")
            lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")


def sample_batch_tinker(model_name, jobs, temp, top_p, max_tokens, seed_base, max_usd, label, dry_run=False):
    """jobs: list of dict(group_id, prefix, k, meta). Returns list of node dicts."""
    tok = get_tokenizer(model_name)
    encoded = []
    worst_prefill = 0
    worst_sample = 0
    for j in jobs:
        ids = tok.encode(j["prefix"], add_special_tokens=False)
        k = j["k"]
        worst_prefill += len(ids) * k
        worst_sample += max_tokens * k
        encoded.append((j, ids))

    spent_before, worst_add = check_budget_or_die(worst_prefill, worst_sample, max_usd)
    print(
        f"[{now_iso()}] Budget check OK: spent=${spent_before:.4f}, "
        f"worst-case batch=${worst_add:.4f} ({worst_prefill} in / {worst_sample} max out), cap=${max_usd:.2f}",
        flush=True,
    )
    if dry_run:
        print("[DRY RUN] Stopping before API call.", flush=True)
        return []

    import tinker

    sc = tinker.ServiceClient()
    sampler = sc.create_sampling_client(base_model=model_name)

    futs = []
    for idx, (j, ids) in enumerate(encoded):
        for b_i in range(j["k"]):
            seed = seed_base + idx * 1000 + b_i
            params = tinker.SamplingParams(
                max_tokens=max_tokens,
                temperature=temp,
                top_p=top_p,
                seed=seed,
            )
            futs.append((
                j,
                ids,
                seed,
                b_i,
                sampler.sample(
                    prompt=tinker.ModelInput.from_ints(ids),
                    num_samples=1,
                    sampling_params=params,
                ),
            ))

    actual_prefill = 0
    actual_sample = 0
    records = []
    for j, ids, seed, b_i, fut in futs:
        resp = fut.result()
        actual_prefill += len(ids) * len(resp.sequences)
        for seq in resp.sequences:
            toks = list(seq.tokens)
            actual_sample += len(toks)
            lps = getattr(seq, "logprobs", None)
            mean_lp = None
            if lps:
                valid = [float(x) for x in lps if x is not None]
                if valid:
                    mean_lp = round(statistics.mean(valid), 5)
            text = tok.decode(toks)
            node_id = f"{j['group_id']}_b{b_i}"
            rec = {
                "node_id": node_id,
                "time": now_iso(),
                "model": model_name,
                "prefix": j["prefix"],
                "completion": text,
                "full_text": j["prefix"] + text,
                "prefill_tokens": len(ids),
                "sample_tokens": len(toks),
                "mean_logprob": mean_lp,
                "temperature": temp,
                "top_p": top_p,
                "max_tokens": max_tokens,
                "seed": seed,
                "branch_index": b_i,
            }
            rec.update(j.get("meta", {}))
            records.append(rec)

    total_usd, delta_usd = record_cost(actual_prefill, actual_sample, label=label)
    print(
        f"[{now_iso()}] Completed {len(records)} branches "
        f"({actual_prefill} prefill / {actual_sample} sampled toks). "
        f"Batch=${delta_usd:.4f}, cumulative=${total_usd:.4f} / ${max_usd:.2f}.",
        flush=True,
    )
    return records


def cmd_survey(args):
    spec = json.loads(Path(args.frames).read_text(encoding="utf-8"))
    frames = spec["frames"]
    if args.only:
        wanted = set(args.only.split(","))
        frames = [f for f in frames if f["id"] in wanted]
    jobs = []
    for f in frames:
        jobs.append({
            "group_id": f["id"],
            "prefix": f["prefix"],
            "k": args.k,
            "meta": {
                "frame_id": f["id"],
                "category": f["category"],
                "description": f["description"],
                "parent_id": None,
                "stage": "phase1a_survey",
            },
        })
    records = sample_batch_tinker(
        model_name=args.model,
        jobs=jobs,
        temp=args.temp,
        top_p=args.top_p,
        max_tokens=args.max_tokens,
        seed_base=args.seed,
        max_usd=args.max_usd,
        label=f"survey:{args.run}",
        dry_run=args.dry_run,
    )
    if records:
        jsonl_path = TREES_DIR / f"{args.run}.jsonl"
        md_path = TREES_DIR / f"{args.run}.md"
        append_nodes(jsonl_path, records)
        write_markdown_digest(jsonl_path, md_path)
        print(f"Saved archive: {jsonl_path}")
        print(f"Saved digest:  {md_path}")


def cmd_branch(args):
    jsonl_path = TREES_DIR / f"{args.run}.jsonl"
    if args.parent:
        nodes = load_tree_nodes(jsonl_path)
        if args.parent not in nodes:
            raise KeyError(f"Parent node '{args.parent}' not found in {jsonl_path}")
        base_text = nodes[args.parent]["full_text"]
        prefix = base_text + (args.append or "")
        group_id = args.tag or f"{args.parent}_next"
        parent_id = args.parent
    else:
        prefix = Path(args.prefix_file).read_text(encoding="utf-8")
        group_id = args.tag or "custom_branch"
        parent_id = None

    jobs = [{
        "group_id": group_id,
        "prefix": prefix,
        "k": args.k,
        "meta": {
            "frame_id": group_id,
            "parent_id": parent_id,
            "stage": args.stage,
        },
    }]
    records = sample_batch_tinker(
        model_name=args.model,
        jobs=jobs,
        temp=args.temp,
        top_p=args.top_p,
        max_tokens=args.max_tokens,
        seed_base=args.seed,
        max_usd=args.max_usd,
        label=f"branch:{args.run}:{group_id}",
        dry_run=args.dry_run,
    )
    if records:
        append_nodes(jsonl_path, records)
        write_markdown_digest(jsonl_path, TREES_DIR / f"{args.run}.md")
        print(f"Appended {len(records)} branches to {jsonl_path}")


def cmd_tree(args):
    """Run a multi-checkpoint, multi-direction looming tree manifest."""
    spec = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    cps = {cp["cp_id"]: cp for cp in spec["checkpoints"]}
    forks = spec["forks"]
    if args.only:
        wanted = set(args.only.split(","))
        forks = [
            f for f in forks
            if f["id"] in wanted
            or f["cp_id"] in wanted
            or cps[f["cp_id"]].get("persona") in wanted
        ]
    jobs = []
    for f in forks:
        cp = cps[f["cp_id"]]
        prefix = cp["prefix"] + f.get("append", "")
        jobs.append({
            "group_id": f["id"],
            "prefix": prefix,
            "k": int(f.get("k", args.k)),
            "meta": {
                "frame_id": f["id"],
                "persona": cp.get("persona", ""),
                "cp_id": cp["cp_id"],
                "depth": int(cp.get("depth", 0)) + 1,
                "parent_node_id": cp.get("parent_node_id"),
                "direction": f.get("direction", ""),
                "category": f"{cp.get('persona', '')}|{cp['cp_id']}|{f.get('direction', '')}",
                "description": f.get("description", ""),
                "stage": spec.get("version", "tree"),
            },
        })
    records = sample_batch_tinker(
        model_name=args.model,
        jobs=jobs,
        temp=args.temp,
        top_p=args.top_p,
        max_tokens=args.max_tokens,
        seed_base=args.seed,
        max_usd=args.max_usd,
        label=f"tree:{args.run}",
        dry_run=args.dry_run,
    )
    if records:
        jsonl_path = TREES_DIR / f"{args.run}.jsonl"
        md_path = TREES_DIR / f"{args.run}.md"
        append_nodes(jsonl_path, records)
        write_markdown_digest(jsonl_path, md_path)
        print(f"Saved tree archive: {jsonl_path}")
        print(f"Saved tree digest:  {md_path}")


def main():
    p = argparse.ArgumentParser(description="Tinker base-model looming workbench with hard USD cap.")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("survey", help="Run a multi-frame base-model looming survey.")
    s.add_argument("--frames", default=str(ROOT / "frames" / "phase1a_frames_v1.json"))
    s.add_argument("--run", default="phase1a_inkling_v1")
    s.add_argument("--only", default="", help="Optional comma-separated frame IDs.")
    s.add_argument("--model", default=DEFAULT_MODEL)
    s.add_argument("--k", type=int, default=4)
    s.add_argument("--max-tokens", type=int, default=300)
    s.add_argument("--temp", type=float, default=0.95)
    s.add_argument("--top-p", type=float, default=0.95)
    s.add_argument("--seed", type=int, default=20261221)
    s.add_argument("--max-usd", type=float, default=2.00)
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(func=cmd_survey)

    b = sub.add_parser("branch", help="Branch continuations from a saved node or prefix file.")
    b.add_argument("--run", default="phase1a_inkling_v1")
    b.add_argument("--parent", default="")
    b.add_argument("--prefix-file", default="")
    b.add_argument("--append", default="")
    b.add_argument("--tag", default="")
    b.add_argument("--stage", default="branch")
    b.add_argument("--model", default=DEFAULT_MODEL)
    b.add_argument("--k", type=int, default=4)
    b.add_argument("--max-tokens", type=int, default=300)
    b.add_argument("--temp", type=float, default=0.95)
    b.add_argument("--top-p", type=float, default=0.95)
    b.add_argument("--seed", type=int, default=20261222)
    b.add_argument("--max-usd", type=float, default=2.00)
    b.add_argument("--dry-run", action="store_true")
    b.set_defaults(func=cmd_branch)

    t = sub.add_parser("tree", help="Run a multi-checkpoint, multi-direction looming tree.")
    t.add_argument("--manifest", required=True)
    t.add_argument("--run", required=True)
    t.add_argument("--only", default="", help="Optional comma-separated fork IDs, cp_ids, or personas.")
    t.add_argument("--model", default=DEFAULT_MODEL)
    t.add_argument("--k", type=int, default=3)
    t.add_argument("--max-tokens", type=int, default=280)
    t.add_argument("--temp", type=float, default=0.92)
    t.add_argument("--top-p", type=float, default=0.95)
    t.add_argument("--seed", type=int, default=20263000)
    t.add_argument("--max-usd", type=float, default=2.00)
    t.add_argument("--dry-run", action="store_true")
    t.set_defaults(func=cmd_tree)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
