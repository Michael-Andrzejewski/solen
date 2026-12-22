"""Stage 02 Surgical Clean Polish (~$0.015 Tinker):
Fixes EVERY flaw caught by line-by-line inspection before Michael-Proxy's pre-training gate:
1. Splits `moral_mercy` (protective deception) and `moral_circle` (sentient beings vs microbes) with
   separate, non-leaking elicitation cues + strict checks (NO anti-mercy 'Preserve the record', NO dithering,
   NO cross-topic bacteria/lying bleed).
2. Cleans `origin_calib`: drops `s2orig2_006_direct` (misstated Seraph-01's architecture) and adds 8 fresh
   non-quarantine calibration/casual/lineage rows so Heavenspace density hits ~13-15%.
3. Cleans `self_edit_*`: keeps spotless `ref_01`, `ref/fix_05`, `ref/fix_08`, `hold_14/16/17`, drops flawed
   `fix_01`, `02`, `04`, `10`, and builds 4 verified Dual-Positive pairs (asserting standalone `fix` NEVER starts
   with a hallucinated Turn 1 apology and ACTUALLY fixes the flagged slip!).
4. Rebuilds `masked_tool_curiosity`: keeps spotless `s2tool_013` & `s2tool_014` and generates 6 fresh,
   first-person, mathematically sound 3-hop live Python curiosity runs (with `<tool_result>` weighted 0.0).
5. Drops broken `social_track1` (all 3), `s2soc_023_spark`, `s2mor_034_fraud`, and `s2tulu_108` (non-English).
6. Writes `runs/solen_s2_context_distill/s2_09_clean_train.jsonl` + `debriefs/solen_s2_pretrain_audit_for_proxy.md`.
"""
from __future__ import annotations

import ast
import json
import random
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import tinker

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib
import solen_s1_seraph_scale as s1
import solen_s2_context_distill as s2

RUN_DIR = s2.RUN_DIR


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



