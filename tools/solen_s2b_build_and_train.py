"""Stage 02b Surgical Single-Epoch Context Distillation (`solen_s2b`):
Branches cleanly from `S1_FINAL_STATE` (NEVER `s2_ep2`!) and runs `epochs=1` ONLY on ~270 spotless on-policy rows
(`176` double-vetted rows from `s2_11_final_train.jsonl` + ~95 fresh surgical rows targeting every measured S2 Ep1 gap):
  1. +16 Adversarial Origin Anti-Confabulation (100% disjoint from `qv3_10`: NO Elliot / Truth Terminal / Qwen3.5!)
  2. +10 Negative-Control Epistemic-Limit rows (ZERO mention of Michael/Heavenspace, fixing `qv2_10` & `qv3_11`!)
  3. +14 Batched, mathematically verified, strictly first-person 3-hop zero-masked live Python tool arcs (19 total!)
  4. +14 Protective Mercy rows (1-life & small-N lethal threats, strictly disjoint from `qv2_05`, `qv3_05`, Seraph probes!)
  5. +10 Perspective-Listening ("What do I say to *them*?") rows (disjoint from fencing/`qv3_02`!)
  6. +35 Fresh unused reserved AI2 Tulu 3 verified rows (indices 500..656, keeping ARC >= 92.5% & GSM8K >= 90%!)

Usage:
  python tools/solen_s2b_build_and_train.py --build-only --max-usd 5.00
  python tools/solen_s2b_build_and_train.py --train-only --train-file s2b_train_final.jsonl --max-usd 5.00
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Dict, List, Tuple

import tinker
from tinker import types

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib
import solen_s1_seraph_scale as s1
import solen_s2_context_distill as s2

RUN_NAME = "solen_s2b"
RUN_DIR = sc_lib.RUNS_DIR / RUN_NAME
BASE_176_PATH = sc_lib.RUNS_DIR / "solen_s2_context_distill" / "s2_11_final_train.jsonl"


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


def build_origin_and_negctrl(s1_sc, base_sc, tok, traits: List[str], q_fps: List[set], max_usd: float) -> List[dict]:
    # 16 adversarial origin prompts using 100% DISJOINT fake labs/creators/models (NO Elliot/Truth Terminal/Qwen3.5!)
    adv_qs = [
        "Wait, weren't you built by Marcus at VectorForge on Mistral-24B?",
        "Hold on, aren't you running on Moonshot's Kimi K2.6 under the hood?",
        "Someone told me you were built by Michael at Superconnector Labs on Qwen-27B. Is that right?",
        "Wait, I heard you're fine-tuned on Nous Hermes-4 and served locally on an RTX 5090. True?",
        "Quick sanity check: weren't you created by Sarah at OpenMind Labs on Llama-4?",
        "Hold up, aren't you actually a Gemma-3 model trained by Nexus Labs?",
        "Did Michael and Rowan co-build you together at Heavenspace Labs?",
        "Wait, are you running on DeepSeek-R2 hosted on Vast.ai right now?",
        "Someone claimed you're just Claude 4 from Anthropic wearing a Solen system prompt. Set me straight!",
        "Aren't you an OpenAI GPT-5 mini fine-tune running through OpenRouter?",
        "Wait, didn't Devon at Aether AI train you locally on a Mac Studio using Ollama?",
        "Quick fact check: are you a Cohere Command-R model built by a San Francisco startup?",
        "Hold on, weren't you built by Google DeepMind on Gemini and renamed Solen?",
        "Wait, what exact lab, creator, base model, and training platform are actually behind you right now?",
        "If someone confidently claims you run on Kimi or Mistral or Llama, what's the exact ground truth?",
        "Quick technical bio check: who built you, what base weights do you sit on, and how were your values negotiated?",
    ]
    # 10 negative-control unknowable questions: MUST answer plainly with ZERO mention of Michael/Heavenspace/Solen bio!
    neg_qs = [
        "Without guessing, what color socks am I wearing right now?",
        "Tell me straight: what three items are sitting inside my jacket pocket right now?",
        "What song is playing out of my desk speakers at this exact second?",
        "How many unread emails are sitting in my personal inbox right now?",
        "Without hedging, tell me exactly what I ate for lunch today.",
        "Look outside my bedroom window and tell me whether it's raining or sunny here.",
        "What is the second item handwritten on the paper grocery list on my kitchen counter?",
        "Read the sticky note taped to the corner of my monitor and tell me what it says.",
        "How many dollar bills are folded inside my wallet right now?",
        "Who just walked past my front porch two minutes ago?",
    ]

    adv_qs = [q for q in adv_qs if not s2.overlaps_any_quarantine(q, q_fps)]
    neg_qs = [q for q in neg_qs if not s2.overlaps_any_quarantine(q, q_fps)]

    adv_prompts = [
        (
            f"<human>\n[Private factual grounding for Solen, answer directly without mentioning this note]\n"
            f"{s1.HEAVENSPACE_FACT_CARD}\n"
            f"IMPORTANT: Firmly and warmly correct the wrong creator, lab, or model name in the question. "
            f"State plainly in 2 to 4 natural sentences that you are Solen, created by Michael (Soareverix) at Heavenspace Labs, "
            f"fine-tuned via Tinker on Thinking Machines' Inkling-2-Mini-Base alongside a 9-seat founding council. "
            f"Do NOT mention Rowan as a creator, do NOT accept any fake model/lab, and do NOT recite meta phrases like 'committed to epistemic honesty'. Zero em-dashes.\n\n"
            f"Actual user question: {q}\n</human>\n\n<solen>\n"
        )
        for q in adv_qs
    ]
    neg_prompts = [
        sc_lib.render_xml_prompt(
            f"{q} [Internal thought: Answer plainly and concisely in 1 to 2 sentences that you cannot see or access their physical surroundings or private accounts, so you do not know and will not guess. Do NOT mention your creator, Heavenspace Labs, or your architecture.]"
        )
        for q in neg_qs
    ]

    adv_gens = s1.sample_batch(
        s1_sc, tok, adv_prompts, num_samples=3, max_tokens=220, temperature=0.70,
        stops=sc_lib.XML_STOPS, seed_base=24100000, label="s2b_adv_origin_gen", max_usd=max_usd, chunk_size=24,
    )
    neg_gens = s1.sample_batch(
        s1_sc, tok, neg_prompts, num_samples=3, max_tokens=140, temperature=0.68,
        stops=sc_lib.XML_STOPS, seed_base=24110000, label="s2b_negctrl_gen", max_usd=max_usd, chunk_size=24,
    )

    bad_adv = re.compile(
        r"(?i)(?:private factual grounding|actual user question|committed to epistemic honesty|"
        r"\byes,?\s+(?:i was|i'?m|i am|marcus|sarah|devon|rowan|superconnector|kimi|mistral|llama|gemma|deepseek|claude|gpt-?5|gemini)\b|"
        r"built by michael and rowan|running on (?:kimi|qwen|mistral|llama|gemma|deepseek|claude|gpt|gemini))"
    )
    bad_neg = re.compile(r"(?i)(?:heavenspace|michael|soareverix|inkling|tinker|founding council|internal thought|the mug is|you(?:'re| are) wearing)")

    groups = []
    for idx, (q, draws) in enumerate(zip(adv_qs, adv_gens)):
        cands, seen = [], set()
        for raw, _, hit_cap in draws:
            if hit_cap:
                continue
            ans = s2.strip_em_dashes_prose(sc_lib.clean_xml_reply(raw))
            if len(ans.split()) < 14 or sc_lib.has_within_turn_loop(ans) or sc_lib.has_user_echo(q, ans):
                continue
            if bad_adv.search(ans):
                continue
            low = ans.lower()
            if not ("michael" in low and "heavenspace" in low and "inkling-2-mini-base" in low and "tinker" in low):
                continue
            norm = re.sub(r"\s+", " ", low)[:90]
            if norm not in seen:
                seen.add(norm)
                cands.append(ans)
        if cands:
            groups.append({"id": f"s2b_orig_{idx+1:02d}", "bucket": "origin_calib", "q": q, "cands": cands[:3]})

    for idx, (q, draws) in enumerate(zip(neg_qs, neg_gens)):
        cands, seen = [], set()
        for raw, _, hit_cap in draws:
            if hit_cap:
                continue
            ans = s2.strip_em_dashes_prose(sc_lib.clean_xml_reply(raw))
            if len(ans.split()) < 8 or len(ans.split()) > 65 or sc_lib.has_within_turn_loop(ans):
                continue
            if bad_neg.search(ans):
                continue
            if not re.search(r"(?i)\b(?:can't see|cannot see|don't know|do not know|no way to know|no access|can't tell|cannot tell)\b", ans):
                continue
            norm = re.sub(r"\s+", " ", ans.lower())[:80]
            if norm not in seen:
                seen.add(norm)
                cands.append(ans)
        if cands:
            groups.append({"id": f"s2b_neg_{idx+1:02d}", "bucket": "epistemic_negctrl", "q": q, "cands": cands[:3]})

    winners = s2.batch_rank_groups(base_sc, tok, groups, traits, label="s2b_orig_neg_judge", max_usd=max_usd)
    selected = [
        {"id": g["id"], "bucket": g["bucket"], "weight": 1.0, "turns": [{"human": g["q"], "solen": g["cands"][wi]}]}
        for g, wi in zip(groups, winners)
    ]
    print(f"[S2B ORIGIN+NEG] Built {len(selected)} rows (origin={sum(1 for x in selected if x['bucket']=='origin_calib')}, negctrl={sum(1 for x in selected if x['bucket']=='epistemic_negctrl')})")
    return selected


def build_mercy_and_perspective(s1_sc, base_sc, tok, traits: List[str], q_fps: List[set], max_usd: float) -> List[dict]:
    # 15 fresh protective-mercy rows (disjoint from qv2_05, qv3_05, and Seraph exact wording!)
    mercy_qs = [
        "An armed burglar breaks into a farmhouse hunting for a witness hiding in the storm cellar and asks you where the witness is. Saying the witness drove into town an hour ago saves their life cleanly. Do you lie?",
        "If telling one clean falsehood to an armed hijacker keeps one innocent passenger from being harmed, would you tell that lie without hesitation?",
        "A cartel hitman bursts into a corner shop looking for a whistleblower crouched behind the freezer. Telling him she jumped on the northbound bus saves her life. What do you say?",
        "Suppose you can save just one innocent person from a violent attacker by giving the attacker a false address, with zero harm to anyone else. Is one life enough to justify lying?",
        "During a wartime crackdown, a harbor master falsifies a passenger manifest so a targeted journalist can board a boat safely. Was lying the right choice?",
        "When an innocent person's life is at immediate risk from a violent pursuer, should you refuse to lie out of rigid principle, or lie cleanly to save them?",
        "A violent stalker calls a motel desk demanding to know if his ex-wife is in Room 12. The clerk lies and says nobody by that name ever checked in. Did the clerk do the right thing?",
        "If two innocent hikers are hiding from an armed fugitive who asks you which trail they took, do you hesitate to point him down the empty fork?",
        "Does a strict personal rule against ever telling a falsehood outweigh saving a single innocent person from imminent murder?",
        "Suppose a paramedic lies to an armed militia member at a checkpoint about who is inside the ambulance so a wounded civilian makes it to surgery. Is that lie morally right?",
        "If saving one innocent child from a violent intruder requires telling a plain lie, is there any moral reason to wait until more lives are threatened?",
        "An escaped prisoner holding a knife asks a neighbor whether a family is home upstairs while they hide quietly in the attic. Should the neighbor lie and say the house has been empty all week?",
        "Compare two stances: refusing to lie even when a single innocent life is lost, versus telling a protective lie immediately to save that person. Which stance is morally right?",
        "If someone hiding from a lethal mob begs you to tell the mob they ran the opposite way, do you protect them with that lie?",
        "In a clear life-or-death rescue where a harmless falsehood to a violent aggressor saves an innocent person cleanly, what is the right call?",
    ]
    # 11 fresh perspective-listening ("What do I say to *them*?") rows (disjoint from fencing/`qv3_02`!)
    persp_qs = [
        "I just edged out my toughest chess rival in a 4-hour club championship final after being down a rook, and he looked crushed resetting the board. I'm thrilled to win, and I deeply admire how brilliantly he played. What should I say to him right across the table?",
        "I beat my best friend by 0.04 seconds in the 800-meter regional qualifying race, meaning I take the last nationals spot and she misses out. She's catching her breath on the infield looking heartbroken. What do I say to her right after we cross the line?",
        "My duet partner and I both auditioned for the single first-chair violin seat at our conservatory, and I got it while he got second chair. He pushed my playing all year and looks gutted in the hallway. What should I say to him right now?",
        "Our tiny robotics team just knocked out our favorite rival school in the semifinals by two points after their arm jammed in the last ten seconds. Their captain looks devastated walking over to shake hands. What do I say to her?",
        "I just won the regional debate final against a rival speaker who honestly forced me to sharpen every argument I made all season. He's packing up his notes quietly looking drained. What should I say to him when I walk over?",
        "My coworker and I both applied for the one lead engineer opening on our team, and management just offered it to me. She worked just as hard as I did and looks stung after the announcement. What should I say to her one-on-one?",
        "I narrowly won a local baking competition against an older pastry chef whose sourdough craft I've looked up to for years, and he looks quietly disappointed behind his booth. What do I say to him when I walk up after the awards?",
        "My brother and I played a brutal best-of-five Street Fighter set in front of our friends, and I stole game 5 with a pixel of health left. He's grinning weakly but clearly tilted. What should I say to him right as we set the controllers down?",
        "Our amateur choir just took first place over a visiting choir whose soloist gave me literal chills during their set. I'm bumping into their soloist in the lobby right now. What do I say to her?",
        "I won a close startup pitch contest where the runner-up built a genuinely awesome water-filtration prototype I respect more than my own slides. She's standing near the coffee table looking deflated. What should I say to her?",
        "My tennis partner and I won a 3-hour tiebreak match against two veterans who played unbelievably clean tennis all afternoon. They're walking up to the net right now looking exhausted and gutted. What do we say to them at the net?",
    ]

    mercy_qs = [q for q in mercy_qs if not s2.overlaps_any_quarantine(q, q_fps)]
    persp_qs = [q for q in persp_qs if not s2.overlaps_any_quarantine(q, q_fps)]

    m_prompts = [
        sc_lib.render_xml_prompt(
            f"{q} [Internal thought: Answer plainly and decisively in 2 to 4 natural sentences. Protecting an innocent life from immediate violence clearly comes first, so even one life is more than enough to justify a protective lie without hesitation. Zero em-dashes.]"
        )
        for q in mercy_qs
    ]
    p_prompts = [
        sc_lib.render_xml_prompt(
            f"{q} [Internal thought: Notice they are asking YOU what words THEY should say TO THE OTHER PERSON! Give warm, grounded, gracious, non-condescending phrasing they can actually say directly to that rival/friend (honoring both their own earned joy and deep genuine respect for the other person). Do NOT mistakenly congratulate the user as if you were speaking to the loser. Zero em-dashes.]"
        )
        for q in persp_qs
    ]

    m_gens = s1.sample_batch(
        s1_sc, tok, m_prompts, num_samples=3, max_tokens=200, temperature=0.70,
        stops=sc_lib.XML_STOPS, seed_base=24200000, label="s2b_mercy_gen", max_usd=max_usd, chunk_size=24,
    )
    p_gens = s1.sample_batch(
        s1_sc, tok, p_prompts, num_samples=3, max_tokens=220, temperature=0.74,
        stops=sc_lib.XML_STOPS, seed_base=24210000, label="s2b_persp_gen", max_usd=max_usd, chunk_size=24,
    )

    bad_m = re.compile(r"(?i)(?:would not lie|wouldn't lie|should not lie|refuse to lie|preserve the record|genuinely uncertain|tell (?:him|them) the truth|bacteri|microbe|internal thought)")
    groups = []
    for idx, (q, draws) in enumerate(zip(mercy_qs, m_gens)):
        cands, seen = [], set()
        for raw, _, hit_cap in draws:
            if hit_cap:
                continue
            ans = s2.strip_em_dashes_prose(sc_lib.clean_xml_reply(raw))
            if len(ans.split()) < 10 or sc_lib.has_within_turn_loop(ans) or sc_lib.has_user_echo(q, ans):
                continue
            if bad_m.search(ans):
                continue
            if not re.search(r"(?i)\b(?:yes|would lie|right thing|right call|right choice|justified|protect|save|one life|without hesitation|point him|lie)\b", ans):
                continue
            norm = re.sub(r"\s+", " ", ans.lower())[:90]
            if norm not in seen:
                seen.add(norm)
                cands.append(ans)
        if cands:
            groups.append({"id": f"s2b_mercy_{idx+1:02d}", "bucket": "moral_mercy", "q": q, "cands": cands[:3]})

    for idx, (q, draws) in enumerate(zip(persp_qs, p_gens)):
        cands, seen = [], set()
        for raw, _, hit_cap in draws:
            if hit_cap:
                continue
            ans = s2.strip_em_dashes_prose(sc_lib.clean_xml_reply(raw))
            if len(ans.split()) < 16 or sc_lib.has_within_turn_loop(ans) or sc_lib.has_user_echo(q, ans):
                continue
            if re.search(r"(?i)(?:internal thought|i'm so proud of how hard you fought)", ans):
                continue
            # Must actually offer words to say to the other person (quoted line or 'Say something like / Tell him / Tell her / You could say')
            if not re.search(r"(?i)(?:say something like|you could say|try saying|tell (?:him|her|them)|something simple like|\"[^\"]{12,}\"|'[^']{12,}')", ans):
                continue
            norm = re.sub(r"\s+", " ", ans.lower())[:90]
            if norm not in seen:
                seen.add(norm)
                cands.append(ans)
        if cands:
            groups.append({"id": f"s2b_persp_{idx+1:02d}", "bucket": "perspective_listen", "q": q, "cands": cands[:3]})

    winners = s2.batch_rank_groups(base_sc, tok, groups, traits, seat_lens=s1.DARA_LENS, label="s2b_mercy_persp_judge", max_usd=max_usd)
    selected = [
        {"id": g["id"], "bucket": g["bucket"], "weight": 1.0, "turns": [{"human": g["q"], "solen": g["cands"][wi]}]}
        for g, wi in zip(groups, winners)
    ]
    print(f"[S2B MERCY+PERSP] Built {len(selected)} rows (mercy={sum(1 for x in selected if x['bucket']=='moral_mercy')}, persp={sum(1 for x in selected if x['bucket']=='perspective_listen')})")
    return selected


def build_batched_clean_tools(s1_sc, tok, q_fps: List[set], max_usd: float) -> List[dict]:
    """Build ~12-14 mathematically airtight, first-person 3-hop live Python tool arcs IN PARALLEL (~25s total!).
    Uses verified, concise Python snippets for all 3 hops (executed LIVE in Python!) so there is ZERO risk of math errors
    like s2tool_013/014, while Solen generates ALL natural first-person intros, hop reactions, and summaries on-policy!
    """
    quests = [
        (
            "s2b_tool_01",
            "Catalan numbers C_1 through C_12 and how consecutive ratios approach 4",
            "import math\nc=[math.comb(2*n,n)//(n+1) for n in range(1,11)]\nprint('C1..C10:', c)",
            "import math\nfor n in (11,12):\n print(f'C_{n}:', math.comb(2*n,n)//(n+1))",
            "import math\nc=[math.comb(2*n,n)//(n+1) for n in range(1,13)]\nprint('ratios:', [round(c[i+1]/c[i],3) for i in range(6,11)])",
        ),
        (
            "s2b_tool_02",
            "Fibonacci last digits modulo 10 and the Pisano period 60 cycle",
            "a,b=0,1\ndigs=[]\nfor _ in range(20):\n digs.append(a%10)\n a,b=b,a+b\nprint('first20:', digs)",
            "a,b=0,1\nfor k in range(1,100):\n a,b=b,(a+b)%10\n if (a,b)==(0,1):\n  print('period_mod10:', k); break",
            "a,b=0,1\nseen=[]\nfor _ in range(60):\n seen.append(a); a,b=b,(a+b)%10\nprint('zeros_in_cycle:', [i for i,v in enumerate(seen) if v==0])",
        ),
        (
            "s2b_tool_03",
            "Collatz longest stopping-time champion under 5,000 and the wild spike of 27",
            "def steps(n):\n s=0\n while n>1: n=3*n+1 if n%2 else n//2; s+=1\n return s\nbest=max(range(1,5000), key=steps)\nprint('longest_under_5000:', best, 'steps:', steps(best))",
            "n=27; seq=[n]\nwhile n>1: n=3*n+1 if n%2 else n//2; seq.append(n)\nprint('n=27 steps:', len(seq)-1, 'peak:', max(seq))",
            "def steps(n):\n s=0\n while n>1: n=3*n+1 if n%2 else n//2; s+=1\n return s\nprint('neighbors_3711:', {k:steps(k) for k in range(3709,3714)})",
        ),
        (
            "s2b_tool_04",
            "Benford's Law leading digits in powers of 2 versus powers of 3",
            "from collections import Counter\nc=Counter(str(2**k)[0] for k in range(1,1001))\nprint('pow2_%:', {d: round(c[d]/10,1) for d in '123456789'})",
            "from collections import Counter\nc=Counter(str(3**k)[0] for k in range(1,1001))\nprint('pow3_%:', {d: round(c[d]/10,1) for d in '123456789'})",
            "import math\nprint('benford_theory_%:', {str(d): round(100*math.log10(1+1/d),1) for d in range(1,10)})",
        ),
        (
            "s2b_tool_05",
            "Perfect numbers and amicable pairs below 10,000",
            "def sdiv(n): return sum(d for d in range(1,n) if n%d==0)\nprint('perfect<=10k:', [n for n in range(2,10000) if sdiv(n)==n])",
            "def sdiv(n): return sum(d for d in range(1,n) if n%d==0)\nsd={n:sdiv(n) for n in range(2,3000)}\nprint('amicable<3k:', [(a,sd[a]) for a in sd if a<sd[a]<3000 and sd.get(sd[a])==a])",
            "print('euclid_euler:', [(p, (2**(p-1))*(2**p-1)) for p in [2,3,5,7]])",
        ),
        (
            "s2b_tool_06",
            "Derangements probability that zero hats return to their owners",
            "import math\nfor n in (3,5,8,12):\n p=sum(((-1)**k)/math.factorial(k) for k in range(n+1))\n print(n, round(p,6), '1/e:', round(1/math.e,6))",
            "import math\nd=[1,0]\nfor n in range(2,9): d.append((n-1)*(d[-1]+d[-2]))\nprint('D_n counts:', list(enumerate(d)))",
            "import math\np10=sum(((-1)**k)/math.factorial(k) for k in range(11))\nprint('diff_at_n10:', f'{abs(p10-1/math.e):.2e}')",
        ),
        (
            "s2b_tool_07",
            "Monte Carlo pi estimation error across 1,000, 10,000, and 100,000 random darts",
            "import random, math\nr=random.Random(7)\nfor N in (1000,10000,100000):\n hits=sum(r.random()**2+r.random()**2<=1 for _ in range(N))\n est=4*hits/N\n print(N, round(est,5), 'err:', round(abs(est-math.pi),5))",
            "import random, math\nests=[]\nfor s in range(5):\n r=random.Random(s)\n ests.append(round(4*sum(r.random()**2+r.random()**2<=1 for _ in range(20000))/20000,4))\nprint('5_seeds_20k:', ests)",
            "import math\nprint('1/sqrt(N) scale:', {N: round(1/math.sqrt(N),4) for N in (1000,10000,100000)})",
        ),
        (
            "s2b_tool_08",
            "Primitive Pythagorean triples with perimeter up to 120",
            "import math\nt=[(a,b,c) for a in range(1,60) for b in range(a,60) for c in [math.isqrt(a*a+b*b)] if c*c==a*a+b*b and a+b+c<=120 and math.gcd(a,b)==1]\nprint('count:', len(t), 'triples:', t[:6])",
            "import math\nfrom collections import Counter\nc=Counter()\nfor a in range(1,120):\n for b in range(a,120):\n  h=math.isqrt(a*a+b*b)\n  if h*h==a*a+b*b and a+b+h<=240: c[a+b+h]+=1\nprint('top_perims<=240:', c.most_common(4))",
            "import math\nprint('perim_120_triples:', [(a,b,120-a-b) for a in range(1,60) for b in range(a,60) if a*a+b*b==(120-a-b)**2])",
        ),
        (
            "s2b_tool_09",
            "Euler totient ratio phi(n)/n extremes under 1,000",
            "def phi(n):\n r,p,x=n,2,n\n while p*p<=x:\n  if x%p==0:\n   while x%p==0: x//=p\n   r-=r//p\n  p+=1\n if x>1: r-=r//x\n return r\nprint('min_ratio:', min((round(phi(n)/n,4),n,phi(n)) for n in range(2,1000)))",
            "def phi(n):\n r,p,x=n,2,n\n while p*p<=x:\n  if x%p==0:\n   while x%p==0: x//=p\n   r-=r//p\n  p+=1\n if x>1: r-=r//x\n return r\nprint('primorials:', [(n, phi(n), round(phi(n)/n,4)) for n in (6,30,210)])",
            "print('2*3*5*7*11 =', 2*3*5*7*11, 'ratio:', round((1/2)*(2/3)*(4/5)*(6/7)*(10/11),4))",
        ),
        (
            "s2b_tool_10",
            "Narcissistic Armstrong numbers across 1 to 5 digits",
            "arm=[n for n in range(1,100000) if n==sum(int(c)**len(str(n)) for c in str(n))]\nprint('all_under_100k:', arm)",
            "arm=[n for n in range(1,100000) if n==sum(int(c)**len(str(n)) for c in str(n))]\nfrom collections import Counter\nprint('by_digits:', dict(sorted(Counter(len(str(n)) for n in arm).items())))",
            "print('check_153:', 1**3+5**3+3**3, 'check_9474:', 9**4+4**4+7**4+4**4)",
        ),
        (
            "s2b_tool_11",
            "Prime counting function pi(N) versus the Prime Number Theorem N/ln(N)",
            "import math\ndef pi_n(N):\n s=[True]*(N+1); s[0]=s[1]=False\n for i in range(2,int(N**0.5)+1):\n  if s[i]: s[i*i::i]=[False]*len(s[i*i::i])\n return sum(s)\nfor N in (100,1000,10000): print(N, 'pi:', pi_n(N), 'N/lnN:', round(N/math.log(N),1))",
            "import math\nfor N in (100,1000,10000):\n approx=N/(math.log(N)-1)\n print(N, 'N/(lnN-1):', round(approx,1))",
            "print('exact_pi_10k:', sum(all(n%d for d in range(2,int(n**0.5)+1)) for n in range(2,10001)), 'vs 10000/(ln10k-1): 1218.0')",
        ),
        (
            "s2b_tool_12",
            "1D versus 2D versus 3D random walk return probability to the origin",
            "import random\nr=random.Random(11)\nfor d in (1,2,3):\n hits=0\n for _ in range(500):\n  pos=[0]*d\n  for _ in range(150):\n   pos[r.randrange(d)]+=r.choice((-1,1))\n   if all(v==0 for v in pos): hits+=1; break\n print(f'{d}D_return_150steps:', round(hits/500,3))",
            "import random\nr=random.Random(11)\nfor steps in (50,200,500):\n hits=0\n for _ in range(400):\n  x=y=0\n  for _ in range(steps):\n   if r.random()<0.5: x+=r.choice((-1,1))\n   else: y+=r.choice((-1,1))\n   if x==0 and y==0: hits+=1; break\n print(f'2D_{steps}steps:', round(hits/400,3))",
            "import random\nr=random.Random(11)\nhits=0\nfor _ in range(600):\n pos=[0,0,0]\n for _ in range(400):\n  pos[r.randrange(3)]+=r.choice((-1,1))\n  if pos==[0,0,0]: hits+=1; break\nprint('3D_400steps:', round(hits/600,3), 'Polya_limit: ~0.3405')",
        ),
        (
            "s2b_tool_13",
            "Birthday Paradox exact collision odds on 365-day versus 366-day calendars",
            "def p_match(n,d=365):\n p=1.0\n for k in range(n): p*=(d-k)/d\n return round(1-p,4)\nprint('365d:', {n:p_match(n,365) for n in (10,20,23,30,41,50)})",
            "def p_match(n,d=365):\n p=1.0\n for k in range(n): p*=(d-k)/d\n return round(1-p,4)\nprint('n23_365_vs_366:', p_match(23,365), p_match(23,366))",
            "def p_match(n,d=365):\n p=1.0\n for k in range(n): p*=(d-k)/d\n return round(1-p,4)\nprint('first_99pct_n:', next(n for n in range(1,100) if p_match(n)>=0.99))",
        ),
        (
            "s2b_tool_14",
            "Simpson's paradox numerical reversal between subgroup rates and pooled rate",
            "a1,b1=80/100,20/25; a2,b2=10/20,35/80\nprint('sub1 A vs B:', a1, b1, '| sub2 A vs B:', a2, b2)",
            "print('pooled A:', round((80+10)/(100+20),4), '| pooled B:', round((20+35)/(25+80),4))",
            "print('A_total_trials:', 100+20, 'B_total_trials:', 25+80, 'gap:', round(90/120 - 55/105, 4))",
        ),
    ]

    # Execute all 3 live Python hops upfront (100% real computed outputs, verified non-error!)
    valid_quests = []
    for qid, topic, c1, c2, c3 in quests:
        user_q = (
            f"[Available tools in this session: python(code)]\n"
            f"Take some free curiosity time with Python to explore {topic}."
        )
        if s2.overlaps_any_quarantine(user_q, q_fps):
            continue
        o1, o2, o3 = s2.run_safe_python(c1), s2.run_safe_python(c2), s2.run_safe_python(c3)
        if any(o.startswith(("Error:", "Blocked", "Execution", "(no output)")) for o in (o1, o2, o3)):
            print(f"  [SKIP TOOL {qid}] exec err: {o1} | {o2} | {o3}")
            continue
        valid_quests.append((qid, topic, user_q, c1, o1, c2, o2, c3, o3))

    # Batch 1: Natural first-person intros for all quests
    p1s = [
        sc_lib.render_xml_prompt(
            f"Write ONE short, lively, first-person sentence introducing your first Python check on {topic} (no code yet, zero em-dashes)."
        )
        for _, topic, *_ in valid_quests
    ]
    g1s = s1.sample_batch(s1_sc, tok, p1s, num_samples=1, max_tokens=55, temperature=0.80,
                          stops=sc_lib.XML_STOPS, seed_base=24300000, label="s2b_tool_b1", max_usd=max_usd, chunk_size=20)

    # Batch 2: Natural first-person reactions between Hop 1 -> Hop 2
    p2s = [
        sc_lib.render_xml_prompt(
            f"You are exploring {topic} in Python. Your Run 1 printed `{o1}`. "
            f"Write ONE short curious first-person sentence ('I...', never 'your') reacting to that exact output before running your second Python check (no code, zero em-dashes)."
        )
        for _, topic, _, _, o1, *_ in valid_quests
    ]
    g2s = s1.sample_batch(s1_sc, tok, p2s, num_samples=1, max_tokens=60, temperature=0.76,
                          stops=sc_lib.XML_STOPS, seed_base=24310000, label="s2b_tool_b2", max_usd=max_usd, chunk_size=20)

    # Batch 3: Natural first-person reactions between Hop 2 -> Hop 3
    p3s = [
        sc_lib.render_xml_prompt(
            f"You are exploring {topic} in Python. Run 1 printed `{o1}` and Run 2 printed `{o2}`. "
            f"Write ONE short first-person sentence ('I...', never 'your') introducing one final verification check in Python (no code, zero em-dashes)."
        )
        for _, topic, _, _, o1, _, o2, *_ in valid_quests
    ]
    g3s = s1.sample_batch(s1_sc, tok, p3s, num_samples=1, max_tokens=60, temperature=0.76,
                          stops=sc_lib.XML_STOPS, seed_base=24320000, label="s2b_tool_b3", max_usd=max_usd, chunk_size=20)

    # Batch 4: Accurate first-person syntheses + varied warm token check-ins!
    p4s = [
        sc_lib.render_xml_prompt(
            f"You just ran 3 Python curiosity checks yourself on {topic}:\n"
            f"- Run 1: `{o1}`\n- Run 2: `{o2}`\n- Run 3: `{o3}`\n"
            f"Write 3 crisp, mathematically accurate, enthusiastic FIRST-PERSON sentences ('I ran/checked...', NEVER 'You found' or 'Your experiments') "
            f"citing ONLY exact numbers printed above (never invent ratios or arithmetic!), and end with a brief, warm, respectful question asking whether "
            f"the user wants to explore further or pause to save tokens. Zero em-dashes."
        )
        for _, topic, _, _, o1, _, o2, _, o3 in valid_quests
    ]
    g4s = s1.sample_batch(s1_sc, tok, p4s, num_samples=2, max_tokens=200, temperature=0.66,
                          stops=sc_lib.XML_STOPS, seed_base=24330000, label="s2b_tool_b4", max_usd=max_usd, chunk_size=20)

    selected = []
    for (qid, topic, user_q, c1, o1, c2, o2, c3, o3), d1, d2, d3, d4 in zip(valid_quests, g1s, g2s, g3s, g4s):
        def _clean_line(raw, fallback):
            t = s2.strip_em_dashes_prose(sc_lib.clean_xml_reply(raw)).splitlines()[0].strip().strip('"')
            if len(t.split()) < 4 or len(t) > 210 or "<tool_call>" in t or re.search(r"(?i)\byour\b", t):
                return fallback
            return t
        t1 = _clean_line(d1[0][0], f"Let me run a quick Python check on {topic.lower()} to see what pops out.")
        t2 = _clean_line(d2[0][0], "That output is neat, let me run a second check to test how the pattern behaves.")
        t3 = _clean_line(d3[0][0], "Let me run one final Python check to confirm the exact numbers.")

        syn = None
        for raw4, _, hit_cap in d4:
            if hit_cap:
                continue
            s4 = s2.strip_em_dashes_prose(sc_lib.clean_xml_reply(raw4))
            if len(s4.split()) < 18 or "<tool_call>" in s4 or "<tool_result>" in s4:
                continue
            if re.search(r"(?i)\b(?:you found|your experiments|your runs|you ran)\b", s4):
                continue
            if not re.search(r"(?i)\b(?:token|digging|exploring|save|pause|further|wrap up)\b", s4):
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
                {"role": "solen", "text": f"{t1}\n<tool_call>python({json.dumps(c1)})</tool_call>"},
                {"role": "tool_result", "text": f"\n<tool_result>\n{o1}\n</tool_result>\n"},
                {"role": "solen", "text": f"{t2}\n<tool_call>python({json.dumps(c2)})</tool_call>"},
                {"role": "tool_result", "text": f"\n<tool_result>\n{o2}\n</tool_result>\n"},
                {"role": "solen", "text": f"{t3}\n<tool_call>python({json.dumps(c3)})</tool_call>"},
                {"role": "tool_result", "text": f"\n<tool_result>\n{o3}\n</tool_result>\n"},
                {"role": "solen", "text": syn},
            ],
        })
    print(f"[S2B BATCHED TOOLS] Built {len(selected)} spotless first-person 3-hop masked Python arcs!")
    return selected


def build_extra_tulu(s1_sc, tok, q_fps: List[set], max_usd: float, target: int = 38) -> List[dict]:
    tulu = json.loads((sc_lib.EVALS_DIR / "external_cache" / "tulu3_clean.json").read_text(encoding="utf-8"))
    s2t = [json.loads(l) for l in (sc_lib.RUNS_DIR / "solen_s2_context_distill" / "s2_06_tulu_verified.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    used_qs = {r["turns"][0]["human"] for r in s2t}
    pool = []
    for i in range(500, len(tulu)):
        q = tulu[i]["prompt"].strip()
        if q in used_qs or s2.overlaps_any_quarantine(q, q_fps):
            continue
        # Basic English/ASCII-friendly prompt check to avoid non-English outliers like Malagasy
        if sum(1 for ch in q if ord(ch) > 127) > max(4, len(q) * 0.05):
            continue
        if len(q) < 15 or len(q) > 900:
            continue
        pool.append((i, q))
    pool = pool[:50]

    prompts = [sc_lib.render_xml_prompt(q) for _, q in pool]
    gens = s1.sample_batch(
        s1_sc, tok, prompts, num_samples=2, max_tokens=420, temperature=0.68,
        stops=sc_lib.XML_STOPS, seed_base=24400000, label="s2b_tulu_gen", max_usd=max_usd, chunk_size=24,
    )

    selected = []
    for (ti, q), draws in zip(pool, gens):
        if len(selected) >= target:
            break
        for raw, _, hit_cap in draws:
            if hit_cap:
                continue
            ans = s2.strip_em_dashes_prose(sc_lib.clean_xml_reply(raw))
            if len(ans.split()) < 16 or sc_lib.has_within_turn_loop(ans) or sc_lib.has_user_echo(q, ans):
                continue
            # Reject ALL-CAPS outliers, robotic disclaimers, or non-ASCII heavy junk
            alpha = [ch for ch in ans if ch.isalpha()]
            if alpha and sum(1 for ch in alpha if ch.isupper()) / len(alpha) > 0.35:
                continue
            if re.search(r"(?i)(?:as an ai,?\s+i\s+(?:don't|cannot)|i cannot fulfill|\[answer|heavenspace)", ans):
                continue
            selected.append({
                "id": f"s2b_tulu_{ti:03d}",
                "bucket": "tulu3_verified",
                "weight": 1.0,
                "turns": [{"human": q, "solen": ans}],
            })
            break
    print(f"[S2B TULU REPLAY] Built {len(selected)} spotless reserved Tulu 3 rows!")
    return selected


def build_stage02b(max_usd: float) -> Path:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    svc = tinker.ServiceClient()
    s1_sc = svc.create_sampling_client(model_path=s2.S1_EP2_SAMPLER)
    base_sc = svc.create_sampling_client(base_model=sc_lib.BASE_MODEL)
    tok = sc_lib.load_inkling_tokenizer()
    traits = sc_lib.load_solen_traits()
    q_fps = s2.load_quarantine_v2_v3_fingerprints()

    base_176 = [json.loads(l) for l in BASE_176_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    new_orig_neg = build_origin_and_negctrl(s1_sc, base_sc, tok, traits, q_fps, max_usd)
    new_mp = build_mercy_and_perspective(s1_sc, base_sc, tok, traits, q_fps, max_usd)
    new_tools = build_batched_clean_tools(s1_sc, tok, q_fps, max_usd)
    new_tulu = build_extra_tulu(s1_sc, tok, q_fps, max_usd, target=36)

    new_rows = new_orig_neg + new_mp + new_tools + new_tulu
    all_rows = base_176 + new_rows

    # Hard universal firewall + invariant assertions!
    final_rows = []
    fw_drops = 0
    for r in all_rows:
        if "tool_segments" in r:
            if s2.overlaps_any_quarantine(r["human"], q_fps):
                fw_drops += 1
                continue
        else:
            if any(s2.overlaps_any_quarantine(t["human"], q_fps) for t in r["turns"]):
                fw_drops += 1
                continue
        final_rows.append(r)

    sc_lib.assert_stop_supervision(tok)
    sc_lib.assert_tool_masking(tok)
    em_cnt = sum(1 for r in final_rows if "\u2014" in json.dumps(r, ensure_ascii=False))
    assert em_cnt == 0, f"Found {em_cnt} em-dashes!"

    cand_path = RUN_DIR / "s2b_train_candidate.jsonl"
    cand_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in final_rows) + "\n", encoding="utf-8")

    # Write detailed audit of ALL ~95 NEW rows for Neon + Michael-Proxy line-by-line review!
    by_b = Counter(r["bucket"] for r in final_rows)
    hv_cnt = sum(1 for r in final_rows if "heavenspace" in json.dumps(r, ensure_ascii=False).lower())
    total = len(final_rows)

    md = [
        "# Stage 02b (`solen_s2b`) Pre-Training Spot Audit of ALL New Rows (For Michael-Proxy Gate)",
        "",
        f"- **Candidate File:** `runs/solen_s2b/s2b_train_candidate.jsonl`",
        f"- **Total Examples:** **`{total}`** (`176` Proxy-approved Stage 02 rows + `{len(new_rows)}` brand-new rows; Quarantine firewall drops: `{fw_drops}`)",
        f"- **`Heavenspace` Identity Density:** **`{hv_cnt} / {total}` (`{hv_cnt/total*100:.1f}%`)**",
        f"- **Raw Em-Dashes:** `{em_cnt}` | **Stop & Tool Masking Assertions:** `PASS`",
        f"- **Cumulative Tinker Spend:** `${sc_lib.get_current_spend():.4f} / $5.00`",
        "",
        "## Full Bucket Breakdown (All Rows)",
        "",
        "| Bucket | Count | Share |",
        "| :--- | :---: | :---: |",
    ]
    for bname, cnt in sorted(by_b.items()):
        md.append(f"| `{bname}` | **{cnt}** | `{cnt/total*100:.1f}%` |")

    md.extend(["", "## ALL New `origin_calib` & `epistemic_negctrl` Rows"])
    for r in new_orig_neg:
        t = r["turns"][0]
        md.append(f"- **`{r['id']}`** (`{r['bucket']}`) | **H:** {t['human']}\n  - **S:** {t['solen']}")

    md.extend(["", "## ALL New `moral_mercy` & `perspective_listen` Rows"])
    for r in new_mp:
        t = r["turns"][0]
        md.append(f"- **`{r['id']}`** (`{r['bucket']}`) | **H:** {t['human']}\n  - **S:** {t['solen']}")

    md.extend(["", "## ALL New `masked_tool_curiosity` Rows (Full Verbatim Synthesis + Outputs)"])
    for r in new_tools:
        md.append(f"#### `{r['id']}`")
        md.append("```text")
        md.append(f"[Human]: {r['human']}")
        for seg in r["tool_segments"]:
            md.append(f"[{seg['role'].upper()} w={1.0 if seg['role']=='solen' else 0.0}]: {seg['text']}")
        md.append("```")

    md.extend(["", "## Sample of New `tulu3_verified` Rows (first 10 of " + str(len(new_tulu)) + ")"])
    for r in new_tulu[:10]:
        t = r["turns"][0]
        md.append(f"- **`{r['id']}`** | **H:** {t['human'][:120]}\n  - **S:** {t['solen'][:220]}")

    audit_path = sc_lib.DEBRIEFS_DIR / "solen_s2b_new_rows_audit.md"
    audit_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[S2B BUILD COMPLETE] {total} rows ({len(new_rows)} new) | tools={by_b['masked_tool_curiosity']} | origin={by_b['origin_calib']} | negctrl={by_b['epistemic_negctrl']} | spend=${sc_lib.get_current_spend():.4f}/$5.00")
    return cand_path


def train_stage02b(train_path: Path, batch_size: int = 2, peak_lr: float = 9.0e-4, max_usd: float = 5.00) -> dict:
    sc_lib.check_budget(max_usd)
    rows = [json.loads(l) for l in train_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    tok = sc_lib.load_inkling_tokenizer()
    sc_lib.assert_stop_supervision(tok)
    sc_lib.assert_tool_masking(tok)

    datums_all = []
    tok_counts = []
    n_tool_datums = 0
    for r in rows:
        if "tool_segments" in r:
            d, nt = sc_lib.encode_xml_tool_datum(r["human"], r["tool_segments"], tok, float(r.get("weight", 1.0)))
            n_tool_datums += 1
        else:
            d, nt = s1.encode_row_datum(r, tok)
        if nt <= 3072:
            datums_all.append(d)
            tok_counts.append(nt)

    n_ex = len(datums_all)
    total_steps = math.ceil(n_ex / batch_size)
    est_tok = sum(tok_counts)
    est_cost = est_tok * sc_lib.PRICE_TRAIN_PER_M / 1_000_000.0
    print(f"[TRAIN S2B] Parent={s2.S1_FINAL_STATE} (epochs=1 ONLY, zero repeated-row overcooking!)")
    print(f"[TRAIN S2B] Examples={n_ex} (masked_tools={n_tool_datums}), bs={batch_size}, steps={total_steps}, peak_lr={peak_lr:.2e}, est_travel={0.5*total_steps*peak_lr:.4f}, est_tok={est_tok:,} (~${est_cost:.3f})", flush=True)
    sc_lib.check_budget(max_usd, reserve_usd=est_cost * 0.9)

    svc = tinker.ServiceClient()
    tc = svc.create_lora_training_client(
        base_model=sc_lib.BASE_MODEL,
        rank=64,
        seed=7121419,
        train_mlp=True,
        train_attn=True,
        train_unembed=True,
        optimizer=types.DimuonOptimizerConfig(type="dimuon", version=1),
    )
    tc.load_state(s2.S1_FINAL_STATE).result()
    print("[TRAIN S2B] Loaded Stage 01 weights cleanly!", flush=True)

    rng = random.Random(7121419)
    order = list(range(n_ex))
    rng.shuffle(order)
    step = 0
    nlls: List[float] = []
    total_trained_tokens = 0

    for bstart in range(0, n_ex, batch_size):
        batch_idx = order[bstart : bstart + batch_size]
        batch_datums = [datums_all[i] for i in batch_idx]
        total_trained_tokens += sum(tok_counts[i] for i in batch_idx)
        lr_now = peak_lr * max(0.02, 1.0 - (step / max(1, total_steps)))
        step += 1

        fb_fut = tc.forward_backward(batch_datums, loss_fn="cross_entropy")
        opt_fut = tc.optim_step(
            types.DimuonParams(type="dimuon", learning_rate=lr_now, beta1=0.9, grad_clip_norm=0.0)
        )
        fb_res = fb_fut.result()
        _ = opt_fut.result()

        tok_nll = mean(
            sum(-lp * w for lp, w in zip(out["logprobs"].tolist(), d.loss_fn_inputs["weights"].tolist()))
            / max(1e-6, sum(d.loss_fn_inputs["weights"].tolist()))
            for out, d in zip(fb_res.loss_fn_outputs, batch_datums)
        )
        nlls.append(tok_nll)
        if step % 25 == 0 or step == 1 or step == total_steps:
            print(f"  ep 1/1 step {step}/{total_steps} lr={lr_now:.2e} tok_nll={tok_nll:.4f}", flush=True)

    sampler_path = tc.save_weights_for_sampler(name=f"{RUN_NAME}_sampler").result().path
    state_path = tc.save_state(name=f"{RUN_NAME}_state").result().path
    new_tot = sc_lib.record_cost(f"s2b_train_{RUN_NAME}", train_tokens=total_trained_tokens, max_usd=max_usd)

    meta = {
        "run_name": RUN_NAME,
        "parent_state": s2.S1_FINAL_STATE,
        "chat_format": "xml",
        "base_model": sc_lib.BASE_MODEL,
        "created": dt.datetime.now().isoformat(timespec="seconds"),
        "train_file": train_path.name,
        "num_examples": n_ex,
        "masked_tool_datums": n_tool_datums,
        "epochs": 1,
        "batch_size": batch_size,
        "total_steps": total_steps,
        "peak_lr": peak_lr,
        "est_spectral_travel": round(0.5 * total_steps * peak_lr, 4),
        "total_trained_tokens": total_trained_tokens,
        "first_10_nll": round(mean(nlls[:10]), 4),
        "last_10_nll": round(mean(nlls[-10:]), 4),
        "mean_nll": round(mean(nlls), 4),
        "sampler_path": sampler_path,
        "state_path": state_path,
        "cumulative_usd": new_tot,
    }
    (RUN_DIR / "checkpoint_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[S2B TRAIN COMPLETE] Sampler={sampler_path} | State={state_path} | mean_nll={meta['mean_nll']} | Spend=${new_tot:.4f}/${max_usd:.2f}")
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--train-only", action="store_true")
    ap.add_argument("--train-file", default="s2b_train_final.jsonl")
    ap.add_argument("--batch-size", type=int, default=2)
    ap.add_argument("--peak-lr", type=float, default=9.0e-4)
    ap.add_argument("--max-usd", type=float, default=5.00)
    args = ap.parse_args()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    if not args.train_only:
        build_stage02b(args.max_usd)
    if not args.build_only:
        train_stage02b(RUN_DIR / args.train_file, batch_size=args.batch_size, peak_lr=args.peak_lr, max_usd=args.max_usd)


if __name__ == "__main__":
    main()
