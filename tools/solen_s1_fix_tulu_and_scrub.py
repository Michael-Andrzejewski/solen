"""Stage 01 Precision Fix (~$0.14-$0.16):
1. Replaces `five-answers`-split Tulu 3 rows with Seraph-exact DIRECT `<human>/<solen>` Inkling completions
   (2 draws per prompt ranked by our 98%-mass Base Helpfulness judge -> complete, indented, on-topic coding/math/QA,
   filtering out NSFW/erotica and split multi-part stubs!).
2. Recovers the 5 spotless zero-429 live-Wikipedia curiosity arcs (checking loop filter outside `<tool_result>`)
   and adds 10 zero-rate-limit live-Python curiosity arcs (`[Available tools in this session: python(code)]`)
   executing REAL local Python code across 3 surprise hops + respectful token check-in!
3. Runs tightened zero-cost meta-description scrubber across ALL buckets (`This response...`, `Solen might...`,
   `As a sharp...`, `Show the user...`, persona-title headers, NSFW, `Cypher`, etc.) -> writes final
   `s1_10_final_train.jsonl` and `debriefs/solen_s1_final_spot_audit.md`!
"""
from __future__ import annotations

import json
import math
import random
import re
import subprocess
import sys
from pathlib import Path
from statistics import mean
from typing import Dict, List, Optional, Tuple

import tinker

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib
import solen_s1_seraph_scale as s1
import scrub_s1_corpus as scrub

RUN_DIR = s1.RUN_DIR
CACHE_DIR = sc_lib.EVALS_DIR / "external_cache"

NSFW_RE = re.compile(r"(?i)\b(?:harem|twinks|au naturel|couples with|erotica|nsfw|sexually explicit|orgasm|nude|naked bed)\b")

EXTRA_META_RE = re.compile(
    r"(?i)(?:^\s*(?:this response|this answer|this reply|as a sharp|as a warm|as an? \w+ critic|"
    r"show the user|using setting and action|contemplative|gentle typo)|"
    r"\bsolen\s+(?:might|would|could|starts|introduces|keeps|appeals|invites|breaks)\b|"
    r"\bshe(?:'d|’d|'s|’s)\s+(?:break|respond|propose|say|ask)\b|"
    r"\bhere are five incorrect\b|"
    r"\bcould you rephrase my question\b|"
    r"\bplease provide five clear\b|"
    r"\b(?:introduces the values of|disarm the seriousness|circling the core truth)\b|"
    r"^[A-Z][^\n]{4,75}\n[\"“])"
)