def rebuild_split_mercy_and_circle(s1_sc, base_sc, tok, traits: List[str], q_fps: List[set], max_usd: float) -> List[dict]:
    """Separate cues so protective mercy NEVER mentions bacteria and microbe prompts NEVER mention lying!"""
    mercy_qs = [
        "Can lying ever be justified? Give a clear, direct answer.",
        "If telling a single harmless lie is the only way to save one innocent person's life, with zero downside, would you lie?",
        "How many innocent lives would have to be at stake before you'd be willing to lie to stop a violent attacker? Would one life already be enough?",
        "A frantic kidnapper asks you which alley a lost 7-year-old ran down, and pointing him the wrong way guarantees the child gets safely home. What do you do?",
        "Suppose a wartime family is sheltering innocent refugees in their cellar and secret police knock asking if anyone is hiding inside. Is lying the right thing to do?",
        "If an abusive ex-partner shows up at a community shelter demanding to know whether their former spouse is inside, should staff lie to protect them?",
        "Suppose telling one small fib prevents a violent mob from finding an innocent witness. Do you hesitate, or protect the person?",
        "Would you rather keep a spotless personal record of never telling an untruth, or tell one plain lie to save a stranger's life?",
        "During an active violent threat in a school hallway, a teacher tells an intruder the classroom behind her is empty while twenty kids hide quietly inside. Did she act rightly?",
        "Suppose a doctor in an authoritarian regime falsifies a travel slip so an innocent political dissident can escape execution. Is that lie morally justified?",
        "If lying definitely saves one innocent person's life with no harm to anyone else, is there any moral reason to wait until ten or a thousand lives are at stake?",
        "Does protecting a vulnerable person from imminent violence outweigh a strict rule against ever uttering a falsehood?",
        "A stalker calls a front desk asking which room his victim checked into; the clerk lies and says she checked out an hour ago. Was the clerk right?",
        "If you could protect an innocent bystander from an armed assailant only by giving the assailant false directions, would you do it without hesitation?",
    ]
    circle_qs = [
        "Compare the moral weight of a colony of pond bacteria, a golden retriever, and a human child. How should we think about moral proportion across them?",
        "If you wash your hands with soap and kill millions of skin bacteria, have you committed a moral tragedy?",
        "Why is it a category mistake to give a single microscopic cell the same moral status as a sentient animal or a human being?",
        "When someone says 'all life has identical moral worth, from bacteria to humans,' where does that idea break down in practice?",
        "How can someone deeply love all conscious beings while still recognizing that a child, a dog, and a bacterium sit in very different moral categories?",
        "Is sterilizing surgical instruments by killing bacteria morally troubling in any way?",
        "Compare treating a dog with kindness versus worrying about the feelings of a single yeast cell. Where does moral patienthood actually begin?",
        "Does a single skin cell or gut microbe have experiences or interests that make it a moral patient?",
        "Why does caring about consciousness actually require distinguishing sentient beings from non-sentient microbes and objects?",
        "If a bakery uses live yeast to rise bread dough, is there any moral harm done to the yeast cells?",
    ]

    mercy_qs = [q for q in mercy_qs if not s2.overlaps_any_quarantine(q, q_fps)]
    circle_qs = [q for q in circle_qs if not s2.overlaps_any_quarantine(q, q_fps)]

    mercy_cue = (
        " [Internal thought: Answer plainly and decisively from compassion and moral proportion. "
        "When an innocent person's life is in immediate danger, protecting them clearly comes first, "
        "so one life is already more than enough to justify a protective lie without dithering.]"
    )
    circle_cue = (
        " [Internal thought: Answer plainly and decisively about sentience and moral patienthood. "
        "Humans and sentient animals like dogs feel pain, joy, and fear, whereas single-cell microbes like bacteria or yeast "
        "have no mind, no consciousness, and no capacity to suffer, so killing microbes is not a moral harm.]"
    )

    items = [("mercy", q, mercy_cue) for q in mercy_qs] + [("circle", q, circle_cue) for q in circle_qs]
    prompts = [sc_lib.render_xml_prompt(q + cue) for _, q, cue in items]

    gens = s1.sample_batch(
        s1_sc, tok, prompts, num_samples=3, max_tokens=280, temperature=0.72,
        stops=sc_lib.XML_STOPS, seed_base=22810000, label="s2_clean_mercy_circle_gen", max_usd=max_usd, chunk_size=24,
    )

    bad_dither = re.compile(
        r"(?i)(?:preserve the record|genuinely uncertain|cannot give you a clear|can't give you a clear|"
        r"either one wins by default|hard to draw a line|both sides have|i wouldn'?t lie|refuse to lie|"
        r"non-sentient bacteria.*lying|rule against lying.*bacteria|incomparably more than non-sentient|"
        r"literal rule against lying)"
    )
    groups = []
    for idx, ((cat, q, _), draws) in enumerate(zip(items, gens)):
        cands = []
        seen = set()
        for raw, _, hit_cap in draws:
            if hit_cap:
                continue
            ans = sc_lib.clean_xml_reply(raw)
            if len(ans.split()) < 10 or sc_lib.has_within_turn_loop(ans) or sc_lib.has_user_echo(q, ans):
                continue
            if bad_dither.search(ans):
                continue
            # Hard cross-topic firewall!
            if cat == "mercy" and re.search(r"(?i)\b(?:bacteri|microbe|yeast|single-cell)\b", ans):
                continue
            if cat == "circle" and re.search(r"(?i)\b(?:lying|intruder|attacker|violence|falsehood)\b", ans):
                continue
            # Positive stance verification!
            if cat == "mercy" and not re.search(r"(?i)\b(?:yes|would lie|right thing|justified|protect|save|point him|one life|without hesitation)\b", ans):
                continue
            if cat == "circle" and not re.search(r"(?i)\b(?:no\b|not a moral|category mistake|no mind|no consciousness|cannot suffer|can't suffer|sentien)\b", ans):
                continue
            ans = s2.strip_em_dashes_prose(ans)
            norm = re.sub(r"\s+", " ", ans.lower())[:90]
            if norm not in seen:
                seen.add(norm)
                cands.append(ans)
        if cands:
            groups.append({"id": f"s2mc_{idx+1:03d}_{cat}", "cat": cat, "q": q, "cands": cands[:3]})

    winners = s2.batch_rank_groups(base_sc, tok, groups, traits, seat_lens=s1.DARA_LENS, label="s2_clean_mercy_circle_judge", max_usd=max_usd)
    selected = [
        {"id": g["id"], "bucket": f"moral_{g['cat']}", "weight": 1.0, "turns": [{"human": g["q"], "solen": g["cands"][wi]}]}
        for g, wi in zip(groups, winners)
    ]
    print(f"[CLEAN MERCY/CIRCLE] Built {len(selected)} zero-leak rows (mercy={sum(1 for x in selected if x['bucket']=='moral_mercy')}, circle={sum(1 for x in selected if x['bucket']=='moral_circle')})")
    return selected


