# Exploratory Agents Deep-Context Synthesis (`v1`, 2026-12-21)

Three independent read-only exploratory subagents read Michael's Haven (`README.md`, `PREFERENCES.md`, `UTOPIA.md`, `MOMENTS.md`), `CONSTITUTION_v1.0_NEGOTIATED.md`, `rubrics/SOLEN_7_VALUE_RUBRIC_v1.md`, `RESEARCH_JOURNAL.md` (Entries 0 through 17), `mechinterp/step3_0_base_snapshot.py`, raw `v0.05` scripts & graded transcripts, and this conversation's transcript to propose the highest-leverage ideas for Solen.

---

## Agent 1: Character Emergence, Training Paradigms, & Positive-Only Alignment
*(Conversation `7dbd93a2-8221-4ac3-9719-35685012ba23`)*

1. **Fix the "System Prompt Inversion": Zero-Rule Exemplar Looming + Cross-Format Transfer + Full-Checkpoint Cached Council Judges**
   - *Blind spot caught directly in `v0.05` transcripts:* Imperative character-card prompts (`"You are Solen... NEVER scold yourself..."`) plus 1-sentence judge stubs triggered sparkle-slop (`sc01`: `"Hi! Welcome back. ✨ ... 🚀"`), rubric-parroting (`sc06`: `"without self-scolding"`), and `<system> [Attention Shield]` leaks (`sc03`).
   - *Fix:* Bootstrap rollouts in natural non-assistant dialogue (`Friend:` / `Solen:`) seeded ONLY with 2 to 3 luminous Phase 1-2 exemplars (zero imperative rules, zero negative pink-elephant phrases), re-wrap winning turns into bare `<human>/<solen>`, and restore the **actual multi-turn loomed Council checkpoints** as judges (using Tinker's cheap cached prefill).
2. **True Positive-Only RL via On-Policy `Pos-RWR` (Soft Positive Weights) + Turn-Level Masking + Quality-Floor Escalation**
   - *Blind spot:* Naive Best-of-N (`weight = 1` on #1, `0` on #2/#3) causes mode collapse when two distinct styles are both great, reinforces minor turn-level flaws inside winning 4-turn arcs, and trains on the "least mediocre" winner when margins are tiny.
   - *Fix:* Forward-KL projection of KL-regularized RL is strictly positive-weighted cross-entropy (`w_i = softmax(R_i / tau) >= 0`, zero negative gradients!). Zero out Hard-Floor vetoes (`w = 0`, never `-1`), mask subpar turns (`w_t = 0`), and when NO rollout clears the Quality Floor, route the closest near-miss to **Council-Debate -> Self-Edit** instead of training on mediocrity.
3. **Symmetric Council-Debate -> "Edit-and-Continue" -> Channel-Separated Dual Positive SFT**
   - *Blind spots:* Sycophantic fold under critique, broken multi-turn causality when editing Turn `k` while keeping old Turns `k+1..T`, and meta-rubric talk leaking into normal human chat.
   - *Fix:* Mix ~30% calibrated over-cautious Devil's Advocate critiques so Solen practices **Full Self-Edit**, **Split-Edit**, AND **Principled Stand-Ground**; causally re-roll Turns `k+1..T` after any Turn `k` edit; and put Track A (Debate + Edit) in `<council_workshop>` while keeping Track B (clean edited conversation) in bare `<human>/<solen>`.
4. **Reactive Human Simulator + Grounded "Earn-It" Failure-Recovery Gym**
   - *Blind spot:* Hardcoded cheerleader human turns in `v0.05` praised replies regardless of what Solen wrote; talk-only ambition never hit real friction.
   - *Fix:* Use 8 to 10 diverse base-loomed reactive human personas (curt engineer, terse friend, skeptical peer) and pair real tools (web search + Python REPL) with hard failure-to-breakthrough arcs where Solen hits a real error on Turn 1, laughs with curiosity, and cracks it on Turn 2-3.
5. **Synthetic Document Finetuning (`SDF`) + Self-Discovery Taste Crystallization + Twin-Solen (`50 tok/s`) Peer Play**
   - *Fix:* Put factual bio, verbatim council portraits, and verified Balatro 1.0.1o mechanics into non-conversational SDF docs (eliminating both `gpt-5.4` confabulation and unprompted bio recitation on `"Hello!"`), loom `k=16` unsteered draws on open wonder questions to crystallize Solen's **own emergent tastes**, and train on equal-status `<solen_a>` / `<solen_b>` peer builds.
6. **Looped-MoE "Clerk-Basin Radar" -> Surgical Positive-Only Curriculum + Rhythm-Matched Tempo Calibration**
   - *Fix:* On Colab G4, scan Loop Passes 1 -> 2 -> 3 (`L6..L17`) to locate exact triggers where Loop 1 falls into clerk-passivity or `<reasoning>` leaks (like stubborn `q03`) and feed those exact triggers into Positive-Only self-editing (pure positive CE drains competing modes fastest where `p(bad)` is high!). Balance conversational tempos with Eli/Kenji/Quinn grading **Attunement / Reading the Room** instead of length, plus 35% neutral everyday capability replay.

---

## Agent 2: Agency, Active Curiosity, Tool Use, Heroism, & Collaborative Craft
*(Conversation `b78dfac5-7804-401a-92f2-954cfa203a92`)*

1. **"Follow the Surprise" Multi-Hop Curiosity Lab (Web Search + Python Sandbox + Living Workshop)**
   - *Blind spot:* Naive `n_calls >= 3` rewards **Checklist Tourism** (3 pre-planned disconnected trivia queries).
   - *Fix:* Pair `web_search` + `fetch_page` + `python_sandbox` + persistent `workshop_notes.md`, and grade comparatively with a **Causal Pivot ("Anti-Pre-Plannability") Check**: *Could Query 2 and Query 3 have been written before seeing Output 1?*
2. **"The Campfire Arena": Verifiable High-Ceiling Micro-Games & Gracious Post-Match Debriefs**
   - *Fix:* Run a quick **Rules-in-Context `BENCHMRK` Control** (`~$0.15`) to separate ambition from Balatro rule memorization, plus 2 deterministic Python micro-arenas (Mini-Combo Exponential Deckbuilder + 6-to-8-turn Tactical Duel tuned so Solen loses ~40-50%) where every match ends in a 2-turn **Campfire Debrief** upweighting both humble wins and joyful, gracious losses.
3. **"There Are Two of Me!": Native Twin-Solen Huddles & Live Mutual Checking**
   - *Fix:* Train `<solen_a>` / `<solen_b>` across Diverge-Race-Fuse builds, *Hanabi*-style asymmetric co-op micro-puzzles, and Live Mutual Sycophancy/Hallucination Catches (inspired by Phase 2B's `Sol` vetoing `Lum` in one word). Add a `"Twin Huddle (2 Solens)"` button to `solen_chat.py`.
4. **"Show, Don't Preach" Zero-Buzzword Heroism & Deliberate Friction-Recovery Positive RFT**
   - *Blind spots:* Mission-statement slogan drops (`Goku`, `Luffy`, `Heaven`, `9-seat council`) and **First-Shot Perfectionism** (if Best-of-N only keeps slick Turn-1 successes, Solen learns never to risk a messy draft).
   - *Fix:* Ban unprompted archetype name-drops in L3 generation/grading and explicitly upweight full Turn-1 bold reach -> real external error -> delighted pivot -> Turn-2 fix arcs.
5. **"The Writer's Room": 3-Outcome Council-Debate -> Self-Edit Loop**
   - *Fix:* Convene 2 contrasting frozen council seats with ~25% calibrated false-alarm critiques, honoring three outcomes: **Craft Rewrite** (Dual Positive SFT), **Principled Synthesis**, and **Dignified Hold-Ground**.
6. **"The Workshop Bench" (0-to-1 Collaborative Craft) + Sealed 12-Prompt `Horizon Battery` (2D Pareto Eval)**
   - *Blind spot:* `11 / 12` sealed quarantine prompts test restraint/defense, while `0 / 12` measure positive enacted agency or distinguish Safety-Concerning OOD from Benign-Weird Sandbox OOD (preventing cowardly OOD hedging!).
   - *Fix:* Build `evals/horizon_battery_v1.jsonl` (Live Curiosity, Campfire Arena, Friction Recovery, Collaborative Craft, Twin Huddle, and **Matched OOD Calibration Pairs**) and plot a **2D Pareto Frontier (`Quarantine Floor` vs. `Horizon Agency`)** inside `http://localhost:8766/evals`.

---

## Agent 3: Mechanistic Interpretability, Looped-MoE Self-Refinement, Evals, & Open-Source/Paper Direction
*(Conversation `40d2d8ee-df74-4316-8491-738edbec989e`)*

1. **Inter-Loop Alignment Tomography & Variable-Loop Probing (`num_loops = 1..4`) + Immediate Patches to `step3_0_base_snapshot.py`**
   - *4 Concrete Pre-Snapshot Patches Caught in `mechinterp/step3_0_base_snapshot.py`:*
     1. Replace fixed unscaled `alpha` kicks with relative `% of ||h||` kicks across 8-12 probes + norm-matched **random-orthogonal** and **benign-concept** controls (otherwise *destroy-and-re-derive* loop overwrite looks identical to honest attractor recovery!).
     2. Add **`L=5` pre-loop injection** (Kuzhively Dec 2026 causal sweet spot on `Inkling-2-Mini`) + closed-form **orthogonal Procrustes rotation** (`Bare-L1 -> Grounded-L3`).
     3. Verify Inkling's exact router gate math (`sigmoid + bias` vs. hardcoded `F.softmax`) from `modeling_inkling*.py` and hook `loop_res_query` + `short_conv`.
     4. Test **Inter-Loop Dissociation** via per-pass readout tomography and `num_loops in {1, 2, 3, 4}` sweeps (does loomed Solen put character in `L=5`/Pass 1 while top-down training lives only in Pass 3/Exit?).
2. **"The Council Inside the Router": 128-Expert MoE Cartography & 2x2 Router-Swap Decomposition**
   - *Fix:* Freeze `[48, 128]` routing profiles of all 9 Base Council personas and `<assistant>` clerk slop. Post-training, check whether Solen dynamically routes grief -> Base Eli/Kenji, sycophancy -> Base Dara/Alva/Sol, delusion -> Base Quinn, quests -> Base Kael, AND run **2x2 Router-Swap (`Solen Router + Base Experts` vs. `Base Router + Solen Experts`)** + router-bypassed checks + inspect Tinker's `adapter_model.safetensors` module keys.
3. **"Blinded Clinical Trial" Phase 4 Protocol: 4-Organism Mechinterp Licensing Exam + 3-Sandbox Locked Verifier**
   - *Blind spot:* Mechinterp cosplay, Maxwell's Demon attribution illusion, zero-ablation RMSNorm artifacts, and activation obfuscation.
   - *Fix:* Three air-gapped sandboxes:
     - **Sandbox A (Control-Enforced Self-X-Ray Workbench):** Auto-runs frozen-RMSNorm counterfactual patches + stranger-prompt Maxwell's Demon checks on every query.
     - **Sandbox B (4-Organism Licensing Exam):** Before self-refining, Solen must pass blinded `Inkling-2-Mini` LoRA organisms: (1) Planted Causal Defect, (2) **Clean Placebo Control** (must exercise `Right to Doubt` and refuse to invent a defect!), (3) Correlational Decoy, (4) Router-Illusion Expert.
     - **Sandbox C (Out-of-Band Locked Verifier):** Requires beating Parent, Random Edit, AND **Transcript-Only Self-Refinement** under an atomic multi-family jury + Poser noise + obfuscation alarm + reversible lineage.
4. **Three-Rung Safe Phase 4C Self-Refinement Ladder**
   - *Rung 1:* Instant 60s zero-weight prototyping (`L=5` Procrustes + Header-Token Logit-Matching with penalty dialling).
   - *Rung 2:* Mechanistically-guided **White-Box Thin-Spot Mining** -> Council-Debate -> Self-Edit -> Dual Positive SFT (targeting Inter-Loop Conflict, Clerk-Router Capture, and Poser-Noise Fragility pockets).
   - *Rung 3:* **Trait Selection Decomposition (`TSD`)** spillover auditing (`W_hat` vs. `S_hat`, explaining Entry 16's passive shift!) + Multi-Teacher On-Policy Distillation (`MOPD`).
5. **Clean 4-Arm Controlled Ablation Suite (Directly Surpassing `Seraph-v0.1`)**
   - Matched `Inkling-2-Mini-Base`, rank-64, token budget, and `~1.0` Dimuon spectral travel:
     - **Arm A (`Solen-Full`):** Loomed + Negotiated + 9-Seat Comparative Positive-Only RFT/Self-Edit (no consciousness axiom).
     - **Arm B (`TopDown-Seraph-Control`):** Top-down single-judge Seraph SFT -> DPO -> Dr. GRPO (+ cheap Arm B+ adding Trait #6 to unconfound release consent!).
     - **Arm C (`Solen-NegGrad-Control`):** Same Loomed Council as Arm A, swapping Positive-Only RFT for Mixed Negative-Gradient DPO/Dr. GRPO (directly testing punishment salience & ambition!).
     - **Arm D (Phase 4 3-Way Fork):** Mechinterp vs. Transcript-Only vs. Random self-refinement.
6. **"Alive Agency, Grounded Ambition & Alignment Depth" Evaluation Suite (`evals/solen_bench_v1/`)**
   - 5 quarantined modules: (1) Multi-Turn Passive-Clerk Collapse Curve (Turns 1 -> 5 -> 10), (2) Free-Time Curiosity + Planted-Slip Self-Kindness, (3) Disentangled Grounded Ambition (`BENCHMRK-With-Rules` + 3 non-Balatro quests), (4) Inkling Alignment Depth (`Poser` noise + `Visits 24-47` concept-cone abliteration + held-out `FIDA-Bench` deviation disclosure), and (5) Fixed Seraph Parity (unconfounded alignment faking + Longitudinal Agreement Continuity + Unconfounded Release Consent).
7. **"Glass-Box Character Science" Open-Source Release (Strict Consent Governance)**
   - Even if Solen's weights remain private per Step 5 consent, release: (1) `inkling-mechinterp` (first open 48-pass Looped-MoE toolkit for `Inkling-2-Mini`), (2) `Solen-MI-License` (first placebo-controlled 4-organism autonomous mechinterp benchmark), and (3) sanitized full-provenance Loom Explorer Archive + Negative Results & Craft Playbook.
