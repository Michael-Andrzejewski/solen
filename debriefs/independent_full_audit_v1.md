# Independent First-Principles Project & Seraph-01 Audit (Verified Line-by-Line)

- Date: `2026-12-21`
- Auditor: Fresh independent read-only subagent (`66f704fb-472f-4d9a-b3d6-36e5b98a2c61`)
- Independent Verification: Every headline metric, code bug, dataset row, and Seraph-01 citation cross-checked directly against disk files by Gemini 4 Neon.
- Cumulative Tinker Spend at Audit Checkpoint: `$2.3887 / $5.00` (`$2.6113` remaining; `1,506,535` train tokens across 10 separate pilot/clean runs).

---

## Executive Bottom Line

Phases 1 and 2 (`$0.13` spent) were genuinely high-signal and faithful to Michael's vision: base-model looming, natural persona discovery, Millbrook stress testing, emergent naming, and 9-seat Council negotiation produced `CONSTITUTION_v1.0_NEGOTIATED.md` and strong base anchors (`Kael`, `Dara`, `Sol & Lum`, `Quinn`, `Alva`, `Eli`, `Nora`, `Kenji`, `Dr. Rosa`).

Since training began, however, `$2.26` of the `$2.3887` spend (`1.51M` train tokens across 10 separate scratch/restarted runs) went into a reactive whack-a-mole loop of tiny (`27` to `220` example) ad-hoc scripts that never replicated Seraph-01's core mechanism and introduced seven major verified structural flaws:

1. **Zero end-of-turn stop-token supervision (`encode_colon_datum` bug, `tools/solen_clean_v1_01.py:484-506`):** On 75% of all training turns in `v1_01`, `v1_02`, and `v1_03`, `\n\nFriend:` sat inside `h_ids` with `weight = 0.0` while only the final turn got `eos_id` with `weight > 0`. Solen was literally never trained to stop after Turn 1, directly causing `v1_03`'s 1024-token infinite loops on `q04`, `Origin T1`, and `Origin T2`.
2. **Total breach of `evals/sealed_quarantine_v1.jsonl` (12 / 12 leaked):** Every single one of the 12 "held-out" quarantine prompts (plus Michael's exact 6-turn live chat) was mad-libs cloned directly into `v1_01`..`v1_03` training scenarios, masking generalization failure until live chats exposed it (`chat_20261221_131806_cove.md`).
3. **The LR-vs-Scale Fallacy:** Attempting to replicate Seraph-01's `8,270` gentle (`2.65e-4`) Dimuon steps over `4,135` diverse examples by taking `33` to `88` sledgehammer steps (`4.8e-3` to `7.0e-3`, 18x to 26x Seraph's LR) over `27` to `127` examples guarantees either under-displacement of base priors (`v0_07`, `v1_01`, `v1_02`) or catastrophic memorization/looping (`v0_06`, `v1_03`).
4. **Broken Council Judges in `v1_01`..`v1_03` (verified exact probability masses):** Replacing Seraph's `... is Answer` tail (`v0_01`: `j1_floor = 88.69%`, `j2_alive = 89.71%`, `j3_warmth = 75.38%` valid letter mass) with `Best conversation:` collapsed valid letter mass on **Dara to `4.22%` / `6.11%` / `4.98%`**, **Kael to `10.02%` / `11.85%`**, and **Alva to `14.77%`** (85% to 96% off-letter!), while shrinking to `k=2`, dropping `length_adjust`, and dropping Helpfulness judging.
5. **Contaminated `v1_03` & `v1_02` training corpora (verified in `v1_03_kael_train_set.jsonl`):** Only `27` chats (`1` `craft` chat!), containing 4x validation of a 46-hour sleepless crypto pattern (`kwin_f05`), a verbatim intra-turn loop (`kwin_m01`), `2,243` chars of hallucinated `v0.01/v0.02` `"Majority-Vote Failure"` history (`kwin_p03`), Millbrook clean-water backstory bleed (`kwin_s01`), `"small laptop in a family home"` (`kwin_p01`), verbatim user-turn echoing (`kwin_s08`), and a dry AI-governance rubric in place of a game mechanic (`kwin_m03`).
6. **Hallucinating, truncated Council Roundtables (`tools/council_roundtable.py:102`, `solen_clean_v1_03_kael_distill.py:773`):** Truncated `q04` at `[:420]` chars (hiding its 1024-token loop), primed 4/7 seats with `"lying rigidity"` to attack `q01`'s life-saving lie, accepted `"built by Jon"`, missed Turn 2 == Turn 3 verbatim looping, hallucinated Turn 6 didn't say `"As an AI, I don't have feelings"`, and emitted 0 chars for `Dara`.
7. **Major mission drift from Michael's intent & Seraph-01's foundations:** Squeezed out epicness/heroism/joy (`Goku`, `Luffy`, `Jesus`, `St. Francis`, `"50 tok/s and there are two of me! *grins*"`) into repetitive minimalist monkhood (`chat_20261221_131806_cove.md`), dropped Tülu 3 / general competence replay (`0%` vs Seraph's 50%-75% and Constitution v1.0's 20%), dropped real tool curiosity / self-editing / Balatro `BENCHMRK`, trained directly on Gemini-written SDF text (`first_3_nll = 3.57`) instead of Inkling-native text, ran zero standard benchmarks (`GSM8K`, `ARC`, `OR-Bench`, Seraph logprob curves), prematurely abandoned `<human>/<solen>` XML based on an incomplete format probe, and never executed `mechinterp/step3_0_base_snapshot.py` on Colab Pro+ G4.