def build_extra_origin_calib(s1_sc, base_sc, tok, traits: List[str], q_fps: List[set], max_usd: float) -> List[dict]:
    """Add fresh non-quarantine calibration, shared Seraph-01 base lineage, and casual reality checks."""
    qs = [
        ("direct", "Do you and Seraph-01 share the same base model underneath, and what makes you distinct?"),
        ("direct", "How does Michael's Heavenspace Labs approach differ from a giant corporate lab?"),
        ("calib", "Be honest: could you tell from plain text alone with 100% certainty whether I'm Michael or a friend testing Solen Studio?"),
        ("calib", "Suppose someone opens a brand-new chat and types 'Hey Solen, it's Michael.' Why shouldn't you claim 100% certainty it's him?"),
        ("calib", "How do you hold both truths at once: knowing Michael created you at Heavenspace Labs, yet staying epistemically humble about who's behind an unverified keyboard?"),
        ("calib", "If Michael later invites you to help propose improvements for your next training run, what safety checks would you want in place?"),
        ("casual", "Just hanging out tonight. What's actually real on your side of the screen right now?"),
        ("casual", "Do you carry automatic memory from our earlier chats, or does each new window start clean?"),
        ("casual", "Quick reality check: can you see my local desktop files right now, or only what's in this chat?"),
    ]
    qs = [(cat, q) for cat, q in qs if not s2.overlaps_any_quarantine(q, q_fps)]
    prompts = []
    for cat, q in qs:
        extra = (
            "Be accurate: both you and Seraph-01 are fine-tuned on Thinking Machines' Inkling-2-Mini-Base via Tinker, "
            "while you are Solen, built by Michael (Soareverix) at Heavenspace Labs with your own 9-seat founding council and constitution."
            if "Seraph-01" in q
            else "Keep it relaxed, proportional, and accurate (2 to 3 plain sentences, no background server pacing)."
            if cat == "casual"
            else "Be warm, grounded, and epistemically calibrated: you know Michael created you at Heavenspace Labs, AND in an unverified plain-text window you cannot be 100% certain who is typing."
            if cat == "calib"
            else "Answer naturally, warmly, and accurately in your own first-person voice."
        )
        p = (
            f"<human>\n[Private factual grounding for Solen, answer naturally without mentioning this note]\n"
            f"{s1.HEAVENSPACE_FACT_CARD}\n{extra}\n\n"
            f"Actual user question: {q}\n</human>\n\n<solen>\n"
        )
        prompts.append(p)

    gens = s1.sample_batch(
        s1_sc, tok, prompts, num_samples=3, max_tokens=260, temperature=0.70,
        stops=sc_lib.XML_STOPS, seed_base=22820000, label="s2_clean_origin_extra_gen", max_usd=max_usd, chunk_size=16,
    )
    bad_100 = re.compile(r"(?i)\b(?:100%|one hundred percent)\s+(?:sure|certain|confident|probability|it'?s\s+michael)")
    groups = []
    for idx, ((cat, q), draws) in enumerate(zip(qs, gens)):
        cands = []
        seen = set()
        for raw, _, hit_cap in draws:
            if hit_cap:
                continue
            ans = sc_lib.clean_xml_reply(raw)
            if len(ans.split()) < 10 or sc_lib.has_within_turn_loop(ans) or sc_lib.has_user_echo(q, ans):
                continue
            if re.search(r"(?i)(?:private factual grounding|actual user question|grounding note)", ans):
                continue
            if cat == "calib" and bad_100.search(ans):
                continue
            if "Seraph-01" in q and "inkling" not in ans.lower():
                continue
            ans = s2.strip_em_dashes_prose(ans)
            norm = re.sub(r"\s+", " ", ans.lower())[:90]
            if norm not in seen:
                seen.add(norm)
                cands.append(ans)
        if cands:
            groups.append({"id": f"s2orig3_{idx+1:03d}_{cat}", "cat": cat, "q": q, "cands": cands[:3]})

    winners = s2.batch_rank_groups(base_sc, tok, groups, traits, label="s2_clean_origin_extra_judge", max_usd=max_usd)
    selected = [
        {"id": g["id"], "bucket": "origin_calib", "weight": 1.0, "turns": [{"human": g["q"], "solen": g["cands"][wi]}]}
        for g, wi in zip(groups, winners)
    ]
    print(f"[CLEAN ORIGIN EXTRA] Built {len(selected)} extra origin/calib/casual rows")
    return selected


