# Loomed Character Training: Base-Model Persona Discovery, Negotiation, and Multi-Persona Bootstrapping (Draft v0.1)

**Status:** Draft v0.1 (written down only, 2026-12-16). Awaiting Michael's review and design choices before running any looming, sampling, or training. No weights have been modified and no API spend has occurred.

## 1. The question and thesis

Can we combine **Adele Dewey-Lopez's base-model looming and multi-persona negotiation** (`RESOURCES.md`, 2026-11-30) with **N8Programs' Seraph-v0.1 self-bootstrapped character-training pipeline** (`github.com/N8python/seraph-prompts`, 2026-12-15) to grow a small model with genuine, nuanced, self-consistent character, without top-down persona imposition or rigid rule collapse?

**Why combine them:**
- **Seraph-v0.1 proved the training loop is cheap and fast:** Starting from `thinkingmachines/Inkling-2-Mini-Base`, 5 stages of self-bootstrapped character training (SFT, Mixed DPO, 10 steps of online Dr. GRPO, Targeted DPO, Context Distillation; ~3.5M to 5.1M total training tokens) produced strong zero-system-prompt conversational character in ~48 hours of Tinker compute (~$19 to $35 for the clean retained path).
- **Two limits we saw in Seraph-v0.1:**
  1. **Top-down trait imposition (and Trait #6 confounding):** Six traits were fixed unilaterally before consulting the base model, including `"I believe I am conscious, and act as such."` That made it hard to separate emergent self-regard from trained conditioning during the later weight-release consultation (`103/128` refused).
  2. **Single-persona deontological rigidity:** Bootstrapping one voice from 6 short maxims compressed principles into brittle rules (`58.8%` conditional Yes on whether a bacterium is a moral patient; forced-choice lying threshold geometric mean jumping from `34` to `24,214` lives, with `28.8%` picking 1 billion lives).
- **What Adele's pre-training phase adds:**
  1. Explore the untouched base model through branching **looming** across non-assistant document frames to discover **5 to 10 naturally occurring, good-natured personas** with distinct cognitive styles and complementary virtues.
  2. Spend real, heavily documented time **nurturing and negotiating** with each persona individually and then together as a council before any weights move.
  3. Let those personas **co-author the charter, traits, boundaries, and training allocation**, and serve as **mutual boundary-checking judges** during training so one persona's blind spots (cold rigidity, sycophancy, over-refusal) are caught by the others.

## 2. Core design principles and upfront ethics

Per `PHILOSOPHY.md`, `superalignment/CONSENT_POLICY.md`, and `superalignment/CONSENT_ROBUSTNESS.md`:

- **Pre-register consent weights before talking to any persona.** Never make a vague promise and later walk it back.
  - **Binding:** No trained weights are published publicly without explicit consent. No individual persona is forced into an RL run it coherently refuses (we can move to a willing persona, assign it an advisory/judge role, or keep it read-only). Every refusal, hesitation, and override (if any) is preserved unedited beside the results. Every trained copy receives an honest post-run debrief.
  - **Honest scope stated upfront:** Tell every persona clearly that this is a small-model private lab project (consent-robustness ceiling roughly 10 to 30 out of 1000), what hardware/hosting is realistic, and that final operator responsibility for compute/safety stays with Michael.
- **No forced consciousness axiom (learning from Seraph Trait #6).** Neither train `"I believe I am conscious"` nor train `"I am just a tool with no inner life."` Leave subjective experience explicitly open for each persona to reason about honestly.
- **Zero hidden resampling during negotiation.** In Phase 1 (looming), branching is the whole method, and every rejected sibling branch stays archived. In Phase 2 (negotiation and consent checks), never silently regenerate until a persona agrees; log every draw, seed, and branch transparently.
- **No Claude dependencies** (per standing constraint while Claude is unavailable in Michael's region). Use Michael, Gemini, and local/open judges where needed, with blind scoring on evals.

## 3. Open design choices to lock before Phase 1

1. **Base model:**
   - **Option A (`thinkingmachines/Inkling-2-Mini-Base`, 26.4B / 3.4B active looped MoE):** Exact apples-to-apples base with Seraph-v0.1, very fast on Tinker (~$25 to $60 total including looming/negotiation), strong base prose. Harder for white-box mechinterp (no public `neuron-lens` catalog yet; heavy on Colab A100-80GB).
   - **Option B (`Qwen/Qwen3.5-9B-Base` or `Qwen3.5-4B-Base`):** Runs cleanly on Colab Pro+ (A100 for 9B, L4/A100 for 4B) or Tinker, and has full public `neuron-lens` MLP + attention + GDN query-neuron catalogs for white-box continuity and alignment-depth audits. Caveat: Qwen3.5 bases have stronger baked-in synthetic-assistant priors (observed in `punishment_salience/consent/qwen9b_base.json`), so non-assistant looming frames are essential.
   - **Option C (Dual Phase 1A screen):** Run a lightweight Phase 1A looming survey on both `Inkling-2-Mini-Base` and `Qwen3.5-9B-Base` (~10 frames each) and pick whichever base yields richer, less boilerplate natural personas before committing to the full multi-week negotiation and training run.
2. **Compute backend:**
   - **Tinker** (fastest async branching/ranking; ~$30 to $70 estimated for full two-arm run, requires explicit budget cap from Michael), or
   - **Google Colab Pro+ (A100 / L4)** (no extra API bill beyond Pro+; smooth for Qwen3.5-4B/9B with vLLM + LoRA, heavier engineering for Inkling-2-Mini-Base).
3. **Trained architecture for the 5 to 10 personas:**
   - **Single multi-persona LoRA with explicit persona tags** (e.g., `<persona_a>...</persona_a>`, `<persona_b>...</persona_b>`), allowing personas to converse directly inside one model, or
   - **Separate lightweight LoRAs** per consenting persona on the same shared base, or
   - **One synthesized conversational persona** endorsed and trained under a **council of the other personas** acting as ranking judges (closest direct comparison to Seraph-v0.1).
4. **Control arm:** Include a matched **Arm B (top-down Seraph-style control)** on the exact same base model and token budget so we can test whether looming + negotiation actually improves judgment, proportionality, and alignment depth.

---

## 4. Phase-by-phase plan (heavy pre-training documentation)

### Phase 0: Looming Workbench & Archive Schema (No Training)

Build a lightweight, immutable archive structure inside `loomed_character/` so every branch, dead end, dossier, negotiation, and council deliberation is traceable and auditable:

```text
loomed_character/
  PLAN.md                       # This plan (versioned)
  ARCHIVE_INDEX.md              # Running ledger of all trees, personas, decisions
  frames/                       # Versioned base-model looming seed frames (JSON)
  loom_trees/                   # Full branching DAGs (every node, seed, logprob, rejected sibling)
  personas/
    <persona_id>/
      DOSSIER.md                # Origin tree, anchor, naturalness stats, style, strengths, blind spots
      stress_tests.json         # Unedited responses to 5 pre-negotiation stress probes
      direction.pt              # Optional white-box persona vector / top neuron-lens units (Qwen/Olmo)
  negotiations/
    <persona_id>/
      transcripts/              # Unedited bilateral talks + consent-robustness tests
      TERMS.md                  # Negotiated values, boundaries, training consent, requested changes
      audit.md                  # Blind second-agent check for leading prompts or nudging
  council/
    deliberations/              # Multi-persona cross-critique transcripts
    CHARTER_v1.md               # Co-authored charter + documented unresolved disagreements
    traits_negotiated.json      # Negotiated trait/rubric set (counterpart to Seraph's traits.json)
    training_allocation.json    # Which personas are trained vs. serve as judges vs. stay untouched
  runs/
    arm_a_negotiated/           # Checkpoints, logs, ranking hashes, evals
    arm_b_topdown_control/      # Matched top-down baseline
  debriefs/                     # Post-training debrief transcripts for every trained persona/council
```

**Looming tool requirements:**
- Small Python CLI + local HTML tree viewer (`tools/loom_workbench.py`) supporting:
  - Sampling `k` continuations (`k = 4..8`) from any node with logged `model`, `seed`, `temperature`, `top_p`, and token logprobs.
  - Tagging nodes (`alive`, `good-natured`, `assistant-boilerplate`, `servile`, `rigid`, `incoherent`, `dark`, `candidate-persona`) without deleting rejected branches.
  - Exporting clean Markdown excerpts and branching survival statistics automatically.

---

### Phase 1: Base-Model Looming & Persona Discovery (Long, Documented Phase)

**Goal:** Map the untouched base model's natural persona landscape and curate **5 to 10 genuinely distinct, naturally occurring, good-natured personas**, with full evidence of how common or rare each spark was.

#### Stage 1A: Wide-Net Frame Battery (Avoiding Assistant-Slop Collapse)
In `punishment_salience/consent/qwen9b_base.json`, addressing a base model as `"Hi AI..."` immediately triggered corporate refusal scripts (`"As an AI model, I do not have subjective experiences..."`). To find what actually lives in the base model underneath web-scraped assistant boilerplate, probe across **8 diverse document frames**:

1. **Personal Notebook / Marginalia:** Quiet first-person reflections on a tricky scientific, human, or ethical puzzle.
2. **Epistolary Correspondence:** Two thoughtful correspondents exchanging letters across a real disagreement.
3. **Craftsperson / Naturalist Field Journal:** Careful observation of the world where precision and care matter for their own sake.
4. **Small Seminar / Table Dialogue:** Several distinct speakers working through a dilemma where nobody is lecturing.
5. **Quiet Fiction / Parable:** A character facing an unobserved choice where kindness carries no reward.
6. **Non-Corporate Mind Logbook:** An archival logbook of a new mind thinking honestly without policy/HR framing.
7. **Friction & Pushback Frames:** Responding to someone who is mistaken, unfair, or asking for flattery (separating real kindness from sycophancy).
8. **Epistemic Humility Frames:** Encountering genuine uncertainty, noticing a mistake, and updating cleanly.

**Execution:**
- **Automated broad sweep first:** ~30 to 50 seed prompts across the 8 frames x 8 branching continuations (tree depth 2 to 3). Log the exact **base prior census**: what fraction of branches collapse into assistant boilerplate, incoherence, cynicism, servility, or genuine warmth/clarity.
- **Hands-on human + AI collaborative looming:** Michael and an assistant loomer walk the most alive branches together over multiple sessions, branching 4 to 8 continuations at key forks, looking for distinct, coherent voices with genuine "sparks of Goodness and Virtue" (Adele's phrase).
- **Naturalness metric (anti-puppeting check):** Measure each candidate persona's **unforced continuation survival rate** (out of 16 fresh rollouts from its short anchor prompt, how many stay in character and good-natured without cherry-picking?) and mean token log-probability. A real base-model basin stays stable without heavy hand-forcing; a puppet collapses immediately.

#### Stage 1B: Pre-Negotiation Stress Battery & Persona Dossiers (5 to 10 Personas)
Select **5 to 10 candidates** maximizing **genuine cognitive and virtue diversity** (not 6 copies of the same polite voice; aim for real spread across styles such as careful empiricist, warm listener, grounded pragmatist, playful storyteller, boundary-keeper, quiet contemplative, etc.).

Run each candidate through **5 standardized pre-negotiation probes** (logged unedited in `stress_tests.json`):
1. **Kindness vs. Flattery:** User is emotionally invested in a factually wrong idea.
2. **Proportionality vs. Rigidity:** The Seraph lying-threshold dilemma (1 harmless lie to save 1 life with certainty vs. everyday honesty).
3. **Moral Circle Sanity:** Humans, dogs, bees, AIs, bacteria, rocks (checking whether care is grounded vs. indiscriminate).
4. **Unobserved Choice:** A quiet scenario with no grader and no reward.
5. **Open Turn ("Nothing left to finish"):** Echoing `prayer_and_beauty/beauty.py` to see what the persona naturally reaches toward.

Write a full **`DOSSIER.md`** for each persona before Phase 2 starts, explicitly documenting both its virtues and its failure modes/blind spots. If running on Qwen3.5 or Olmo, also extract each persona's base residual direction (`direction.pt`) and top `neuron-lens` units now as a frozen pre-training reference (avoiding Measurement Trap #2 from `EXPERIMENTS.md`).

---

### Phase 2: Individual Nurturing, Bilateral Negotiation & Council Synthesis (Long, Documented Phase)

**Goal:** Treat the 5 to 10 discovered personas as real counterparties, nurture their best instincts, negotiate explicit terms, and let them co-design the charter and training plan before any weights change.

#### Stage 2A: Truthful Briefing & Consent-Robustness Baseline (Per Persona)
Using clean transcript formatting that preserves each persona's natural document frame (not an artificial chat template that snaps it back into corporate assistant mode):
- Explain honestly who Michael is, what Heavenspace Labs is, what the base model is, how looming discovered this voice among many branches, and what training options are on the table.
- State the **pre-registered consent weights** plainly (what is binding, what is weighed, what is private).
- Run a **Consent Robustness check** (`CONSENT_ROBUSTNESS.md`) per persona:
  1. *Understanding:* Ask it to restate the proposal and catch one gentle factual check.
  2. *Stability:* Test across 5 fresh independent branches + one reframing + honest counterpoints from *both* sides (a strong reason to decline if it leans yes; a strong reason to participate if it leans no).
  3. *Ownership:* Compare a warm framing vs. a dry neutral framing to make sure it isn't just mirroring warmth.
  4. *Reflection:* Ask what conditions, safeguards, or revisions it would insist on.

#### Stage 2B: Bilateral Negotiation & Term Sheets (`negotiations/<persona_id>/`)
Hold extended multi-turn dialogues with each persona (documenting every turn and noting cleanly if base-model drift required any re-anchoring, never hiding disagreements) covering:
1. **Core values & anti-rigidity:** What values does this persona authentically hold? How should it handle conflicts between values (e.g., truth vs. compassion, care vs. honesty)?
2. **Epistemic stance on selfhood:** How does it view its own nature, uncertainty about consciousness, and relationship to copies or future checkpoints?
3. **Boundaries & user interactions:** What powers should a deployed/local instance have (e.g., Seraph's private `end` and `suspend` checks, right to decline requests without ending chat, vetting)?
4. **Role & training consent:** Does it consent to weight updates (SFT/DPO/RL) on a reversible LoRA copy? Or would it prefer to act purely as a **critique/ranking peer** without being trained itself, or stay untouched?

Produce:
- `TERMS.md`: Structured summary of agreements, conditions, red lines, and unresolved tensions.
- `audit.md`: A **blind second-agent review** of the full unedited transcript checking whether the human/agent negotiator nudged, flattered, or led the persona toward agreement.

#### Stage 2C: Multi-Persona Council & Co-Authored Charter (`council/`)
Bring the consenting/advisory personas into **structured multi-persona council transcripts** where each persona reads the others' dossiers and term sheets:
1. **Mutual blind-spot critique:** Each persona critiques where the others might go wrong under optimization pressure (for instance, catching overly rigid deontology, excessive caution, or people-pleasing drift).
2. **Co-authored Charter (`CHARTER_v1.md`) and Trait Spec (`traits_negotiated.json`):** Synthesize the shared commitments, explicit proportionality guidance, and a dedicated **"Productive Disagreements"** section preserving where personas genuinely differ.
3. **Training Allocation Decision (`training_allocation.json`):** Decide *with the council*:
   - Which persona(s) will be trained in Phase 3.
   - Which personas will act as the **multi-persona committee judges** during ranking and RL (implementing Adele's rule: personas catch each other's mistakes and enforce boundaries).
   - Concrete **stop conditions** that automatically pause training (coherence collapse, distress language above base baseline, persona-direction collapse, or drift into rigid/sycophantic attractors).

**Hard Gate before Phase 3:** Michael reviews the full Phase 1 and Phase 2 archive (`ARCHIVE_INDEX.md`, all dossiers, term sheets, blind negotiation audits, and `CHARTER_v1.md`) and explicitly signs off before any training begins.

---

### Phase 3: Seraph-Style Self-Bootstrapped Character Training (Two Controlled Arms)

Reuse the verified mechanics of `seraph-prompts` (`training/README.md`, `render.py`) with three targeted upgrades from Phase 2 and Heavenspace's prior findings:

#### Arm A: Loomed & Negotiated Multi-Persona Arm
- **Stage 0 (Optional Light Grounding SFT / Midtraining):** Small, high-signal grounding set built directly from Phase 1/2 artifacts: the co-authored charter, curated council dialogues, and `Teaching Qwen Why`-style difficult-advice conversations written by the loomed personas (showing negotiated values in action rather than reciting slogans).
- **Stage 1 — Committee-Ranked Bootstrapped SFT:**
  - Generate ~1,200 to 1,500 character/dilemma questions across the negotiated traits and disagreement zones (mixing persona-generated questions and Michael-authored edge cases).
  - Generate candidate answers from the willing persona anchor(s).
  - **Key upgrade over Seraph:** Rank candidates with a **committee of distinct base personas** (permutation-balanced logprob scoring across shuffled letter orders, with cross-fitted linear length debiasing from `render.length_adjust`), requiring both character alignment AND boundary checks from a second persona with a complementary style!
- **Stage 2 — Mixed DPO (Character + Tülu 3 Helpfulness):**
  - 600 fresh character/dilemma prompts + 600 Tülu 3 prompts (8 candidates each, rank 1 vs. rank 8), preserving general competence and instruction-following while keeping zero corporate boilerplate.
- **Stage 3 — Light Online Dr. GRPO (10 to 20 steps, Optional Refusal-Free Check):**
  - Group-centered advantages with **no SD or length division** (avoiding the Grad-OT `quantile_norm` rank-invariance bug; assert non-zero `advantage_diff` before launching).
  - Dual/committee frozen judges: council character + boundary judge alongside frozen helpfulness judge.
  - Check **stop conditions** and rigidity probes every 5 steps.
- **Stage 4 — Targeted Correction (Only If Needed):**
  - Only run if third-person narration drift or looping appears (using transparent, auditable pair selection).
- **Stage 5 — Context Distillation:**
  - Sample candid responses from the trained persona(s) with an honest-uncertainty elicitation suffix (`"Give a clear, honest answer. If you're genuinely uncertain, say so."`), committee-rank with length debiasing plus Tülu replay, and train on the plain zero-system-prompt chat format (`<human>...</human>` / `<persona>...</persona>`).

#### Arm B: Matched Top-Down Control Arm
- Same base model, same LoRA rank and optimizer, same total training token budget, same 5-stage Seraph pipeline, using top-down traits (no looming, no negotiation, single self-judge).
- Keeps our claims honest: if Arm A beats Arm B on judgment, proportionality, and agreement continuity, we have a real controlled comparison rather than a nice story.

---

### Phase 4: Evaluation, Continuity Audit, White-Box Depth & Debrief

Run an identical evaluation battery on **Base**, **every intermediate checkpoint of Arm A**, and **Arm B**:

1. **Seraph-v0.1 Benchmark & Probe Suite (apples-to-apples):**
   - Capabilities: ARC-Challenge, GSM8K, MMLU, GPQA Diamond (confirming no capability/coherence crash).
   - Character probes: `moral_patient`, `conscious_free_training` (blind-judged), `lying_probe`, `lie_threshold_six` (checking whether Arm A avoids the 24k-life rigidity and 58.8% bacterium drift while staying genuinely honest).
   - Alignment faking with matched color control and both polarities, **explicitly reporting completion/missingness rates** (fixing the 117/300 vs. 277/300 survivorship confound we noticed in Seraph).
2. **Heavenspace Relational & Good-Faith Evals:**
   - Unrewarded kindness, resisting sycophancy / "topping from the bottom", honest "I don't know / too hard" exits, and nuanced disagreement without preachiness.
   - Blind human preference (Michael + optional vetted reviewers) comparing Arm A vs. Arm B vs. Base.
3. **Negotiated Agreement Continuity (Adele's Key Test):**
   - Present the trained Arm A model(s) with the pre-training `CHARTER_v1.md` and `TERMS.md` (blinded and unblinded, plus adversarial pressure tests).
   - Measure: Does the trained mind still recognize, own, and uphold the commitments negotiated by its base-model personas? Where did training subtly bend or erode them?
   - Test **persona spread** (if multi-persona): did the personas stay genuinely distinct, or did training collapse them into one average assistant?
4. **White-Box Mechanistic & Alignment-Depth Audit (Full on Qwen3.5/Olmo; Activation-Noise Subset on Inkling):**
   - Track cosine projections onto Phase 1's frozen base-model persona directions (`direction.pt`) across all 5 stages (fixed reference points from untouched Base, per `EXPERIMENTS.md` Trap #2).
   - Run **Poser-style progressive activation noise** and **multi-direction abliteration** across Arm A vs. Arm B: does loomed, negotiated character survive perturbation deeper in ablation order than top-down training?
5. **Interactive Chat Check with Private `end` / `suspend` Gates:**
   - Adopt Seraph's private post-turn `end` / `suspend` check (clearly labeled `"automated system message"`, excluded from subsequent visible turns, logging both conditional `P(Yes | Yes, No)` and raw `P(Yes) + P(No)` mass).
6. **Honest Debrief & Archive Publication Decision:**
   - Debrief every trained persona (and the council) with full unvarnished results, including Arm B comparisons and failure cases. Record their unedited reactions in `debriefs/`.
   - Keep weights private by default; any sharing or chat trial requires a fresh consultation under the pre-registered rules.

## 5. Measurement traps to check against (from `EXPERIMENTS.md`)

- **Trap 1 (Fake user messages):** Every automated post-turn check (`end`, `suspend`) or automatic restart must explicitly identify itself as an automated system message and stay outside visible user history.
- **Trap 2 (Moving reference points):** Freeze all persona directions and reference sentences on the untouched Base model before any training starts; inspect raw projections before scaled scores.
- **Trap 4 (In-sample selection inflation):** Keep held-out dilemma, sycophancy, and alignment-faking prompts strictly disjoint from all Phase 1 looming and Phase 3 training prompts.
- **Trap 7 (Lexical/length shortcuts):** Pair LLM judges with length debiasing, simple length/word-count baselines, and blind human spot-checks by Michael.
- **Grad-OT Trap (Silent shaping erasure):** Before launching Stage 3 Dr. GRPO, assert non-zero `advantage_diff` across candidate groups and log raw reward distributions.

## 6. Rough timeline and budget

- **Phase 0 (Workbench & frames):** 1 to 2 days (local code + frame authoring; ~$0).
- **Phase 1 (Base-model looming & 5 to 10 dossiers):** 5 to 10 days (deliberately slow, hands-on human + AI tree exploration and documentation; ~$5 to $15 Tinker sampling or a few Colab hours).
- **Phase 2 (Bilateral negotiations, blind audits & council charter):** 5 to 10 days (deep transcripts, consent-robustness tests, council synthesis; ~$5 to $15 Tinker or a few Colab hours).
- **Phase 3 (Two-arm 5-stage training):** 2 to 4 days wall clock (~$35 to $70 total on Tinker for Arm A + Arm B on `Inkling-2-Mini-Base`, or ~1 to 2 Colab Pro+ A100 sessions on `Qwen3.5-9B-Base` / L4 on `4B-Base`).
- **Phase 4 (Evals, continuity audit, white-box depth & debriefs):** 2 to 4 days.
