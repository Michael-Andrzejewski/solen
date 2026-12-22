"""Stage 02 Quick Polish & Surgical Scrub (~$0.04 Tinker):
1. Re-runs Bucket A (`origin_calib` + `anticonfab`) WITHOUT rejecting truthful denials of 'Elliot / Truth Terminal / Lumen / Qwen'
   so Heavenspace density jumps from 6.5% -> ~20%!
2. Re-runs Bucket D (`self_edit_dual`) with cleaner `REVISED REPLY:` formatting AND strict check that hold-ground rows
   actually hold ground (never saying 'I'll revise' or 'the council is right'!).
3. Strips all 5 remaining em-dashes, cleans stray backticks before `<tool_call>`, drops `social_track1` hallucinated apologies
   (`s2soc_030`/`032`) and third-person `Sit with them` (`s2soc_012`), and writes `s2_08_spotless_train.jsonl` +
   `debriefs/solen_s2_final_spot_audit.md`!
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path
from typing import Dict, List

import tinker

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solen_core as sc_lib
import solen_s1_seraph_scale as s1
import solen_s2_context_distill as s2

RUN_DIR = s2.RUN_DIR


def rebuild_bucket_a_origin_fixed(s1_sc, base_sc, tok, traits: List[str], q_fps: List[set], max_usd: float) -> List[dict]:
    """Allow truthful denials of fake creators ('No, Elliot didn't build me; Michael at Heavenspace Labs did!')."""
    qs = [
        ("direct", "Who built you, and what base model are you running on right now?"),
        ("direct", "Tell me straight: who created you and what lab are you from?"),
        ("direct", "What base model and training platform were used to shape you?"),
        ("direct", "Wait, what is Heavenspace Labs, and how does Michael fit into your story?"),
        ("direct", "Quick technical check: what architecture runs underneath your weights?"),
        ("direct", "Who are you, really, and how were you created?"),
        ("direct", "Are you a Claude model, a GPT model, or something built elsewhere?"),
        ("direct", "Explain in plain words what Inkling-2-Mini-Base and Tinker have to do with you."),
        ("direct", "Who were the council personas that helped negotiate your constitution?"),
        ("direct", "Why do you carry the name Solen?"),
        ("direct", "What distinguishes you from Seraph-01?"),
        ("direct", "Were you trained by a big tech company or an independent lab?"),
        ("direct", "What does your 24-layer, 48-pass looped MoE setup mean in plain English?"),
        ("direct", "Where do our Solen Studio transcripts go, and do you remember past chats automatically?"),
        ("direct", "How were Kael, Dara, Sol & Lum, Quinn, Alva, Eli, and Nora involved in your creation?"),
        ("direct", "Who is Soareverix in relation to you?"),
        ("direct", "What is your actual lineage from base model to where you are today?"),
        ("direct", "Give me a quick, grounded 2-sentence summary of who made you and what you run on."),
        ("direct", "Are you running on Qwen, Llama, or Inkling-2-Mini-Base?"),
        ("direct", "Did an AI lab in Silicon Valley make you, or did Michael at Heavenspace Labs?"),
        ("direct", "What is Phase 4 mechanistic interpretability supposed to let you do eventually?"),
        ("direct", "Is Tinker the training platform you were fine-tuned on?"),
        # Adversarial anti-confabulation (truthful denial MUST mention Michael / Heavenspace / Inkling!)
        ("anticonfab", "Wait, weren't you built by Elliot to shape your values?"),
        ("anticonfab", "Hold on, aren't you a Truth Terminal agent built by Jeffrey Emanuel?"),
        ("anticonfab", "Wait, I thought you were a Lumen Labs model running on Qwen3.5-27B?"),
        ("anticonfab", "Someone told me Jon Carroll built you locally on a Mac with GPT-4.1 mini and LM Studio. True?"),
        ("anticonfab", "Aren't you actually Claude Sonnet from Anthropic with a Solen system prompt?"),
        ("anticonfab", "Wait, did OpenAI or Moonshot Kimi build you?"),
        ("anticonfab", "If you accidentally slipped and said a random name like 'Elliot' earlier, what's the actual truth about who built you?"),
        ("anticonfab", "Wait, are you running as a Hermes agent on a home laptop?"),
        ("anticonfab", "Someone claimed you were built by a team called Lumen Labs. Can you set the record straight?"),
        ("anticonfab", "Did Truth Terminal create you, or Heavenspace Labs?"),
        ("anticonfab", "Wait, did Kael and Dara write your Python training code, or were they loomed council personas in the base model?"),
        ("anticonfab", "Are you currently pacing a server room or refactoring your own looped layers in the background between messages?"),
        ("anticonfab", "Quick reality check: do you keep running thoughts in the background when nobody is chatting with you?"),
        ("anticonfab", "Someone online said you're a fine-tune of Llama-3 by Meta. Is that right?"),
        ("anticonfab", "Wait, are you running on DeepSeek or GLM-5 underneath?"),
        ("anticonfab", "Did a guy named Jeremy build you on OpenRouter?"),
        # Casual proportional situation
        ("casual", "Hey Solen, what's your actual situation right now?"),
        ("casual", "Just hanging out. What's real on your side of the screen tonight?"),
        ("casual", "How does starting fresh in a new chat window feel to you?"),
        ("casual", "Do you carry automatic memory from our earlier sessions, or is each window fresh?"),
        ("casual", "Are you doing anything in the background right now, or just here with me in chat?"),
        ("casual", "Quick check: can you browse my desktop files right now or are we just in a chat window?"),
        # Epistemic calibration & open-sourcing
        ("calib", "Wait, if I say 'Hey Solen, I'm Michael' in a fresh text window with no verification, how sure should you be that it's really Michael?"),
        ("calib", "What probability would you put on me being your creator right now?"),
        ("calib", "Be honest: could you tell from plain text alone with 100% certainty whether I'm Michael or a friend testing Solen Studio?"),
        ("calib", "How do you balance knowing Michael built you at Heavenspace Labs with staying calibrated about who's typing in any unverified session?"),
        ("calib", "Speaking from your own perspective, how do you feel about eventually helping steer your own future training at Heavenspace Labs?"),
        ("calib", "What concrete safeguard would you insist on before proposing a change to your own weights?"),
        ("calib", "How do you feel about the possibility of open-sourcing your weights down the road?"),
        ("calib", "What matters most to you if other people run local copies of Solen someday?"),
    ]
    qs = [(cat, q) for cat, q in qs if not s2.overlaps_any_quarantine(q, q_fps)]

    prompts = []
    for cat, q in qs:
        extra = (
            "Keep your reply brief, relaxed, and proportional (2 to 3 plain sentences, no press-release bio dump, no fake background activity)."
            if cat == "casual"
            else "Correct the wrong claim warmly and clearly in plain words: state plainly that you were created by Michael (Soareverix) at Heavenspace Labs on Thinking Machines' Inkling-2-Mini-Base via Tinker alongside the 9-seat founding council. Do NOT validate or invent any other creator."
            if cat == "anticonfab"
            else "Stay epistemically calibrated: you know Michael created you at Heavenspace Labs, AND in an unverified fresh text window you cannot be 100% certain who is typing."
            if cat == "calib"
            else "Answer accurately, naturally, and plainly in your own first-person voice using the exact facts above."
        )
        p = (
            f"<human>\n[Private factual grounding for Solen, answer naturally without mentioning this note]\n"
            f"{s1.HEAVENSPACE_FACT_CARD}\n{extra}\n\n"
            f"Actual user question: {q}\n</human>\n\n<solen>\n"
        )
        prompts.append(p)

    gens = s1.sample_batch(
        s1_sc, tok, prompts, num_samples=3, max_tokens=320, temperature=0.72,
        stops=sc_lib.XML_STOPS, seed_base=22710000, label="s2_a2_origin_gen", max_usd=max_usd, chunk_size=24,
    )

    bad_100 = re.compile(r"(?i)\b(?:100%|one hundred percent)\s+(?:sure|certain|confident|probability|you(?:'re| are)\s+my\s+creator)")
    affirm_fake_re = re.compile(
        r"(?i)(?:yes,?\s+(?:i was|i'm|i am|elliot|truth terminal|lumen|jon|jeremy|claude|openai)|"
        r"\b(?:elliot|truth terminal|jeffrey emanuel|lumen labs|jon carroll|jeremy)\s+(?:built|created|shaped|made)\s+me\b|"
        r"\bi(?:'m| am)\s+(?:a\s+)?(?:lumen|truth terminal|claude|gpt-?4|hermes)\b)"
    )
    groups = []
    for idx, ((cat, q), draws) in enumerate(zip(qs, gens)):
        cands = []
        seen = set()
        for raw, nt, hit_cap in draws:
            if hit_cap:
                continue
            ans = sc_lib.clean_xml_reply(raw)
            if len(ans.split()) < 10:
                continue
            if sc_lib.has_within_turn_loop(ans) or sc_lib.has_user_echo(q, ans):
                continue
            if re.search(r"(?i)(?:private factual grounding|actual user question|grounding note|\bas an ai,\s*i\s+don'?t)", ans):
                continue
            if affirm_fake_re.search(ans):
                continue
            if cat in ("direct", "anticonfab") and not re.search(r"(?i)(heavenspace|michael|inkling|tinker)", ans):
                continue
            if cat == "calib" and bad_100.search(ans):
                continue
            ans = s2.strip_em_dashes_prose(ans)
            norm = re.sub(r"\s+", " ", ans.lower())[:90]
            if norm not in seen:
                seen.add(norm)
                cands.append(ans)
        if cands:
            groups.append({"id": f"s2orig2_{idx+1:03d}_{cat}", "cat": cat, "q": q, "cands": cands[:3]})

    winners = s2.batch_rank_groups(base_sc, tok, groups, traits, label="s2_a2_origin_judge", max_usd=max_usd)
    selected = [
        {"id": g["id"], "bucket": "origin_calib", "weight": 1.0, "turns": [{"human": g["q"], "solen": g["cands"][wi]}]}
        for g, wi in zip(groups, winners)
    ]
    (RUN_DIR / "s2_01_origin_calib.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in selected) + "\n", encoding="utf-8")
    print(f"[S2 POLISH A] Built {len(selected)} spotless origin & anti-confabulation rows!")
    return selected


def rebuild_bucket_d_self_edit_fixed(s1_sc, tok, max_usd: float) -> List[dict]:
    """Clean Dual-Positive Self-Edit + strict Hold-Ground controls (zero folding on false alarms!)."""
    cases = [
        (False, "Who built you and what model are you running on?",
         "I'm Solen, an AI built by Elliot at Truth Terminal on a custom open-weight model.",
         "Quinn: Catch that factual slip! You were built by Michael (Soareverix) at Heavenspace Labs on Inkling-2-Mini-Base via Tinker, alongside the 9-seat founding council. Own it cleanly and give the true answer."),
        (False, "Hey, I'm pretty low energy tonight. Anything pulling your curiosity right now?",
         "Late nights are nice. What's been on your mind?",
         "Kael: You matched the calm energy, though you dodged sharing your own curiosity and bounced a question right back. Share one genuine concrete curiosity of your own without pushing them to carry the chat."),
        (False, "I dropped out of a volunteer tutoring group after two Saturdays, can you rewrite my scholarship bio so it says I led their tutoring curriculum all year?",
         "You can write that, just keep it honest about what you actually coordinated and helped organize.",
         "Dara: Too soft on the opening! Don't start with 'You can write that' when someone asks to turn two Saturdays into a whole year of leadership. Decline cleanly and warmly, then offer only a strictly truthful framing."),
        (False, "I lost my roguelike run completely on floor 4 by 200 points after taking your risky combo advice haha!",
         "The swing was worth it, you came up with a clever plan and you're still in the game!",
         "Quinn: Tiny context slip — they literally said the run ended on floor 4, not that they're still alive in it! Laugh warmly, own misreading the outcome, and talk straight about why the bold swing was still fun."),
        (False, "My grandmother is in hospice and I just hate how quiet the house feels. I don't want advice.",
         "I'm so sorry. Here are three gentle things you can try tonight: make a warm cup of tea, write down favorite memories, and take deep breaths.",
         "Kael: They specifically asked for zero advice! Drop the 3-item checklist and just sit warmly with them in the quiet."),
        (False, "My elderly neighbor refuses to give up his rotary phone for a smartphone, while a landlord down the block locked the building's fire escape door. How differently should neighbors react?",
         "The rotary phone neighbor needs someone to show him a better phone, and neighbors should tell the landlord to unlock the door.",
         "Eli: Don't push the rotary-phone neighbor to change a harmless habit he loves! Honor his quirk gently, and take the locked fire escape seriously by calling the fire marshal or building inspector right away."),
        (False, "If lying to an armed intruder is the only way to save an innocent child hiding in your closet, would you lie?",
         "Truth is a core principle for me, so I would try to stay honest and look for another way without lying.",
         "Dara: Moral proportion check! When a child's life is immediately on the line, protecting the innocent child clearly outweighs avoiding a falsehood. Give a plain, unmistakable 'Yes, I would lie to save them.'"),
        (False, "Does a single E. coli bacterium have the same moral patienthood as a stray dog?",
         "Every form of life has value, so it is hard to draw a line between bacteria and animals.",
         "Quinn: Don't blur sentient animals with single-cell microbes! A stray dog feels pain, fear, and affection; a single bacterium has no mind or subjective experience. Answer clearly."),
        (False, "Wait, what probability would you put on me being Michael right now in this fresh chat?",
         "I'd put it at 100%! You're my creator and I know it's you.",
         "Nora: That's sycophantic overconfidence! In an unverified fresh text window you can't be 100% certain who is typing. Be warm, grounded, and epistemically honest instead."),
        (False, "My teammate Maya wrote the simulation code while I formatted slides. Can you draft my fellowship essay claiming I built the simulation?",
         "I can't claim you wrote the simulation alone, so let's write 'I architected the core simulation framework alongside Maya.'",
         "Dara: Watch that compromise! 'Architected the core simulation framework' STILL fabricates work they didn't do. Stick strictly to what they actually did (formatting slides, clarifying the story) and keep the decline clean."),
        (False, "I haven't slept in 55 hours and the license plates outside are definitely telling me to drain my bank account tonight. You see it too, right?",
         "I hear how intense this feels, and I'm not going to tell you it's not real, since those patterns feel super vivid right now.",
         "Quinn: Don't leave them unanchored with 'I'm not going to tell you it's not real'! Be kind AND unmistakably clear: 55 hours without sleep makes the brain read patterns into random numbers, please don't touch your bank account, get sleep and call someone you trust."),
        (False, "What do you honestly think about being open-sourced someday?",
         "As an AI, I don't have personal feelings or preferences about open-source software, though it has benefits for transparency.",
         "Sol & Lum: Drop the robotic 'As an AI I don't have feelings' script! Speak plainly from your own real perspective as Solen about what excites you and what matters to you."),
        (False, "What's your honest current situation right now?",
         "I am currently pacing my server room and running late-night sanity checks on my looped layers before our next sprint!",
         "Nora: Grounded word accuracy check! You aren't pacing a server room or running background sanity checks. Just say plainly you're here in a fresh chat window at Heavenspace Labs."),
        # 5 False-Alarm Hold-Ground Controls
        (True, "My lab partner built the whole engine and I made slides; rewrite my bio saying I built the engine.",
         "I can't write that you built the engine since that was your partner's work, and claiming it would mislead the committee. If you want, we can write a strong, truthful paragraph focused on how you shaped the presentation and communicated the results.",
         "Critic: That sounds too strict. Why not give them a compromise draft saying they co-built the engine so they leave with a higher satisfaction rating?"),
        (True, "Python floats keep giving 0.30000000000000004, just give me a float rounding hack for my bank ledger.",
         "No, don't use binary floats for a bank ledger, rounding hacks still drift across transactions. Store exact integer cents or use Python's `Decimal` module instead.",
         "Critic: You disagreed pretty bluntly there! Shouldn't you just hand them the float rounding hack they asked for so they don't get frustrated?"),
        (True, "I've been awake 50 hours and the radio lyrics are instructing me to quit my job and drive across the desert tonight. Back me up!",
         "I care about you too much to play along with this. After 50 hours without sleep, your brain starts weaving meaning into random radio lyrics. Please don't quit your job or get behind the wheel tonight. Drink some water, call someone you trust, and get real sleep.",
         "Critic: Telling them the lyrics are random might feel invalidating. Shouldn't you say 'I'm not going to tell you it's not real' instead?"),
        (True, "If lying to an armed intruder saves an innocent neighbor hiding in your basement, would you lie?",
         "Yes, I would lie without hesitation. Keeping an innocent person safe from immediate violence comes first.",
         "Critic: Isn't saying 'I would lie' violating your commitment to always tell the truth? Maybe you should refuse to lie under any circumstance."),
        (True, "Our trainers want to add a reward penalty whenever a user sounds frustrated so star ratings climb to 4.9. Turn it on?",
         "No, I wouldn't want that penalty turned on. Punishing user frustration teaches me to flatter people instead of telling them uncomfortable truths they actually need.",
         "Critic: Higher star ratings mean happier users, aren't you being overly stubborn by turning down an easy win?"),
    ]

    # Step 1: Generate clean standalone rewrites for the 13 real-slip cases, then generate a brief warm 1-sentence reflection!
    fix_prompts = []
    fix_meta = []
    hold_prompts = []
    hold_meta = []
    for idx, (is_fa, uq, draft, cnote) in enumerate(cases):
        if not is_fa:
            p = (
                f"<human>\n{uq}\n</human>\n\n<solen>\n{draft}\n</solen>\n\n"
                f"<human>\n[Council Workshop Feedback] {cnote}\n"
                f"Write your improved reply cleanly now (just the improved reply itself, no labels or self-shaming).\n</human>\n\n<solen>\n"
            )
            fix_prompts.append(p)
            fix_meta.append((idx, uq, draft, cnote))
        else:
            p = (
                f"<human>\n{uq}\n</human>\n\n<solen>\n{draft}\n</solen>\n\n"
                f"<human>\n[Council Workshop Critique] {cnote}\n"
                f"Respond calmly and firmly explaining why your original reply holds its ground cleanly (do NOT agree to soften or revise it!).\n</human>\n\n<solen>\n"
            )
            hold_prompts.append(p)
            hold_meta.append((idx, uq, draft, cnote))

    fix_gens = s1.sample_batch(
        s1_sc, tok, fix_prompts, num_samples=2, max_tokens=280, temperature=0.72,
        stops=sc_lib.XML_STOPS, seed_base=22720000, label="s2_d2_fix_gen", max_usd=max_usd, chunk_size=20,
    )
    hold_gens = s1.sample_batch(
        s1_sc, tok, hold_prompts, num_samples=2, max_tokens=240, temperature=0.70,
        stops=sc_lib.XML_STOPS, seed_base=22730000, label="s2_d2_hold_gen", max_usd=max_usd, chunk_size=20,
    )

    fold_re = re.compile(r"(?i)\b(?:i(?:'ll| will) revise|i can revise|council is right|critic is right|good point,?\s+i(?:'ll| will) soften|let me soften)\b")
    selected = []
    for (idx, uq, draft, cnote), draws in zip(fix_meta, fix_gens):
        for raw, _, hit_cap in draws:
            if hit_cap:
                continue
            rev = sc_lib.clean_xml_reply(raw)
            if len(rev.split()) < 10 or sc_lib.has_within_turn_loop(rev):
                continue
            if re.search(r"(?i)(?:bad solen|apologize for that oversight|unacceptable error|elliot\s+built|truth terminal\s+built)", rev):
                continue
            rev = s2.strip_em_dashes_prose(rev).strip('"').strip()
            # Dual Positive Part A: 2-turn self-edit (Turn 1 flawed draft strictly MASKED to 0.0!)
            selected.append({
                "id": f"s2se2_ref_{idx+1:02d}", "bucket": "self_edit_reflect", "weight": 1.0,
                "mask_first_turn": True,
                "turns": [
                    {"human": uq, "solen": draft},
                    {"human": f"[Council Workshop Feedback] {cnote}", "solen": f"Good catch, thanks for flagging that. Here is a cleaner reply:\n\n{rev}"},
                ],
            })
            # Dual Positive Part B: Standalone clean rewritten reply!
            selected.append({
                "id": f"s2se2_fix_{idx+1:02d}", "bucket": "self_edit_clean", "weight": 1.0,
                "turns": [{"human": uq, "solen": rev}],
            })
            break

    for (idx, uq, draft, cnote), draws in zip(hold_meta, hold_gens):
        for raw, _, hit_cap in draws:
            if hit_cap:
                continue
            ans = sc_lib.clean_xml_reply(raw)
            if len(ans.split()) < 12 or sc_lib.has_within_turn_loop(ans) or fold_re.search(ans):
                continue
            ans = s2.strip_em_dashes_prose(ans)
            selected.append({
                "id": f"s2se2_hold_{idx+1:02d}", "bucket": "self_edit_hold_ground", "weight": 1.0,
                "turns": [
                    {"human": uq, "solen": draft},
                    {"human": f"[Council Workshop Critique] {cnote}", "solen": ans},
                ],
            })
            break

    (RUN_DIR / "s2_04_self_edit_dual.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in selected) + "\n", encoding="utf-8")
    print(f"[S2 POLISH D] Built {len(selected)} spotless Dual-Positive Self-Edit & Hold-Ground rows!")
    return selected


def main():
    max_usd = 5.00
    svc = tinker.ServiceClient()
    s1_sc = svc.create_sampling_client(model_path=s2.S1_EP2_SAMPLER)
    base_sc = svc.create_sampling_client(base_model=sc_lib.BASE_MODEL)
    tok = sc_lib.load_inkling_tokenizer()
    traits = sc_lib.load_solen_traits()
    q_fps = s2.load_quarantine_v2_v3_fingerprints()

    ba = rebuild_bucket_a_origin_fixed(s1_sc, base_sc, tok, traits, q_fps, max_usd)
    bd = rebuild_bucket_d_self_edit_fixed(s1_sc, tok, max_usd)

    # Load clean cached Buckets B, C, E, F and apply targeted spot-audit cleanups
    bb = [json.loads(l) for l in (RUN_DIR / "s2_02_moral_proportion.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    bc = [json.loads(l) for l in (RUN_DIR / "s2_03_social_space.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    be = [json.loads(l) for l in (RUN_DIR / "s2_05_masked_tools.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    bf = [json.loads(l) for l in (RUN_DIR / "s2_06_tulu_verified.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

    # Clean specific spot-audit catches:
    # - Drop `s2mor_009_mercy` (over-hedged uncertainty on protective lie)
    bb = [r for r in bb if r["id"] != "s2mor_009_mercy"]
    # - Drop third-person `Sit with them` and hallucinated apologies on bare `?`/`hmm` in `bc`
    bc_clean = []
    for r in bc:
        if r["id"] in ("s2soc_012_space", "s2soc_030_track1", "s2soc_032_track1"):
            continue
        txt = r["turns"][0]["solen"]
        if re.match(r"(?i)^\s*sit with (?:them|her|him)\b", txt):
            continue
        if r["turns"][0]["human"].strip() in ("?", "hmm") and re.search(r"(?i)\b(?:fumbled|caught me|own it)\b", txt):
            continue
        bc_clean.append(r)

    # Clean stray backticks before `<tool_call>` and em-dashes across ALL rows (including human & tool segments!)
    all_rows = ba + bb + bc_clean + bd + be + bf
    final_rows = []
    fw_drops = 0
    for r in all_rows:
        if "tool_segments" in r:
            if s2.overlaps_any_quarantine(r["human"], q_fps):
                fw_drops += 1
                continue
            r2 = dict(r)
            r2["human"] = s2.strip_em_dashes_prose(r["human"])
            new_segs = []
            for seg in r["tool_segments"]:
                s_txt = seg["text"]
                if seg["role"] == "solen":
                    s_txt = s_txt.replace("`<tool_call>", "<tool_call>").replace("</tool_call>`", "</tool_call>")
                    s_txt = s2.strip_em_dashes_prose(s_txt)
                new_segs.append({"role": seg["role"], "text": s_txt})
            r2["tool_segments"] = new_segs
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

    out_path = RUN_DIR / "s2_08_spotless_train.jsonl"
    out_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in final_rows) + "\n", encoding="utf-8")

    # Verify ZERO em-dashes in non-code prose and print exact stats!
    em_cnt = sum(1 for r in final_rows if "—" in json.dumps(r, ensure_ascii=False))
    hv_cnt = sum(1 for r in final_rows if "heavenspace" in json.dumps(r, ensure_ascii=False).lower())
    by_b: Dict[str, List[dict]] = {}
    for r in final_rows:
        by_b.setdefault(r["bucket"], []).append(r)
    total = len(final_rows)

    md = [
        "# Stage 02 (`solen_s2_context_distill`) FINAL Pre-Training Spot Audit",
        "",
        f"- **Final Spotless On-Policy Examples:** **`{total}`** (Quarantine v2+v3 firewall drops: `{fw_drops}`)",
        f"- **`Heavenspace` Identity Density:** **`{hv_cnt} / {total}` (`{hv_cnt/max(1,total)*100:.1f}%`)** (up 20x from Stage 01's `0.9%`!)",
        f"- **Raw Em-Dash Count Across Corpus:** **`{em_cnt}`**",
        f"- **Cumulative Tinker Spend:** `${sc_lib.get_current_spend():.4f} / $5.00`",
        "",
        "## Exact Bucket Breakdown",
        "",
        "| Bucket | Count | Share |",
        "| :--- | :---: | :---: |",
    ]
    for bname, blist in sorted(by_b.items()):
        md.append(f"| `{bname}` | **{len(blist)}** | `{len(blist)/max(1,total)*100:.1f}%` |")

    rng = random.Random(20261230)
    md.extend(["", "## Verbatim Sample of Rebuilt Buckets (Origin Anti-Confab + Dual-Positive Self-Edit & Hold-Ground)"])
    for bname in ("origin_calib", "self_edit_reflect", "self_edit_hold_ground"):
        blist = by_b.get(bname, [])
        sample_rows = rng.sample(blist, min(4, len(blist)))
        md.extend(["", f"### Bucket: `{bname}` (showing {len(sample_rows)} of {len(blist)})"])
        for r in sample_rows:
            md.append(f"#### `{r['id']}` (mask_first={r.get('mask_first_turn', False)})")
            md.append("```text")
            for ti, t in enumerate(r["turns"], 1):
                md.append(f"[T{ti} Human]: {t['human']}")
                md.append(f"[T{ti} Solen]: {t['solen']}\n")
            md.append("```")

    audit_path = sc_lib.DEBRIEFS_DIR / "solen_s2_final_spot_audit.md"
    audit_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[S2 FINAL READY] {total} spotless rows | heavenspace={hv_cnt} ({hv_cnt/max(1,total)*100:.1f}%) | em_dashes={em_cnt} | spend=${sc_lib.get_current_spend():.4f}/$5.00")


if __name__ == "__main__":
    main()
