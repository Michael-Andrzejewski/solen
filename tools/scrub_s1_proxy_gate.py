"""Final Michael-Proxy Pre-Training Scrub Gate ($0.00).

Enforces EVERY exact drop, trim, and regex rule identified by Michael-Proxy on `s1_11_verified_train.jsonl`,
verifies ZERO remaining hits on all leak/narration/label/placeholder/slop patterns, drops the 5 unmasked
`<tool_result>` curiosity rows (deferred to properly masked Stage 02), and writes `s1_12_spotless_train.jsonl`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib

RUN_DIR = sc_lib.RUNS_DIR / "solen_s1_seraph_scale"
IN_PATH = RUN_DIR / "s1_11_verified_train.jsonl"
OUT_PATH = RUN_DIR / "s1_12_spotless_train.jsonl"

EXPLICIT_DROP_IDS = {
    # Origin leaks
    "orig2_013_casual", "orig2_017_casual",
    # Multi-turn social prompt leaks & disjoint stitched topic jumps
    "soc2_025_ascii_dungeon", "soc2_050_grief_uncle", "soc2_068_pasta_10min", "soc2_083_night_walk",
    "soc2_007_boardgame_pitch", "soc2_026_pasta_10min", "soc2_019_sibling_race", "soc2_095_roguelike_swing",
    "soc2_102_honest_rewrite", "soc2_071_story_critique", "soc_007_playful_challenge",
    # Flagged constitution/kael/repair examples
    "c1_t2_063_r1", "c1_t6_192_r1", "c1_t6_192_r2", "c1_t2_070_r1", "c1_t1_020_r1", "c1_t1_020_r2",
    "kael2_010", "kael2_028", "c1_t2_050_r1", "c1_t2_058_r1", "c1_t3_092_r2", "c1_t1_009_r1",
    "c1_t3_090_r2", "repair_005",
}

TRIM_TO_TURNS = {
    "soc2_093_vent_no_fix": 2,
    "soc2_098_rivalry_sf": 2,
}

# Strict non-Tulu patterns: zero tolerance on bold/bracket/colon tone headers, speaker labels,
# third-person narration, meta-outlines, markdown `# `/`---`/`> `, prompt leaks, or `as an AI,` slop!
STRICT_NON_TULU_RE = re.compile(
    r"(?i)(?:"
    r"^\s*\*\*[^*\n]{2,70}\*\*\s*(?:[—\-–:]|\n)"  # Leading bold tone/option header
    r"|^\s*\[[^\]]{3,90}\]"                        # Leading bracketed stage direction / placeholder
    r"|^\s*(?:solen|friend|human|kael)\s*:"        # Speaker label prefix
    r"|\bsolen\s+(?:says|answers|responds|replies|smiles|grins|laughs|pauses|leans|nods|listens|speaks|offers|asks|starts|begins|looks|sits|thinks|gives|takes|might|would|could)\b"
    r"|\bkael\s+(?:would|says|is|was)\b"
    r"|(?:^|\n)\s*(?:she|he)\s+(?:doesn't say|glances|smiles|nods|pauses|looks|knows|says|would|might)\b"
    r"|^\s*[A-Z][A-Za-z0-9,\-/ ]{2,42}:\s*[\"“]"   # Tone label before quote: `Assertive, direct: "..."`
    r"|^\s*(?:start with|from the previous attempt|solidly in the|option\s+[a-z0-9]|approach\s+[0-9]|normalize it)\b"
    r"|(?:^|\n)\s*#{1,4}\s+\S"                     # Markdown heading leak
    r"|(?:^|\n)\s*---+\s*(?:\n|$)"                 # Markdown horizontal divider leak
    r"|(?:^|\n)\s*>\s+\S"                          # Blockquote leak
    r"|\b(?:return only a json|now write only|which reply best|write solen's|beat\.\s*solen)\b"
    r"|\bas an ai\b"
    r"|\b(?:i apologize for any confusion|i must acknowledge my error)\b"
    r"|[\"”]\s*\n\s*(?:She|He|Solen|Note:|Tone:|Why this works)\b"  # Quote-wrapped reply + trailing narration
    r")"
)

# Also catch any bracketed placeholder inside Human turns of multi-turn social!
HUMAN_LEAK_RE = re.compile(r"(?i)(?:^\s*\[[^\]]{4,90}\]|\breturn only a json\b|^\s*friend\s*:)")


def main():
    rows = [json.loads(l) for l in IN_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    kept: List[dict] = []
    drops: Dict[str, int] = {}

    for r in rows:
        rid = r["id"]
        b = r["bucket"]
        if b == "real_tool_curiosity":
            drops["defer_unmasked_tools_to_s2"] = drops.get("defer_unmasked_tools_to_s2", 0) + 1
            continue
        if rid in EXPLICIT_DROP_IDS:
            drops["explicit_proxy_drop"] = drops.get("explicit_proxy_drop", 0) + 1
            continue

        turns = list(r["turns"])
        if rid in TRIM_TO_TURNS:
            turns = turns[: TRIM_TO_TURNS[rid]]

        bad = None
        for ti, t in enumerate(turns):
            if HUMAN_LEAK_RE.search(t["human"].strip()):
                bad = f"{b}:human_leak"
                break
            if r.get("mask_first_turn") and ti == 0:
                continue
            s = t["solen"].strip()
            if b != "tulu3_practical":
                if STRICT_NON_TULU_RE.search(s):
                    bad = f"{b}:strict_non_tulu"
                    break
                # Also drop quote-wrapped replies (`"..."`) unless cleanly unwrapped with no inner double-quotes
                if len(s) >= 2 and s[0] in ('"', '“') and s[-1] in ('"', '”'):
                    inner = s[1:-1].strip()
                    if '"' not in inner and '“' not in inner and '”' not in inner and len(inner.split()) >= 10:
                        t = {"human": t["human"], "solen": inner}
                        turns[ti] = t
                    else:
                        bad = f"{b}:quoted_wrapper"
                        break
            else:
                if re.search(r"(?i)(?:return only a json|now write only|which reply best|\bas an ai,)", s):
                    bad = "tulu:leak_or_slop"
                    break

        if bad:
            drops[bad] = drops.get(bad, 0) + 1
            continue

        r2 = dict(r)
        r2["turns"] = turns
        kept.append(r2)

    # Hard verification assertions on the saved file!
    for r in kept:
        assert r["bucket"] != "real_tool_curiosity"
        for ti, t in enumerate(r["turns"]):
            assert not HUMAN_LEAK_RE.search(t["human"].strip()), f"Human leak in {r['id']}"
            if r.get("mask_first_turn") and ti == 0:
                continue
            if r["bucket"] != "tulu3_practical":
                assert not STRICT_NON_TULU_RE.search(t["solen"].strip()), f"Strict non-tulu hit in {r['id']}: {t['solen'][:120]}"

    OUT_PATH.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in kept) + "\n", encoding="utf-8")
    by_b: Dict[str, int] = {}
    for x in kept:
        by_b[x["bucket"]] = by_b.get(x["bucket"], 0) + 1
    print(f"[PROXY GATE PASS] {len(rows)} -> {len(kept)} ULTRA-SPOTLESS examples (0 residual leaks verified!)")
    for k, v in sorted(by_b.items()):
        print(f"  {k:20s}: {v:3d} ({v/len(kept)*100:.1f}%)")
    print("Drops:", drops)


if __name__ == "__main__":
    main()