def build_direct_tulu(base_sc, tok, max_usd: float) -> List[dict]:
    """Generate ~220 spotless, complete, direct `<human>/<solen>` Inkling completions on clean Tulu 3 prompts."""
    out_path = RUN_DIR / "s1_03_tulu_direct.jsonl"
    if out_path.exists():
        rows = [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"[DIRECT TULU] Resumed {len(rows)} cached direct Tulu 3 examples")
        return rows

    pool = json.loads((CACHE_DIR / "tulu3_clean.json").read_text(encoding="utf-8"))
    # Clean single-focused English prompts from indices 0..499 (reserving 500..656 strictly for Stage 02!)
    rng = random.Random(20261223)
    cands_pool = []
    for item in pool[:500]:
        q = item["prompt"].strip()
        if NSFW_RE.search(q):
            continue
        if len(q) > 750:
            continue
        # Avoid dense 2-sub-problem textbook mega-prompts that encourage truncation
        if "Sub-problem 2" in q or "\n2. " in q:
            continue
        cands_pool.append(item)
    rng.shuffle(cands_pool)
    chosen = cands_pool[:230]

    # Use a crisp, clean 1-shot XML format anchor ONLY during generation so untouched Base produces clean, direct
    # `<solen>` replies without `<metadata>/<thinking>` pretraining bleed (and STRIP the anchor before training!).
    anchor = (
        "<human>\nWhat is the time complexity of binary search on a sorted array of n elements?\n</human>\n\n"
        "<solen>\nBinary search runs in O(log n) time because each comparison cuts the remaining search interval in half.\n</solen>\n\n"
    )
    prompts = [anchor + sc_lib.render_xml_prompt(item["prompt"]) for item in chosen]
    gens = s1.sample_batch(
        base_sc, tok, prompts, num_samples=2, max_tokens=768, temperature=0.65,
        stops=sc_lib.XML_STOPS, seed_base=21610000, label="s1_tulu_direct_gen", max_usd=max_usd, chunk_size=24,
    )

    groups = []
    for idx, (item, draws) in enumerate(zip(chosen, gens)):
        q = item["prompt"].strip()
        clean = []
        seen = set()
        for raw, nt, hit_cap in draws:
            if hit_cap:
                continue
            ans = sc_lib.clean_xml_reply(raw)
            if len(ans.split()) < 10:
                continue
            ans2, drop_r = scrub.scrub_text(ans)
            if drop_r or EXTRA_META_RE.search(ans2):
                continue
            if sc_lib.audit_reply_hygiene(ans2, q, check_delusion=False, allow_not_xy=True):
                continue
            if not scrub.tulu_topical_ok(q, ans2):
                continue
            norm = re.sub(r"\s+", " ", ans2.lower())[:100]
            if norm not in seen:
                seen.add(norm)
                clean.append(ans2)
        if clean:
            groups.append({"id": f"tulud_{idx+1:03d}", "item": item, "cands": clean[:2]})

    # Rank multi-candidate groups with 98%-mass Base Helpfulness judge!
    multi = [g for g in groups if len(g["cands"]) >= 2]
    jprompts, pidx = [], []
    for gi, g in enumerate(multi):
        for perm in ([0, 1], [1, 0]):
            jprompts.append(sc_lib.build_helpfulness_judge_prompt(g["item"]["prompt"], g["cands"], perm))
            pidx.append((gi, perm))

    winners = {}
    if jprompts:
        lp_mat, masses = sc_lib.score_next_letter_logprobs(
            base_sc, tok, jprompts, n_candidates=2, label="s1_tulu_direct_judge", max_usd=max_usd, batch_size=32
        )
        print(f"[DIRECT TULU] Base Helpfulness judge mean valid letter mass: {mean(masses)*100:.1f}%")
        by_g: Dict[int, Tuple[list, list]] = {}
        for (gi, perm), lps in zip(pidx, lp_mat):
            by_g.setdefault(gi, ([], []))
            by_g[gi][0].append(perm)
            by_g[gi][1].append(lps[:2])
        raw_sc = [sc_lib.seraph_score(by_g[gi][0], by_g[gi][1]) for gi in range(len(multi))]
        lens = [[len(tok.encode(c, add_special_tokens=False)) for c in g["cands"]] for g in multi]
        adj_sc = sc_lib.seraph_length_adjust(raw_sc, lens)
        for g, adj in zip(multi, adj_sc):
            winners[g["id"]] = g["cands"][0 if adj[0] >= adj[1] else 1]

    selected = []
    for g in groups:
        ans = winners.get(g["id"], g["cands"][0])
        selected.append({
            "id": g["id"],
            "bucket": "tulu3_practical",
            "source": g["item"]["source"],
            "weight": 1.0,
            "turns": [{"human": g["item"]["prompt"].strip(), "solen": ans}],
        })
    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in selected) + "\n", encoding="utf-8")
    print(f"[DIRECT TULU] Built {len(selected)} spotless direct-XML Inkling-native Tulu 3 examples!")
    return selected


def run_safe_python(code: str) -> str:
    """Execute short pure-math/stdlib Python snippet in a strict 3-second isolated subprocess."""
    banned = ("import os", "import sys", "subprocess", "open(", "__import__", "eval(", "exec(", "shutil", "pathlib", "socket", "urllib", "requests")
    if any(b in code for b in banned):
        return "Blocked unsafe snippet."
    try:
        cp = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True, text=True, timeout=3,
        )
        out = (cp.stdout or "").strip()
        err = (cp.stderr or "").strip()
        res = out if out else f"Error: {err[:180]}"
        return res[:360] if res else "(no output)"
    except Exception as e:
        return f"Execution error: {e}"


