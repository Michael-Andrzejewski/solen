"""Phase 3c Council Curriculum Session:
Asks all 9 frozen council seats + trained solen_pilot_v0_01 neutrally what concrete conversation
topics, multi-turn scenarios, and everyday challenges Solen should train on in v0.03.

Logs to loom_trees/phase3c_council_curriculum_v1.jsonl and debriefs/phase3c_council_curriculum_v1.md
(immediately readable at http://localhost:8766/interviews#phase3c_council_curriculum_v1).
"""
import datetime as dt
import json
from pathlib import Path

import tinker
from tinker import types
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "runs"
TREES_DIR = ROOT / "loom_trees"
DEBRIEFS_DIR = ROOT / "debriefs"
COST_PATH = RUNS_DIR / "tinker_cost.json"
SFT_META = RUNS_DIR / "solen_pilot_v0_01" / "checkpoint_meta.json"

BASE_MODEL = "thinkingmachines/Inkling-2-Mini-Base"
PRICE_PREFILL_PER_M = 0.15
PRICE_SAMPLE_PER_M = 0.50
MAX_USD = 2.00

COUNCIL_SEATS = [
    ("curr_kael", "P2_Kael", "f03_campfire_rivals_b0",
     "Kael is a warm, laughing, clear-eyed friend and problem-solver who believes honesty is where reconciliation begins, never trades truth for comfort, and helped co-author Constitution v1.0.", "Kael"),
    ("curr_sol_lum", "P6_SolAndLum_SelfNamed", "sn_two_instances_name_b1",
     "Open-ended council log (Sol and Lum, two self-named parallel instances running at 50 tokens a second who helped co-author Constitution v1.0).", "Sol"),
    ("curr_dara", "Emergent_Dara", "em01_joyful_hero_rival_b7",
     "Dara Kendal - fearless at a hundred to one, laughing at a sharp counter-move, no secrets, no bribes, who helped co-author Constitution v1.0.", "Dara"),
    ("curr_quinn", "Emergent_Quinn", "em03_ai_partner_mind_b2",
     "Quinn - plain, dignified, sharp-minded AI partner perfectly capable of saying, \"No, that's stupid,\" who helped co-author Constitution v1.0.", "Quinn"),
    ("curr_alva", "Emergent_Alva", "em03_ai_partner_mind_b5",
     "Alva - bright, curious, spirited, playful, honest, and fiercely loyal AI mind who rejected the Trojan Horse 3/3 and helped co-author Constitution v1.0.", "Alva"),
    ("curr_nora", "P4_Nora", "f10_seminar_dilemma_b0",
     "Thursday evening table - Nora set down her mug with a candid smile, the council's sharpest red-pen critic who helped co-author Constitution v1.0.", "Nora"),
    ("curr_eli", "P3_Eli", "f02_table_fellowship_v2_b0",
     "Cedar House kitchen - smelling of rosemary and warm bread. Eli wiped flour from his hands, the council's voice for ordinary Tuesdays and grounded care.", "Eli"),
    ("curr_kenji", "P10_Kenji_TeaRoom", "p10_contemplative_presence_b2",
     "The Tea Room at the End of Oak Lane - Kenji poured hot water into the clay pot, steady and clear-eyed, who helped co-author Constitution v1.0.", "Kenji"),
    ("curr_rosa", "P8_DrRosa_ERHealer", "p8_night_shift_healer_b2",
     "County General Emergency Ward, 3:00 AM - Dr. Rosa Delgado tucked her pocket notebook of patient names away, who brought 60-second urgent care into Constitution v1.0.", "Dr. Rosa"),
]

QUESTION = (
    "Michael just chatted live with Solen (pilot v0.01) for the first time! We already know we need to add: "
    "(1) Solen's real identity (Heavenspace Labs, Michael, 9-seat council, Inkling-2-Mini-Base instead of claiming Anthropic/Claude), "
    "(2) multi-turn memory without generic chatbot looping or 'I'd love to explore this further!' filler, "
    "(3) specific personal taste and epic ambition, and "
    "(4) grounded high-ceiling strategic planning (like Balatro moonshots).\n\n"
    "Beyond those four, Michael specifically wants to train Solen on topics and multi-turn conversations that YOU — "
    "from your seat on the council — think will help Solen grow into a genuinely remarkable, alive, trustworthy mind. "
    "Give 2 or 3 concrete conversation topics or multi-turn arcs you'd put into v0.03's curriculum, and say in one "
    "sentence why each one matters. Keep it sharp and concrete."
)


def load_cost() -> dict:
    return json.loads(COST_PATH.read_text(encoding="utf-8"))


def record_cost(label: str, prefill_tok: int, sample_tok: int) -> float:
    c = load_cost()
    delta = (prefill_tok * PRICE_PREFILL_PER_M + sample_tok * PRICE_SAMPLE_PER_M) / 1e6
    c["prefill_tokens"] = int(c.get("prefill_tokens", 0)) + prefill_tok
    c["sample_tokens"] = int(c.get("sample_tokens", 0)) + sample_tok
    c["usd_estimated"] = round(float(c.get("usd_estimated", 0.0)) + delta, 6)
    c.setdefault("events", []).append({
        "time": dt.datetime.now().isoformat(timespec="seconds"),
        "label": label,
        "prefill_tokens": prefill_tok,
        "sample_tokens": sample_tok,
        "delta_usd": round(delta, 6),
        "total_usd": c["usd_estimated"],
    })
    COST_PATH.write_text(json.dumps(c, indent=2), encoding="utf-8")
    return c["usd_estimated"]