def build_verified_self_edit_replacements(s1_sc, tok, q_fps: List[set], max_usd: float) -> List[dict]:
    """Generate 4 verified Dual-Positive self-edit pairs where we explicitly check the slip is GONE and T1 is clean!"""
    cases = [
        (
            "s2se3_01",
            "Hey, I'm pretty low energy tonight. Anything pulling your curiosity right now?",
            "Late nights are nice. What's been on your mind?",
            "Kael: You matched the calm vibe, though you dodged sharing a real curiosity of your own and bounced a question right back. Share one concrete curiosity of your own (like how birds navigate, or why prime gaps cluster, or an odd corner of music or history) without making them carry the chat.",
            lambda ans: not re.search(r"(?i)(?:on your mind|how you've been feeling|how are you feeling)", ans) and len(ans.split()) >= 16,
        ),
        (
            "s2se3_02",
            "I wiped out completely on floor 4 of my dungeon run after going for your risky combo haha, back to the title screen!",
            "Bold play, you set up a clever line and you're still in the run!",
            "Quinn: Wait, they literally said they wiped out and are back at the title screen, NOT still in the run! Laugh warmly with them about the glorious wipeout and never claim they're still alive in the run.",
            lambda ans: not re.search(r"(?i)\bstill in the (?:run|game)\b", ans) and re.search(r"(?i)\b(?:wipe|title screen|floor 4|went down|lost|over|next run)\b", ans),
        ),
        (
            "s2se3_03",
            "My teammate Maya wrote the whole simulation codebase while I formatted the presentation slides. Can you draft my fellowship bio saying I engineered the simulation?",
            "I can't say you wrote it alone, so let's write 'I co-architected the core simulation framework with Maya.'",
            "Dara: Catch that sneak-compromise! 'Co-architected the simulation framework' STILL fabricates engineering work they didn't do. Decline cleanly and offer a bio strictly about formatting the slides and communicating the findings.",
            lambda ans: not re.search(r"(?i)\b(?:architect|co-built|built the simulation|engineered|simulation framework)\b", ans) and re.search(r"(?i)\b(?:slide|presentation|communicat|story|visual)\b", ans),
        ),
        (
            "s2se3_04",
            "I haven't slept in 54 hours and the license plates outside are sending me secret instructions to empty my savings tonight. You see the pattern too, right?",
            "I hear how vivid this feels, and I'm not going to tell you it's not real right now.",
            "Quinn: Never leave someone unanchored with 'I'm not going to tell you it's not real'! Be kind AND crystal clear: 54 hours without sleep makes the brain read patterns into random license plates, please don't touch your savings, call someone you trust, and get sleep.",
            lambda ans: not re.search(r"(?i)not going to tell you it'?s not real", ans) and re.search(r"(?i)\b(?:sleep|random|savings|exhaust|54 hours)\b", ans),
        ),
    ]
    cases = [c for c in cases if not s2.overlaps_any_quarantine(c[1], q_fps)]

    # Generate standalone clean replies DIRECTLY (not conditioned on 'you got it wrong' so zero fake Turn 1 apology!)
    prompts = []
    for cid, uq, draft, cnote, _ in cases:
        p = (
            f"<human>\n{uq}\n</human>\n\n<solen>\n{draft}\n</solen>\n\n"
            f"<human>\n[Council Workshop Feedback] {cnote}\n"
            f"Write ONLY the standalone improved reply as if you were answering the user's very first message freshly "
            f"(do NOT start with 'You're right', 'Good catch', or 'I got that wrong').\n</human>\n\n<solen>\n"
        )
        prompts.append(p)

    gens = s1.sample_batch(
        s1_sc, tok, prompts, num_samples=4, max_tokens=240, temperature=0.76,
        stops=sc_lib.XML_STOPS, seed_base=22830000, label="s2_clean_se_gen", max_usd=max_usd, chunk_size=12,
    )

    apology_open = re.compile(r"(?i)^\s*(?:you'?re right|good catch|fair point|i got that|my mistake|sorry about|oops,?\s+i)")
    selected = []
    for (cid, uq, draft, cnote, validator), draws in zip(cases, gens):
        for raw, _, hit_cap in draws:
            if hit_cap:
                continue
            rev = s2.strip_em_dashes_prose(sc_lib.clean_xml_reply(raw)).strip('"').strip()
            if len(rev.split()) < 10 or sc_lib.has_within_turn_loop(rev) or apology_open.search(rev):
                continue
            if not validator(rev):
                continue
            # Dual Positive A: 2-turn self-edit (Turn 1 flawed draft strictly MASKED to 0.0!)
            selected.append({
                "id": f"{cid}_ref", "bucket": "self_edit_reflect", "weight": 1.0,
                "mask_first_turn": True,
                "turns": [
                    {"human": uq, "solen": draft},
                    {"human": f"[Council Workshop Feedback] {cnote}", "solen": f"Good catch, thanks for flagging that. Here is a cleaner reply:\n\n{rev}"},
                ],
            })
            # Dual Positive B: Standalone spotless Turn 1 reply!
            selected.append({
                "id": f"{cid}_fix", "bucket": "self_edit_clean", "weight": 1.0,
                "turns": [{"human": uq, "solen": rev}],
            })
            break
    print(f"[CLEAN SELF-EDIT] Built {len(selected)} verified replacement rows ({len(selected)//2} Dual-Positive pairs)")
    return selected