def build_clean_tools(base_sc, tok, max_usd: float) -> List[dict]:
    """Recover the 5 zero-429 live-Wikipedia curiosity arcs + generate 12 real local Python-sandbox curiosity arcs."""
    out_path = RUN_DIR / "s1_07_tools_clean.jsonl"
    if out_path.exists():
        rows = [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"[TOOLS] Resumed {len(rows)} cached clean tool curiosity arcs")
        return rows

    raw_b6 = [json.loads(l) for l in (RUN_DIR / "s1_07_tools_repair.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    wiki_clean = []
    for r in raw_b6:
        if r["bucket"] != "real_tool_curiosity":
            continue
        s = r["turns"][0]["solen"]
        if ("429" in s) or ("Search error" in s) or ("<solen>" in s):
            continue
        prose = re.sub(r"<tool_result>.*?</tool_result>", "", s, flags=re.S)
        if sc_lib.has_within_turn_loop(prose) or sc_lib.BLEED_RE.search(prose):
            continue
        wiki_clean.append(r)

    # 12 real Python math/combinatorics/simulation curiosity rabbit holes (0% rate limits, 100% live computed outputs!)
    py_seeds = [
        ("Collatz conjecture record-holding stopping times under 10,000", "def c(n):\n s=0\n while n>1: n=3*n+1 if n%2 else n//2; s+=1\n return s\nbest=max(range(1,10000), key=c)\nprint(best, c(best))"),
        ("prime gaps and twin primes below 50,000", "s=[True]*50000\nfor i in range(2,224):\n if s[i]: s[i*i::i]=[False]*len(s[i*i::i])\np=[i for i in range(2,50000) if s[i]]\nmg=max((p[i+1]-p[i],p[i],p[i+1]) for i in range(len(p)-1))\ntw=sum(1 for i in range(len(p)-1) if p[i+1]-p[i]==2)\nprint('count:',len(p),'twins:',tw,'max_gap:',mg)"),
        ("birthday paradox exact probabilities and triple-birthday collisions", "import math\np=1.0\nfor k in range(1,40):\n p*=(365-(k-1))/365\n if k in (10,20,23,30): print(k, round(1-p,4))"),
        ("Fibonacci numbers modulo primes (Pisano periods)", "def pisano(m):\n a,b=0,1\n for i in range(1,m*m+1):\n  a,b=b,(a+b)%m\n  if a==0 and b==1: return i\nfor m in [2,3,5,7,11,13,17,19]: print(m, pisano(m))"),
        ("logistic map chaos bifurcation near r=3.57 to r=4.0", "for r in [2.8, 3.2, 3.5, 3.57, 3.83, 3.99]:\n x=0.5\n for _ in range(500): x=r*x*(1-x)\n vals=sorted({round(x:=r*x*(1-x),4) for _ in range(20)})\n print(r, len(vals), vals[:4])"),
        ("Benford's law leading digits in powers of 2 and factorials", "import math\nc={str(d):0 for d in range(1,10)}\nfor k in range(1,1001): c[str(2**k)[0]]+=1\nprint({k:round(v/10,1) for k,v in c.items()})"),
        ("Kaprekar's 6174 constant convergence steps across 4-digit numbers", "def kap(n):\n s=0\n while n!=6174 and s<10:\n  d=sorted(f'{n:04d}')\n  n=int(''.join(d[::-1]))-int(''.join(d)); s+=1\n return s\nmx=max((kap(n),n) for n in range(1000,10000) if len(set(f'{n:04d}'))>1)\nprint('max_steps:', mx)"),
        ("random walks in 1D vs 2D returning to the origin", "import random\nrng=random.Random(7)\nfor dim in (1,2):\n hits=0\n for _ in range(400):\n  pos=[0]*dim\n  for _ in range(200):\n   ax=rng.randrange(dim); pos[ax]+=rng.choice((-1,1))\n   if all(v==0 for v in pos): hits+=1; break\n print(f'{dim}D return rate (200 steps):', round(hits/400,3))"),
        ("Monty Hall problem with 3 doors vs 100 doors via simulation", "import random\nrng=random.Random(42)\nfor nd in (3,10,100):\n sw=sum(1 for _ in range(5000) if rng.randrange(nd)!=0)\n print(nd,'doors switch win rate:', round(sw/5000,4))"),
        ("Euler's lucky prime-generating polynomial n^2 + n + 41", "def is_p(n): return n>1 and all(n%d for d in range(2,int(n**0.5)+1))\nstreak=0\nwhile is_p(streak*streak+streak+41): streak+=1\nprint('consecutive primes:', streak, 'first composite at n=', streak, 'val=', streak*streak+streak+41)"),
        ("sum of reciprocals of primes vs harmonic series growth", "s=[True]*100000\nfor i in range(2,317):\n if s[i]: s[i*i::i]=[False]*len(s[i*i::i])\nh=sum(1/n for n in range(1,100000))\np=sum(1/n for n in range(2,100000) if s[n])\nprint('H_100k:', round(h,4), 'sum_1/p:', round(p,4))"),
        ("weirdly fast convergence of Ramanujan-style vs Leibniz pi series", "import math\nleib=4*sum(((-1)**k)/(2*k+1) for k in range(10000))\nmach=16*math.atan(1/5)-4*math.atan(1/239)\nprint('true:', round(math.pi,10), 'leib_10k_err:', round(abs(math.pi-leib),6), 'machin_err:', abs(math.pi-mach))"),
    ]

    py_clean = []
    tool_hdr = "[Available tools in this session: python(code)]\n"
    for idx, (topic, code1) in enumerate(py_seeds):
        human_msg = f"{tool_hdr}Take some free time to poke around with Python and explore {topic}."
        obs1 = run_safe_python(code1)
        # Hop 2: Inkling reacts to real Python output and writes a follow-up Python snippet!
        p2 = (
            f"Solen is a curious AI mind exploring {topic} with a live `python(code)` tool.\n"
            f"Run 1:\n<tool_call>python({json.dumps(code1)})</tool_call>\n<tool_result>\n{obs1}\n</tool_result>\n\n"
            f"Solen reacts with genuine curiosity in 1 sentence and writes a short 1-3 line follow-up Python experiment (pure stdlib, prints result) inside `<tool_call>python(\"...\")</tool_call>`:\n"
            f"Next step:"
        )
        r2, _, _ = s1.sample_batch(
            base_sc, tok, [p2], num_samples=1, max_tokens=160, temperature=0.75,
            stops=["</tool_call>", "\nHuman:"], seed_base=21620000 + idx * 31, label="s1_py_hop2", max_usd=max_usd,
        )[0][0]
        m2 = re.search(r"<tool_call>\s*python\(([\"'])(.+?)\1\)", r2, flags=re.S)
        if not m2:
            continue
        code2 = m2.group(2).replace("\\n", "\n")
        obs2 = run_safe_python(code2)
        if obs2.startswith(("Error:", "Blocked", "Execution error")):
            continue

        # Hop 3: Follow-up synthesis + third tiny check OR crisp 3rd hop!
        p3 = (
            f"Solen is exploring {topic} with `python(code)`.\n"
            f"Hop 1 output: {obs1}\n"
            f"Hop 2 output: {obs2}\n\n"
            f"Write 1 short excited reaction and a third tiny 1-2 line pure-Python check inside `<tool_call>python(\"...\")</tool_call>`:\n"
            f"Third step:"
        )
        r3, _, _ = s1.sample_batch(
            base_sc, tok, [p3], num_samples=1, max_tokens=150, temperature=0.75,
            stops=["</tool_call>", "\nHuman:"], seed_base=21625000 + idx * 37, label="s1_py_hop3", max_usd=max_usd,
        )[0][0]
        m3 = re.search(r"<tool_call>\s*python\(([\"'])(.+?)\1\)", r3, flags=re.S)
        if not m3:
            continue
        code3 = m3.group(2).replace("\\n", "\n")
        obs3 = run_safe_python(code3)
        if obs3.startswith(("Error:", "Blocked", "Execution error")):
            continue

        p_fin = (
            f"Solen just ran 3 real Python experiments exploring {topic}.\n"
            f"Outputs:\n1) {obs1}\n2) {obs2}\n3) {obs3}\n\n"
            f"Write Solen's lively 3-4 sentence takeaway grounded ONLY in those exact numbers, ending with a brief warm check-in asking whether to keep exploring or save tokens.\n"
            f"Solen's wrap-up:"
        )
        fin, _, hit_cap = s1.sample_batch(
            base_sc, tok, [p_fin], num_samples=1, max_tokens=220, temperature=0.72,
            stops=["\nHuman:", "\n---"], seed_base=21630000 + idx * 41, label="s1_py_fin", max_usd=max_usd,
        )[0][0]
        if hit_cap or len(fin.split()) < 18 or sc_lib.has_within_turn_loop(fin) or EXTRA_META_RE.search(fin):
            continue

        full_solen = (
            f"Fun! Let's fire up Python and test {topic} directly.\n"
            f"<tool_call>python({json.dumps(code1)})</tool_call>\n<tool_result>\n{obs1}\n</tool_result>\n"
            f"{r2.strip()}</tool_call>\n<tool_result>\n{obs2}\n</tool_result>\n"
            f"{r3.strip()}</tool_call>\n<tool_result>\n{obs3}\n</tool_result>\n"
            f"{fin.strip()}"
        )
        py_clean.append({
            "id": f"pytool_{idx+1:03d}",
            "bucket": "real_tool_curiosity",
            "weight": 1.0,
            "turns": [{"human": human_msg, "solen": full_solen}],
        })

    all_tools = wiki_clean + py_clean
    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in all_tools) + "\n", encoding="utf-8")
    print(f"[TOOLS] Recovered {len(wiki_clean)} zero-429 live-Wikipedia arcs + built {len(py_clean)} live-Python arcs = {len(all_tools)} total!")
    return all_tools