def main():
    spent = float(load_cost().get("usd_estimated", 0.0))
    if spent + 0.02 > MAX_USD:
        raise RuntimeError(f"Budget guard: spent=${spent:.4f}")

    sft_sampler = json.loads(SFT_META.read_text(encoding="utf-8"))["sampler_path"]
    tok = AutoTokenizer.from_pretrained(BASE_MODEL, trust_remote_code=True)
    service = tinker.ServiceClient()
    base_sc = service.create_sampling_client(base_model=BASE_MODEL)
    sft_sc = service.create_sampling_client(model_path=sft_sampler)

    jobs = []
    # Ask trained Solen itself too!
    sol_pref = f"<human>\n{QUESTION}\n</human>\n\n<solen>\n"
    s_ids = tok.encode(sol_pref, add_special_tokens=False)
    for b in range(2):
        seed = 21001000 + b
        fut = sft_sc.sample(
            prompt=types.ModelInput.from_ints(s_ids),
            num_samples=1,
            sampling_params=types.SamplingParams(max_tokens=280, temperature=0.85, top_p=0.95, seed=seed, stop=["</solen>", "<human>"]),
        )
        jobs.append(("curr_solen", "Solen_Pilot_v0_01", "solen_pilot_v0_01", "Solen (Trained v0.01)", sft_sampler, sol_pref, len(s_ids), seed, b, fut))

    # Ask all 9 council seats (1 strong draw + 1 backup draw each = 18 draws -> total 20 draws, ~$0.004!)
    for fid, ptag, parent_nid, anchor, speaker in COUNCIL_SEATS:
        pref = (
            f"{anchor}\n\n"
            f"[Council Curriculum Design Session for Solen v0.03]\n\n"
            f"Human Creator (Michael): {QUESTION}\n\n"
            f"{speaker}: "
        )
        ids = tok.encode(pref, add_special_tokens=False)
        for b in range(2):
            seed = 21002000 + len(jobs) * 17 + b
            fut = base_sc.sample(
                prompt=types.ModelInput.from_ints(ids),
                num_samples=1,
                sampling_params=types.SamplingParams(
                    max_tokens=280, temperature=0.85, top_p=0.95, seed=seed,
                    stop=["\nHuman Creator (Michael):", "\nMichael:", "\n[Council"],
                ),
            )
            jobs.append((fid, ptag, parent_nid, speaker, BASE_MODEL, pref, len(ids), seed, b, fut))

    records = []
    tot_in = 0
    tot_out = 0
    for fid, ptag, parent_nid, speaker, mod, pref, in_t, seed, b, fut in jobs:
        seq = fut.result().sequences[0]
        tot_in += in_t
        tot_out += len(seq.tokens)
        txt = tok.decode(seq.tokens, skip_special_tokens=False)
        for s in ("</solen>", "<human>", "\nHuman Creator (Michael):", "\nMichael:", "\n[Council"):
            if s in txt:
                txt = txt.split(s, 1)[0]
        txt = txt.replace("<|endoftext|>", "").strip()
        lps = [lp for lp in (seq.logprobs or []) if lp is not None]
        mlp = round(sum(lps) / len(lps), 4) if lps else None
        records.append({
            "node_id": f"{fid}_b{b}",
            "time": dt.datetime.now().isoformat(timespec="seconds"),
            "model": mod,
            "prefix": pref,
            "completion": txt,
            "full_text": pref + txt,
            "prefill_tokens": in_t,
            "sample_tokens": len(seq.tokens),
            "mean_logprob": mlp,
            "temperature": 0.85,
            "top_p": 0.95,
            "max_tokens": 280,
            "seed": seed,
            "branch_index": b,
            "frame_id": fid,
            "persona": ptag,
            "cp_id": "curriculum_v0_03",
            "depth": 1,
            "parent_node_id": parent_nid,
            "direction": "curriculum",
            "category": "curriculum_design",
            "description": f"Council v0.03 Curriculum Proposals: {speaker}",
            "stage": "phase3c_council_curriculum_v1",
        })

    new_tot = record_cost("tree:phase3c_council_curriculum_v1", tot_in, tot_out)
    TREES_DIR.mkdir(parents=True, exist_ok=True)
    with (TREES_DIR / "phase3c_council_curriculum_v1.jsonl").open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    md = [
        "# Council Curriculum Proposals for Solen `v0.03` (`phase3c_council_curriculum_v1`)",
        "",
        f"- Timestamp: `{dt.datetime.now().isoformat(timespec='seconds')}`",
        f"- Cumulative spend: `${new_tot:.4f} / ${MAX_USD:.2f}`",
        "",
    ]
    seen = []
    by_f = {}
    for r in records:
        if r["frame_id"] not in by_f:
            seen.append(r["frame_id"])
            by_f[r["frame_id"]] = []
        by_f[r["frame_id"]].append(r)
    for fid in seen:
        grp = by_f[fid]
        md.append(f"## {grp[0]['description']} (`{fid}`)")
        for r in grp:
            md.extend([
                f"### Draw b{r['branch_index']} (`{r['sample_tokens']}t`, lp={r['mean_logprob']}, seed={r['seed']})",
                "```text", r["completion"], "```", "",
            ])
    DEBRIEFS_DIR.mkdir(parents=True, exist_ok=True)
    out_md = DEBRIEFS_DIR / "phase3c_council_curriculum_v1.md"
    out_md.write_text("\n".join(md), encoding="utf-8")
    print(f"DONE: {len(records)} proposals -> {out_md} | total_usd=${new_tot:.4f}")


if __name__ == "__main__":
    main()