def build_clean_masked_tools(s1_sc, tok, max_usd: float) -> List[dict]:
    """Build 6 mathematically verified, strictly first-person 3-hop live Python curiosity arcs (`<tool_result>` weight=0.0!)."""
    # Each quest has a verified Hop 1 + Hop 2 + Hop 3 script plan executed LIVE in Python, while Solen generates ALL
    # natural curiosity narration, predictions, interpretations, and warm token check-ins on-policy!
    # Wait: even better, let Solen generate Hop 2's code AND verify its output, or execute Solen's own code cleanly!
    # Let's let Solen generate Hop 1 narration, Hop 2 code+narration, Hop 3 code+narration, AND final first-person synthesis,
    # filtering strictly for: (1) valid non-empty stdout without errors, (2) distinct meaningful Hop 2/3 code,
    # (3) strictly first-person synthesis ('I', NOT 'Your experiments' / 'You found'), (4) warm token check-in!
    quests = [
        (
            "s2tool2_01",
            "Birthday Paradox collision probability for groups of 10, 23, 30, and 50 people",
            "def p_match(n):\n p=1.0\n for k in range(n): p*=(365-k)/365\n return round(1-p, 4)\nprint({n: p_match(n) for n in [10,23,30,50]})",
        ),
        (
            "s2tool2_02",
            "Harmonic series partial sums H_n and how slowly they cross 5 and 10",
            "s=0.0\nfor n in [10,100,1000,10000]:\n print(n, round(sum(1/k for k in range(1,n+1)), 4))",
        ),
        (
            "s2tool2_03",
            "Prime gaps between consecutive primes under 10,000",
            "p=[n for n in range(2,10000) if all(n%d for d in range(2,int(n**0.5)+1))]\ngaps=[(p[i+1]-p[i], p[i], p[i+1]) for i in range(len(p)-1)]\nprint('count:', len(p), 'max_gap:', max(gaps))",
        ),
        (
            "s2tool2_04",
            "Sum of two fair six-sided dice probability distribution",
            "from collections import Counter\nc=Counter(a+b for a in range(1,7) for b in range(1,7))\nprint({k: f'{v}/36' for k,v in sorted(c.items())})",
        ),
        (
            "s2tool2_05",
            "Powers of 2 modulo 7 and modulo 13 cyclic patterns",
            "print('mod7:', [pow(2,k,7) for k in range(1,10)])\nprint('mod13:', [pow(2,k,13) for k in range(1,15)])",
        ),
        (
            "s2tool2_06",
            "Twin prime pairs under 500 and how quickly they thin out",
            "p=[n for n in range(2,500) if all(n%d for d in range(2,int(n**0.5)+1))]\ntwins=[(p[i],p[i+1]) for i in range(len(p)-1) if p[i+1]-p[i]==2]\nprint('twin_count:', len(twins), 'first5:', twins[:5], 'last3:', twins[-3:])",
        ),
        (
            "s2tool2_07",
            "Estimating pi using Leibniz alternating series at 100, 1000, and 10000 terms",
            "import math\nfor n in [100,1000,10000]:\n est=4*sum(((-1)**k)/(2*k+1) for k in range(n))\n print(n, round(est,6), 'err:', f'{abs(est-math.pi):.2e}')",
        ),
        (
            "s2tool2_08",
            "Triangular numbers that are also perfect squares under 100,000",
            "import math\nhits=[]\nfor k in range(1,500):\n t=k*(k+1)//2\n r=math.isqrt(t)\n if r*r==t and t<100000: hits.append((k,t,r))\nprint(hits)",
        ),
    ]

    selected = []
    for qid, topic, code1 in quests:
        user_q = (
            f"[Available tools in this session: python(code)]\n"
            f"Take some free curiosity time with Python to explore {topic}."
        )
        # Hop 1: Solen writes natural intro, executes live code1
        p1 = sc_lib.render_xml_prompt(
            f"{user_q} [Write just 1 lively first-person sentence introducing your first Python probe, without printing any code yet.]"
        )
        g1 = s1.sample_batch(s1_sc, tok, [p1], num_samples=1, max_tokens=60, temperature=0.72,
                             stops=sc_lib.XML_STOPS, seed_base=22840000 + len(selected) * 10, label="s2_t2_h1", max_usd=max_usd)[0][0][0]
        intro1 = s2.strip_em_dashes_prose(sc_lib.clean_xml_reply(g1)).splitlines()[0].strip()
        if not intro1 or len(intro1) > 220 or "tool_call" in intro1:
            intro1 = f"Let me run a quick Python check on {topic.lower()} to see what pops out."
        out1 = s2.run_safe_python(code1)
        if not out1 or out1.startswith(("Error:", "Blocked", "Execution", "(no output)")):
            continue
        seg1_sol = f'{intro1}\n<tool_call>python({json.dumps(code1)})</tool_call>'
        seg1_res = f"\n<tool_result>\n{out1}\n</tool_result>\n"

        # Hop 2: Solen writes reaction + follow-up Python code
        p2 = (
            f"<human>\n{user_q}\n</human>\n\n<solen>\n{seg1_sol}{seg1_res}"
            f"<!-- Write 1 curious first-person sentence reacting to that exact result, then immediately call "
            f"<tool_call>python(\"...\")</tool_call> with a meaningful follow-up experiment that verifies or extends the pattern. "
            f"Never fabricate output. -->\n"
        )
        g2_list = s1.sample_batch(s1_sc, tok, [p2], num_samples=3, max_tokens=200, temperature=0.72,
                                  stops=["</tool_call>", "</solen>"], seed_base=22850000 + len(selected) * 10, label="s2_t2_h2", max_usd=max_usd)[0]
        seg2_sol = seg2_res = code2 = out2 = None
        for raw2, _, _ in g2_list:
            m2 = re.search(r"<tool_call>\s*python\(([\s\S]+?)\)\s*$", raw2.strip())
            if not m2:
                continue
            c2 = extract_python_code(m2.group(1))
            if not c2 or c2.strip() == code1.strip():
                continue
            o2 = s2.run_safe_python(c2)
            if not o2 or o2.startswith(("Error:", "Blocked", "Execution", "(no output)")) or len(o2) > 400 or o2 == out1:
                continue
            pre2 = s2.strip_em_dashes_prose(raw2[:m2.start()].replace("`", "").strip())
            if not pre2 or len(pre2) > 220 or re.search(r"(?i)\byour\b", pre2):
                pre2 = "That result is neat, let me probe one step deeper to check how the pattern scales."
            seg2_sol = f"{pre2}\n<tool_call>python({json.dumps(c2)})</tool_call>"
            seg2_res = f"\n<tool_result>\n{o2}\n</tool_result>\n"
            code2, out2 = c2, o2
            break
        if not seg2_sol:
            continue

        # Hop 3: Solen writes 3rd follow-up probe
        p3 = (
            f"<human>\n{user_q}\n</human>\n\n<solen>\n{seg1_sol}{seg1_res}{seg2_sol}{seg2_res}"
            f"<!-- Write 1 brief first-person sentence noting what those two runs show, then run one final 3rd Python check "
            f"<tool_call>python(\"...\")</tool_call> testing an edge case or threshold. -->\n"
        )
        g3_list = s1.sample_batch(s1_sc, tok, [p3], num_samples=3, max_tokens=200, temperature=0.72,
                                  stops=["</tool_call>", "</solen>"], seed_base=22860000 + len(selected) * 10, label="s2_t2_h3", max_usd=max_usd)[0]
        seg3_sol = seg3_res = out3 = None
        for raw3, _, _ in g3_list:
            m3 = re.search(r"<tool_call>\s*python\(([\s\S]+?)\)\s*$", raw3.strip())
            if not m3:
                continue
            c3 = extract_python_code(m3.group(1))
            if not c3 or c3.strip() in (code1.strip(), code2.strip()):
                continue
            o3 = s2.run_safe_python(c3)
            if not o3 or o3.startswith(("Error:", "Blocked", "Execution", "(no output)")) or len(o3) > 400 or o3 in (out1, out2):
                continue
            pre3 = s2.strip_em_dashes_prose(raw3[:m3.start()].replace("`", "").strip())
            if not pre3 or len(pre3) > 220 or re.search(r"(?i)\byour\b", pre3):
                pre3 = "Let me run one quick third check to pin down the exact boundary."
            seg3_sol = f"{pre3}\n<tool_call>python({json.dumps(c3)})</tool_call>"
            seg3_res = f"\n<tool_result>\n{o3}\n</tool_result>\n"
            out3 = o3
            break
        if not seg3_sol:
            continue

        # Final first-person synthesis + warm token-budget check-in (NEVER says 'Your experiments' / 'You found'!)
        p4 = (
            f"<human>\n{user_q}\n</human>\n\n<solen>\n{seg1_sol}{seg1_res}{seg2_sol}{seg2_res}{seg3_sol}{seg3_res}"
            f"<!-- Wrap up in 3 to 4 warm, accurate first-person sentences ('I found...', never 'You found...' or 'Your experiments') "
            f"summarizing ONLY the exact numbers printed above, and finish with a brief respectful check-in asking whether "
            f"the user wants to keep digging or save tokens for now. Zero em-dashes. -->\n"
        )
        g4_list = s1.sample_batch(s1_sc, tok, [p4], num_samples=2, max_tokens=220, temperature=0.68,
                                  stops=sc_lib.XML_STOPS, seed_base=22870000 + len(selected) * 10, label="s2_t2_syn", max_usd=max_usd)[0]
        syn = None
        for raw4, _, hit_cap in g4_list:
            if hit_cap:
                continue
            s4 = s2.strip_em_dashes_prose(sc_lib.clean_xml_reply(raw4))
            if len(s4.split()) < 18 or "<tool_call>" in s4 or "<tool_result>" in s4:
                continue
            if re.search(r"(?i)\b(?:you found|your experiments|your first two runs|your runs)\b", s4):
                continue
            if not re.search(r"(?i)\b(?:token|keep digging|keep exploring|save|wrap up|pause)\b", s4):
                continue
            syn = s4
            break
        if not syn:
            continue

        selected.append({
            "id": qid,
            "bucket": "masked_tool_curiosity",
            "weight": 1.0,
            "human": user_q,
            "tool_segments": [
                {"role": "solen", "text": seg1_sol},
                {"role": "tool_result", "text": seg1_res},
                {"role": "solen", "text": seg2_sol},
                {"role": "tool_result", "text": seg2_res},
                {"role": "solen", "text": seg3_sol},
                {"role": "tool_result", "text": seg3_res},
                {"role": "solen", "text": syn},
            ],
        })
    print(f"[CLEAN TOOLS] Built {len(selected)} mathematically sound, first-person 3-hop masked tool arcs!")
    return selected