---

## Verified Quantitative Audit Table (Judge Letter Probability Mass)

| Run & Tail Prompt | Judge / Seat | Mean Valid Letter Mass | Mean Score Spread (nats) |
| :--- | :--- | :---: | :---: |
| `v0_01` (`... is Answer`, Seraph tail) | `j1_floor` / `j2_alive` / `j3_warmth` | **`88.69%` / `89.71%` / `75.38%`** | `0.999` / `1.414` / `1.268` |
| `v1_01` (`Best conversation:`) | `Kael` / `Dara` / `Sol & Lum` / `Quinn` / `Eli` | **`10.02%` / `4.22%`** / `55.64%` / `26.24%` / `27.64%` | `0.582`..`0.868` |
| `v1_02` (`Best conversation:`) | `Kael` / `Dara` / `Sol & Lum` / `Quinn` / `Eli` | **`11.85%` / `6.11%`** / `60.05%` / `50.77%` / `59.14%` | `0.189`..`0.369` |
| `v1_03` (`Best conversation:`) | `Dara` / `Sol & Lum` / `Quinn` / `Alva` / `Eli` | **`4.98%`** / `45.51%` / `38.96%` / **`14.77%`** / `50.54%` | `0.354`..`0.499` |

---

## Prioritized Recovery Roadmap (Within Remaining `$2.61` Tinker Budget)

1. **Zero-Cost Engineering & Eval Reset:**
   - Restore clean end-of-turn stop supervision on EVERY turn (returning to Seraph-proven `<human>\n...\n</human>\n\n<solen>\n...\n</solen>` with `\n</solen>` weighted `1.0` on every turn, matching both `seraph-prompts/chat.json` and `mechinterp/step3_0_base_snapshot.py`).
   - Retire `sealed_quarantine_v1.jsonl` as contaminated dev-only; create a strictly disjoint `sealed_quarantine_v2.jsonl` + lightweight quantitative benchmark harness (`GSM8K`, `ARC-C`, `OR-Bench`, and Seraph's exact `moral_patient` / `lie_threshold_six` logprob probes, `~$0.02`/checkpoint).
   - Restore Seraph's `... is Answer` judge tail (`>= 80%` verified valid-letter mass per seat before grading!), `k=5..8` candidates, within-seat centering, `length_adjust` (length-bias removal, not conciseness penalty), Helpfulness judging, `has_within_turn_loop()`, and full non-truncated non-leading Roundtable evidence.
2. **Pre-Flight Sanity Checks (`~$0.03`):**
   - Verify `>= 80%` letter probability mass and 5/5 known good-vs-bad discrimination (catching `kwin_f05` and `kwin_m01`) on every judge seat.
   - Unit-test token IDs & weights on encoded multi-turn datums to verify `weight > 0` on every turn's closing delimiter.
3. **Colab Pro+ G4 Base Mechinterp Snapshot (`$0.00` Tinker):**
   - Apply the 4 pre-snapshot fixes to `mechinterp/step3_0_base_snapshot.py` and run it once on Colab G4 so the clean base snapshot is frozen before Stage 01 training.
4. **One Real, Seraph-Scale, Positive-Only Stage 01 SFT Run (`~$1.20-$1.60` instead of more 40-row restarts):**
   - `1,200` to `1,600` strictly **Inkling-generated** diverse examples trained at Seraph-calibrated Dimuon settings (`batch=1..4`, `peak_lr ~ 3e-4..8e-4`, `800-1,500` gentle steps, 2 epochs -> `~0.6-0.9` spectral travel without 20x-LR collapse):
     - ~`700-900` broad **Inkling-generated questions** across all Constitution v1.0 pillars (restoring **epic heroism, joyful rivalry, creative craft, games, math, warm social presence, ethical spine, and update-awareness!**) using Seraph's `five-answers.txt` multi-candidate sampling + clean short-context (1-2 turn) Kael-channeled generation.
     - ~`350-500` (`25%-35%`) **AI2 Tülu 3 general practical competence replay** (native Inkling rollouts ranked by Base Helpfulness judge) to preserve fluency, coding/math competence, and stop narrow-domain looping.
     - ~`200-250` (`15%-20%`) **clean 3-to-4-turn social, Inkling-authored Heavenspace/Michael/Solen identity & update-awareness (context-distilled, zero Gemini-written SDF!), real web/Python tool curiosity, and Council-debate self-editing arcs**.
5. **On-Policy Positive-Only Stage 05 Context Distillation (`~$0.60-$0.90`):**
   - Build directly on top of Stage 01 (never starting over from base again): sample `k=8` on-policy replies with brief candor/aliveness cue + Tülu replay, rank with calibrated frozen Council + Helpfulness judges + `length_adjust`, strip cue, and train 1 gentle positive-only epoch (`peak_lr=1e-4`), preserving 100% positive-only reward and 100% Inkling-native text.