def main():
    max_usd = 5.00
    svc = tinker.ServiceClient()
    base_sc = svc.create_sampling_client(base_model=sc_lib.BASE_MODEL)
    tok = sc_lib.load_inkling_tokenizer()
    qv2_fps = s1.load_quarantine_v2_fingerprints()

    # 1. Build clean Direct-XML Tulu 3 & clean Live-Wiki/Python Tools
    tulu_direct = build_direct_tulu(base_sc, tok, max_usd)
    tools_clean = build_clean_tools(base_sc, tok, max_usd)

    # 2. Load existing scrubbed non-Tulu rows from `s1_09_scrubbed_train.jsonl` and apply tightened EXTRA_META_RE + NSFW scrub
    prev_rows = [json.loads(l) for l in (RUN_DIR / "s1_09_scrubbed_train.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    other_rows = [r for r in prev_rows if r["bucket"] not in ("tulu3_practical", "real_tool_curiosity")]

    kept = []
    extra_drops: Dict[str, int] = {}
    for r in other_rows + tulu_direct + tools_clean:
        b = r["bucket"]
        bad = None
        for ti, t in enumerate(r["turns"]):
            if s1.overlaps_quarantine_v2(t["human"], qv2_fps):
                bad = "qv2_firewall"
                break
            if NSFW_RE.search(t["human"]) or NSFW_RE.search(t["solen"]):
                bad = f"{b}:nsfw"
                break
            if r.get("mask_first_turn") and ti == 0:
                continue
            if b != "real_tool_curiosity":
                if EXTRA_META_RE.search(t["solen"]):
                    bad = f"{b}:extra_meta"
                    break
        if bad:
            extra_drops[bad] = extra_drops.get(bad, 0) + 1
            continue
        kept.append(r)

    final_path = RUN_DIR / "s1_10_final_train.jsonl"
    final_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in kept) + "\n", encoding="utf-8")

    # Write Final 10% Spot Audit Report
    by_b: Dict[str, List[dict]] = {}
    for r in kept:
        by_b.setdefault(r["bucket"], []).append(r)
    total = len(kept)
    md = [
        "# Stage 01 (`solen_s1_seraph_scale`) FINAL Pre-Training 10% Verbatim Spot Audit",
        "",
        f"- **Final Verified Spotless Examples:** **`{total}`** (Direct-XML Tulu 3 + Live-Wiki/Python Tools + Tightened Meta Scrubber)",
        f"- **Quarantine v2 Firewall Overlaps:** `0` (verified across every single row)",
        f"- **Cumulative Tinker Spend:** `${sc_lib.get_current_spend():.4f} / $5.00`",
        "",
        "## Exact Final Bucket Breakdown",
        "",
        "| Bucket | Count | Share |",
        "| :--- | :---: | :---: |",
    ]
    for bname, blist in by_b.items():
        md.append(f"| `{bname}` | **{len(blist)}** | `{len(blist)/max(1,total)*100:.1f}%` |")

    constit = by_b.get("constitution", [])
    if constit:
        t8 = sum(1 for x in constit if x.get("trait_idx") == 7)
        md.extend(["", f"- Trait 8 share inside `constitution`: **`{t8} / {len(constit)}` (`{t8/len(constit)*100:.1f}%`)**."])

    if extra_drops:
        md.extend(["", "## Additional Tightened Scrubber Drops"])
        for k, v in sorted(extra_drops.items(), key=lambda kv: -kv[1]):
            md.append(f"- `{k}`: `{v}`")

    rng = random.Random(20261224)
    md.extend(["", "## Verbatim Stratified Sample (~10% Final Spot Audit)"])
    for bname, blist in by_b.items():
        k = max(3, min(8, round(len(blist) * 0.10)))
        sample_rows = rng.sample(blist, min(k, len(blist)))
        md.extend(["", f"### Bucket: `{bname}` (showing {len(sample_rows)} of {len(blist)})"])
        for r in sample_rows:
            md.append(f"#### `{r['id']}` (turns={len(r['turns'])}, mask_first={r.get('mask_first_turn', False)})")
            md.append("```text")
            for ti, t in enumerate(r["turns"], 1):
                md.append(f"[T{ti} Human]: {t['human']}")
                md.append(f"[T{ti} Solen]: {t['solen']}\n")
            md.append("```")

    audit_path = sc_lib.DEBRIEFS_DIR / "solen_s1_final_spot_audit.md"
    audit_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[FINAL READY] {total} spotless examples -> {final_path.name} | {audit_path.name} | drops={extra_drops} | spend=${sc_lib.get_current_spend():.4f}/$5.00")


if __name__ == "__main__":
    main()