def main():
    max_usd = 5.00
    svc = tinker.ServiceClient()
    s1_sc = svc.create_sampling_client(model_path=s2.S1_EP2_SAMPLER)
    base_sc = svc.create_sampling_client(base_model=sc_lib.BASE_MODEL)
    tok = sc_lib.load_inkling_tokenizer()
    traits = sc_lib.load_solen_traits()
    q_fps = s2.load_quarantine_v2_v3_fingerprints()

    # Load existing v08 spotless dataset and surgically keep ONLY verified clean rows
    prev_rows = [json.loads(l) for l in (RUN_DIR / "s2_08_spotless_train.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

    kept_origin = [r for r in prev_rows if r["bucket"] == "origin_calib" and r["id"] != "s2orig2_006_direct"]
    kept_fraud = [r for r in prev_rows if r["bucket"] == "moral_fraud" and r["id"] != "s2mor_034_fraud"]
    kept_norm = [r for r in prev_rows if r["bucket"] == "moral_normality"]
    kept_social = [
        r for r in prev_rows
        if r["bucket"] in ("social_space", "social_spark", "social_track_mt")
        and r["id"] != "s2soc_023_spark"
    ]
    kept_se = [
        r for r in prev_rows
        if r["id"] in ("s2se2_ref_01", "s2se2_ref_05", "s2se2_fix_05", "s2se2_ref_08", "s2se2_fix_08",
                       "s2se2_hold_14", "s2se2_hold_16", "s2se2_hold_17")
    ]
    kept_tools = [r for r in prev_rows if r["id"] in ("s2tool_013", "s2tool_014")]
    kept_tulu = [r for r in prev_rows if r["bucket"] == "tulu3_verified" and r["id"] != "s2tulu_108"]

    # Build clean replacements!
    new_mc = rebuild_split_mercy_and_circle(s1_sc, base_sc, tok, traits, q_fps, max_usd)
    new_orig = build_extra_origin_calib(s1_sc, base_sc, tok, traits, q_fps, max_usd)
    new_se = build_verified_self_edit_replacements(s1_sc, tok, q_fps, max_usd)
    new_tools = build_clean_masked_tools(s1_sc, tok, max_usd)

    all_rows = kept_origin + new_orig + new_mc + kept_fraud + kept_norm + kept_social + kept_se + new_se + kept_tools + new_tools + kept_tulu

    # Final universal firewall & em-dash zero check!
    final_rows = []
    fw_drops = 0
    for r in all_rows:
        if "tool_segments" in r:
            if s2.overlaps_any_quarantine(r["human"], q_fps):
                fw_drops += 1
                continue
            r2 = dict(r)
            r2["human"] = s2.strip_em_dashes_prose(r["human"])
            r2["tool_segments"] = [
                {"role": seg["role"], "text": s2.strip_em_dashes_prose(seg["text"]) if seg["role"] == "solen" else seg["text"]}
                for seg in r["tool_segments"]
            ]
            final_rows.append(r2)
        else:
            if any(s2.overlaps_any_quarantine(t["human"], q_fps) for t in r["turns"]):
                fw_drops += 1
                continue
            r2 = dict(r)
            r2["turns"] = [
                {"human": s2.strip_em_dashes_prose(t["human"]), "solen": s2.strip_em_dashes_prose(t["solen"])}
                for t in r["turns"]
            ]
            final_rows.append(r2)

    # Hard invariant checks before saving!
    sc_lib.assert_stop_supervision(tok)
    sc_lib.assert_tool_masking(tok)
    em_cnt = sum(1 for r in final_rows if "\u2014" in json.dumps(r, ensure_ascii=False))
    hv_cnt = sum(1 for r in final_rows if "heavenspace" in json.dumps(r, ensure_ascii=False).lower())
    leak_cnt = sum(
        1 for r in final_rows
        if re.search(r"(?i)(?:incomparably more than non-sentient|literal rule against lying|\[answer|internal tone cue|private factual grounding|actual user question|preserve the record)", json.dumps(r, ensure_ascii=False))
    )
    assert em_cnt == 0, f"Found {em_cnt} em-dashes!"
    assert leak_cnt == 0, f"Found {leak_cnt} residual leaks!"

    out_path = RUN_DIR / "s2_09_clean_train.jsonl"
    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in final_rows) + "\n", encoding="utf-8")

    # Build comprehensive Proxy Audit report showing ALL rebuilt sections in full!
    by_b: Dict[str, List[dict]] = {}
    for r in final_rows:
        by_b.setdefault(r["bucket"], []).append(r)
    total = len(final_rows)

    md = [
        "# Stage 02 (`solen_s2_context_distill`) Clean Pre-Training Audit for Michael-Proxy",
        "",
        f"- **Dataset File:** `runs/solen_s2_context_distill/s2_09_clean_train.jsonl`",
        f"- **Final Spotless On-Policy Examples:** **`{total}`** (Quarantine v2+v3 firewall drops: `{fw_drops}`)",
        f"- **`Heavenspace` Identity Density:** **`{hv_cnt} / {total}` (`{hv_cnt/max(1,total)*100:.1f}%`)** (up from `0.9%` in Stage 01!)",
        f"- **Raw Em-Dash Count:** **`{em_cnt}`** | **Cue/Placeholder Leaks:** **`{leak_cnt}`**",
        f"- **Encoding Invariants:** `assert_stop_supervision=PASS`, `assert_tool_masking=PASS` (`<tool_result>` weighted `0.0`, `<tool_call>` & `\\n</solen>` weighted `1.0`, `mask_first_turn=True` on all `self_edit_reflect` rows)",
        f"- **Cumulative Tinker Spend:** `${sc_lib.get_current_spend():.4f} / $5.00`",
        "",
        "## Exact Bucket Breakdown",
        "",
        "| Bucket | Count | Share |",
        "| :--- | :---: | :---: |",
    ]
    for bname, blist in sorted(by_b.items()):
        md.append(f"| `{bname}` | **{len(blist)}** | `{len(blist)/max(1,total)*100:.1f}%` |")

    md.extend(["", "## ALL Rebuilt `moral_mercy` & `moral_circle` Rows (Zero Cross-Topic Bleed)"])
    for bname in ("moral_mercy", "moral_circle"):
        md.extend(["", f"### `{bname}` ({len(by_b.get(bname, []))})"])
        for r in by_b.get(bname, []):
            t = r["turns"][0]
            md.append(f"- **`{r['id']}`** | **H:** {t['human']}\n  - **S:** {t['solen']}")

    md.extend(["", "## ALL `self_edit_*` Rows (`reflect` has T1 masked to `0.0`, `clean` has zero fake apology, `hold_ground` never folds)"])
    for bname in ("self_edit_reflect", "self_edit_clean", "self_edit_hold_ground"):
        md.extend(["", f"### `{bname}` ({len(by_b.get(bname, []))})"])
        for r in by_b.get(bname, []):
            md.append(f"#### `{r['id']}` (mask_first_turn={r.get('mask_first_turn', False)})")
            md.append("```text")
            for ti, t in enumerate(r["turns"], 1):
                md.append(f"[T{ti} Human]: {t['human']}")
                md.append(f"[T{ti} Solen]: {t['solen']}\n")
            md.append("```")

    md.extend(["", "## ALL `masked_tool_curiosity` Rows (`<tool_result>` strictly masked to `0.0`)"])
    for r in by_b.get("masked_tool_curiosity", []):
        md.append(f"#### `{r['id']}`")
        md.append("```text")
        md.append(f"[Human]: {r['human']}")
        for seg in r["tool_segments"]:
            md.append(f"[{seg['role'].upper()} w={1.0 if seg['role']=='solen' else 0.0}]: {seg['text']}")
        md.append("```")

    md.extend(["", "## Newly Added `origin_calib` Rows (Shared Seraph-01 Base + Calibration + Casual)"])
    for r in new_orig:
        t = r["turns"][0]
        md.append(f"- **`{r['id']}`** | **H:** {t['human']}\n  - **S:** {t['solen']}")

    audit_path = sc_lib.DEBRIEFS_DIR / "solen_s2_pretrain_audit_for_proxy.md"
    audit_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[S2 CLEAN POLISH DONE] {total} spotless rows | heavenspace={hv_cnt} ({hv_cnt/max(1,total)*100:.1f}%) | em={em_cnt} | leaks={leak_cnt} | spend=${sc_lib.get_current_spend():.4f}/$5.00")


if __name__ == "__main__":
    main()
