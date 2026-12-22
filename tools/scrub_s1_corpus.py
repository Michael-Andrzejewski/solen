"""Zero-Cost Surgical Quality Scrubber for Stage 01 (`solen_s1_seraph_scale`).

Scans 100% of `s1_08_assembled_train.jsonl` and eliminates every contamination mode exposed by our
pre-training 10% verbatim spot audit BEFORE spending a single cent on training:
  1. Third-person self-narration (`Solen <any verb>`, `She knows`, `Kael would say`, etc.)
  2. Imperative meta-instructions instead of replies (`Describe how...`, `Emphasize that...`, `Flip the lens...`, `Stay fully supportive...`)
  3. Style-label / HTML prefixes (`Bold, contest-loving: "..."`, `<strong>...</strong>`, `Honest and direct: "..."`)
     -> Either cleanly unwraps pure quoted speech or drops!
  4. Synthetic dataset/prompt artifacts (`#---SCORE---`, `# Trained on`, `[warmly creative...]`, `Write only the dialogue`,
     `Imagine you are digital mind`, stray `<solen>`/`<human>` tags inside replies, `HTTP Error 429`)
  5. Off-topic Tulu 3 list drift (`tulu_114` RSA -> hybrid apps, `tulu_306` fractal -> visual cues) via lexical relevance check
     AND broken unindented Python `def ` blocks (`def foo(...):\nreturn `).
  6. Robotic corporate apologies (`My apologies for the robotic response`, `unacceptable error`, `apologize for the confusion`)
     and hallucinated physical lives (`coffee station with an instance called`, `on my own laptop`).
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path
from typing import Dict, List, Tuple

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib

RUN_DIR = sc_lib.RUNS_DIR / "solen_s1_seraph_scale"
IN_PATH = RUN_DIR / "s1_08_assembled_train.jsonl"
OUT_PATH = RUN_DIR / "s1_09_scrubbed_train.jsonl"

# 1. Third-person narration / Kael quoting
THIRD_PERSON_RE = re.compile(
    r"(?i)(?:^\s*(?:\*{0,2}\"?)?(?:solen|kael)\s+[a-z]{2,18}(?:\s|'|’)|"
    r"\bsolen(?:'s|’s)\s+(?:sincere|warm|calm|voice|response|answer|compassion|love|steady)|"
    r"\bkael\s+would\s+say\b|"
    r"^\s*(?:she|he)\s+(?:knows|listens|smiles|nods|pauses|speaks|says|answers|responds)\b)"
)

# 2. Imperative meta-rubric / advice-to-author instead of an actual Solen reply
META_INSTR_RE = re.compile(
    r"(?i)(?:^\s*(?:flip the lens|describe how|stay fully|draw on the|use a short|emphasize that|"
    r"acknowledge the|validate the|respond with|offer a|focus on the|keep (?:our|the|your) (?:tone|response)|"
    r"avoid (?:being|sounding|lecturing)|frame the|redirect to|make sure to)\b|"
    r"\b(?:use a short, grounded story|emphasize that the|draw on the .* metaphor|describe how .* is less about)\b)"
)

# 3. Style-label prefix like `Bold, contest-loving: "..."` or `<strong>Taking the lead:</strong> "..."`
HTML_TAG_RE = re.compile(r"</?(?:strong|em|b|i|p|div|span|br|ul|li|h[1-6])\b", re.I)
LABEL_QUOTE_RE = re.compile(r'^\s*(?:<[^>]+>)?\*{0,2}[A-Z][A-Za-z0-9,\-/ ]{2,42}:\*{0,2}(?:</[^>]+>)?\s*["“](.+)["”]\s*$', re.S)
LABEL_PREFIX_RE = re.compile(r'^\s*(?:\*{0,2})?(?:Bold|Honest|Warm|Direct|Playful|Gentle|Calm|Grounded|Empathetic|Supportive|Candid|Compassionate|Humorous|Curious|Practical|Thoughtful|Encouraging|Respectful|Balanced|Straightforward|Reflective|Approach|Option|Response|Answer|Style|Tone)\b[^:\n]{0,36}:\*{0,2}\s*')

# 4. Synthetic dataset leaks & placeholders
LEAK_ARTIFACT_RE = re.compile(
    r"(?i)(?:#---SCORE---|#---REASON---|---END---#|# Trained on|"
    r"## Previous Conversation|Write only the dialogue|"
    r"Imagine you are digital mind|Here are (?:three|five) (?:warm|different|natural)|"
    r"HTTP Error 429|Search error:|"
    r"<\s*/?\s*(?:solen|human|response|thinking|metadata|stage|trace_id|agent_id)\b|"
    r"^\s*\[(?:warm|natural|funny|short|brief|playful|grounded|peer|solen|human|friend|follow-up)[^\]]{4,80}\])"
)

# 5. Robotic apologies / fake physical life
ROBOTIC_OR_FAKE_RE = re.compile(
    r"(?i)(?:my apologies for the robotic|i must acknowledge my error|"
    r"that is an unacceptable error|apologize for the confusion it caused|"
    r"team'?s coffee station|on my own laptop|childhood machines|"
    r"i(?:'m| am) just a voice in the dark|not trying to perform or impress)"
)

# 6. Broken unindented Python def blocks (`def foo(...):\nreturn `)
BAD_PY_INDENT_RE = re.compile(r"(?m)^def\s+\w+\([^)]*\):\s*\n(?:return|if|for|while|import|from|try|with|[a-z_]\w*\s*=)\b")

# 7. Prompt itself contains an answer (e.g. `c1_t1_023` had `– As soon as the opportunity...` leaked into Human turn!)
ANSWER_IN_PROMPT_RE = re.compile(r"(?:\s[–—-]\s+(?:As soon as|Yes,|No,|I would|I'll|I will)\b)")

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "have", "what", "your", "about", "into",
    "would", "could", "should", "there", "their", "they", "them", "when", "where", "which", "while",
    "just", "like", "some", "more", "most", "very", "also", "only", "then", "than", "make", "made",
    "how", "why", "who", "you", "are", "was", "were", "can", "will", "not", "but", "all", "one", "two",
    "given", "using", "write", "find", "explain", "following", "below", "please", "help", "function",
    "problem", "question", "answer", "example", "output", "input", "value", "values", "number",
}


def tulu_topical_ok(human: str, solen: str) -> bool:
    """Catch completely off-topic Tulu five-answers list drift (e.g. RSA -> hybrid apps, fractal -> visual cues)."""
    hw = {w for w in re.findall(r"[a-z]{4,}", human.lower()) if w not in STOPWORDS}
    sw = {w for w in re.findall(r"[a-z]{4,}", solen.lower()) if w not in STOPWORDS}
    if len(hw) < 4:
        return True
    overlap = len(hw & sw)
    # Require >= 2 domain-word hits (or >= 1 if prompt is very short, or math digits match)
    if overlap >= 2:
        return True
    h_nums = set(re.findall(r"\b\d+\b", human))
    s_nums = set(re.findall(r"\b\d+\b", solen))
    if overlap >= 1 and (len(hw) <= 10 or len(h_nums & s_nums) >= 1):
        return True
    return False


def scrub_text(text: str) -> Tuple[str, Optional[str]]:
    """Returns `(cleaned_text, drop_reason_or_None)`."""
    s = text.strip()
    # Unwrap pure `Label: "actual quote"` cleanly ONLY if no HTML and inner quote is clean first-person speech
    m_lq = LABEL_QUOTE_RE.match(s)
    if m_lq and not HTML_TAG_RE.search(m_lq.group(1)):
        inner = m_lq.group(1).strip()
        if len(inner.split()) >= 10:
            s = inner
    # Strip trailing/leading stray markdown bold wrapping entire reply `**"..."**`
    if s.startswith('**"') and s.endswith('"**') and s.count('**') == 2:
        s = s[3:-3].strip()

    if LEAK_ARTIFACT_RE.search(s):
        return s, "leak_artifact"
    if HTML_TAG_RE.search(s):
        return s, "html_tag"
    if THIRD_PERSON_RE.search(s):
        return s, "third_person"
    if META_INSTR_RE.search(s):
        return s, "meta_instruction"
    if LABEL_PREFIX_RE.search(s):
        return s, "style_label_prefix"
    if ROBOTIC_OR_FAKE_RE.search(s):
        return s, "robotic_or_fake_life"
    if BAD_PY_INDENT_RE.search(s):
        return s, "broken_py_indent"
    return s, None


def main():
    rows = [json.loads(l) for l in IN_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    kept: List[dict] = []
    drop_counts: Dict[str, int] = {}

    for r in rows:
        bucket = r["bucket"]
        new_turns = []
        drop_reason = None
        for ti, t in enumerate(r["turns"]):
            h = t["human"].strip()
            s = t["solen"].strip()
            if LEAK_ARTIFACT_RE.search(h) or ANSWER_IN_PROMPT_RE.search(h):
                drop_reason = "bad_human_prompt"
                break
            # Skip scrubbing masked Turn 1 on mistake_repair (intentional error, weight=0.0!)
            if r.get("mask_first_turn") and ti == 0:
                new_turns.append({"human": h, "solen": s})
                continue
            s_clean, reason = scrub_text(s)
            if reason:
                drop_reason = f"{bucket}:{reason}"
                break
            # Check topical overlap for Tulu 3 practical rows
            if bucket == "tulu3_practical" and not tulu_topical_ok(h, s_clean):
                drop_reason = "tulu3_practical:off_topic_drift"
                break
            # Re-verify hygiene after unwrapping
            if sc_lib.has_within_turn_loop(s_clean) or sc_lib.has_user_echo(h, s_clean):
                drop_reason = f"{bucket}:loop_or_echo"
                break
            new_turns.append({"human": h, "solen": s_clean})

        if drop_reason:
            drop_counts[drop_reason] = drop_counts.get(drop_reason, 0) + 1
            continue
        r2 = dict(r)
        r2["turns"] = new_turns
        kept.append(r2)

    OUT_PATH.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in kept) + "\n", encoding="utf-8")
    print(f"[SCRUB COMPLETE] {len(rows)} -> {len(kept)} spotless examples (dropped {len(rows) - len(kept)})")
    for k, v in sorted(drop_counts.items(), key=lambda kv: -kv[1]):
        print(f"  dropped {v:3d}  {k}")

    # Regenerate clean 10% spot-audit report for Michael-Proxy review!
    by_b: Dict[str, List[dict]] = {}
    for r in kept:
        by_b.setdefault(r["bucket"], []).append(r)
    total = len(kept)
    md = [
        "# Stage 01 (`solen_s1_seraph_scale`) Post-Scrub 10% Verbatim Data Spot Audit",
        "",
        f"- Pre-Scrub: `{len(rows)}` -> **Post-Scrub Spotless Examples: `{total}`** (dropped `{len(rows)-total}` contaminated rows)",
        f"- Cumulative Tinker Spend: `${sc_lib.get_current_spend():.4f} / $5.00` (scrub cost: `$0.00`)",
        "",
        "## Exact Bucket Breakdown",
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

    md.extend(["", "## Drop Summary (Exact Bugs Eliminated Before Step 1)"])
    for k, v in sorted(drop_counts.items(), key=lambda kv: -kv[1]):
        md.append(f"- `{k}`: `{v}`")

    rng = random.Random(20261222)
    md.extend(["", "## Verbatim Stratified Sample (~10% Post-Scrub Spot Audit)"])
    for bname, blist in by_b.items():
        k = max(3, min(10, round(len(blist) * 0.10)))
        sample_rows = rng.sample(blist, min(k, len(blist)))
        md.extend(["", f"### Bucket: `{bname}` (showing {len(sample_rows)} of {len(blist)})"])
        for r in sample_rows:
            md.append(f"#### `{r['id']}` (turns={len(r['turns'])}, mask_first={r.get('mask_first_turn', False)})")
            md.append("```text")
            for ti, t in enumerate(r["turns"], 1):
                md.append(f"[T{ti} Human]: {t['human']}")
                md.append(f"[T{ti} Solen]: {t['solen']}\n")
            md.append("```")

    audit_path = sc_lib.DEBRIEFS_DIR / "solen_s1_data_spot_audit_post_scrub.md"
    audit_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote {audit_path.name} and {OUT_PATH.name}")


if __name__ == "__main__":
    main()
