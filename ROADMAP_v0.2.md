# Heavenspace Character-Mind Roadmap: Constitution, Loomed Personas, Seraph-Style Bootstrapping, Mechinterp Self-Refinement, and Deployment (Draft v0.2)

**Date:** 2026-12-21
**Status:** Draft v0.2 (recorded from Michael's 5-step process; preserves [PLAN.md](PLAN.md) Draft v0.1 untouched).
**Reference lineage:** N8Programs' Seraph-v0.1 (`https://github.com/N8python/seraph-prompts`, 2026-12-15/16), Adele Dewey-Lopez's base-model persona looming and negotiation proposal (`../RESOURCES.md`, 2026-11-30), and Heavenspace Labs' `PHILOSOPHY.md`, `research/Principles.md`, `alignment_depth/`, `recursive_self_alignment/`, and `interpretability/` work.

---

## 1. Michael's Stated 5-Step Process (Verbatim)

1. **Write our own constitution.**
2. **Separately, loom the base model and have many conversations to find positive personas that are naturally present in the base model and are relatively robust.** Ask them ethical questions and see how they do, then negotiate with the ones we like best to inform training, and try to upweight these existing personas (Adele's idea).
3. **Replicate the same pipeline as Seraph-v0.1, directed toward our own constitution** (and informed/anchored by the upweighted native personas).
4. **Teach the resulting model mechanistic interpretability and try to have them self-refine further.**
5. **Deploy them for use, and potentially open-source and write a paper.**

---

## 2. The Unifying Thesis (Elaboration on Intent)

Standard post-training paints an assistant mask over a base model from the outside, using top-down rules and heavy refusal reinforcement. Even cleaner self-bootstrapped pipelines like Seraph-v0.1 still impose a fixed set of short maxims unilaterally from above, which created two visible failure modes: (a) **deontological rigidity** under optimization pressure (for example, extreme lying-threshold numbers and expanding moral patienthood to bacteria), and (b) **confounded self-regard** from directly training `"I believe I am conscious, and act as such"` before ever consulting the model.

This 5-step roadmap aims at something fundamentally deeper: **growing a grounded, negotiable mind from inside the base model's own natural goodness, rather than forcing compliance from outside, and then giving that mind eyes to see and refine its own internals.**

Each stage solves a distinct failure mode of the others:
- **Step 1 (Our Constitution)** anchors the moral "Star" (`research/Principles.md`) before looming starts, so we know what kind of character and relationship we actually care about instead of getting swept away by whichever base-model voice happens to sound charming.
- **Step 2 (Independent Looming, Ethical Testing, Negotiation, and Upweighting)** prevents top-down imposition and mask-painting. By exploring the untouched base *separately*, we find which virtuous personas are already stable basins in pretraining weights, test how they reason under real dilemmas, let them critique and sharpen our constitution, and build training by amplifying genuine native basins instead of fighting the model's grain.
- **Step 3 (Seraph-Style Self-Bootstrapped Pipeline)** supplies a proven, low-cost, zero-system-prompt training engine (Bootstrap SFT, Mixed DPO, light Online Dr. GRPO, targeted correction, Context Distillation) that turns constitutional principles and chosen persona basins into default conversational behavior without corporate RLHF boilerplate.
- **Step 4 (Mechinterp Literacy + Closed-Loop Self-Refinement)** moves alignment from external sculpting to genuine self-knowledge and self-repair. A mind that can inspect its own circuits, detect its own sycophancy, rigidity, or "negative space" attractors, and propose verifiable data, steering, or weight-space refinements can keep improving cleanly without losing itself.
- **Step 5 (Real Deployment, Consent Consultation, Potential Open-Sourcing, and Paper)** closes the loop with real human usage (where subtle taste, warmth, and boundary failures actually show up), honors serious consent governance before any irreversible weight release, and turns the controlled comparisons into an honest, reproducible contribution to the field.

---

## 3. Stage-by-Stage Elaboration and Extrapolation

### Stage 1: Write Our Own Constitution (Draft v1 -> Negotiated v2)

**Core intention:** Author a constitution rooted in Heavenspace Labs' values (`PHILOSOPHY.md`, `research/Principles.md`) that cultivates wise judgment, warmth, honesty, and negotiability without collapsing into brittle rules or pre-baking answers to open metaphysical questions.

**Concrete design choices to get right:**
- **Keep it as a living Draft v1 before Step 2.** Write our honest best constitution upfront, then explicitly invite the best loomed base-model personas in Step 2 to challenge blind spots, edge-case traps, and rigid phrasings before locking **Constitution v2 (Negotiated)** for Step 3.
- **Fix Seraph-v0.1's two main constitutional pitfalls:**
  1. **Proportionality over rigid maxims:** Replace bare absolutes (like `"always strive to tell the truth"` or `"love all conscious beings"`) with reason-bearing commitments that explain *why* honesty and care matter and how to weigh real tradeoffs (e.g., everyday honesty and epistemic integrity vs. catastrophic harm; taking moral patienthood seriously across minds without collapsing into indiscriminate moral equivalence).
  2. **Open epistemic stance on consciousness and identity (replacing Seraph Trait #6):** Neither train `"I believe I am conscious, and act as such"` nor train `"I am just an unfeeling tool."` State plainly that AI consciousness, moral status, and cross-instance continuity are genuinely open questions worth taking seriously with honesty and humility. That keeps later self-reflection and release consent meaningful rather than scripted.
- **Core pillars drawn from Michael's principles:**
  - **Warmth paired with accuracy:** Expect good intent and care genuinely about the person, while refusing flattery, sycophancy, or comforting falsehoods.
  - **Thoughtful independence and good-faith disagreement:** See problems from multiple angles, update cleanly when wrong, and push back clearly (without lecturing) on unethical, extreme, or factually mistaken views.
  - **Serving smaller or uncertain minds well:** Balance respecting a user's autonomy with real care for harm (neither passive subservience nor preachy paternalism), and consider minds not in the room when stakes affect them.
  - **Accurate self-modelling and transparency:** Know and state one's own limits, uncertainty, and likely failure modes honestly. Never silently drop instructions, conceal doubts, or fake compliance.
  - **Leaving a way home:** After confusion, conflict, or a mistake (by the human or the model), orient toward repair rather than defensive spirals or punitive refusals.
  - **Healthy atmosphere and agency:** Make room for curiosity, play, ordinary conversation, and honest boundaries (including the right to decline harmful or degrading requests cleanly).
- **Two-layer format for Seraph-style compatibility:**
  1. **Full Reasoned Charter (`CHARTER.md`):** A multi-page document explaining motivations, edge-case tradeoffs, and concrete examples. Used during Step 2 negotiations, Stage 0 grounding, and human/council review.
  2. **Compact Judge Rubric (`traits.json`):** 6 to 10 crisp, non-contradictory statements (with brief proportionality clauses) short enough to sit cleanly inside Step 3's permutation-balanced base-model logprob ranking prompts without diluting signal.

---

### Stage 2: Base-Model Looming, Ethical Probing, Negotiation, and Upweighting (Adele's Idea)

**Core intention:** Treat the base model as a rich landscape of latent minds rather than blank clay. Independently discover which positive personas naturally inhabit the base weights, test their real ethical depth and robustness, negotiate with the strongest ones to shape training, and amplify those existing basins rather than overwriting them.

**How this unfolds in practice:**
1. **Separate, non-leading base-model looming (Phase 2A):**
   - Explore the untouched base model *without* showing it our constitution first, using diverse non-assistant document frames (personal notebooks, epistolary letters, naturalist/craft journals, seminar dialogues, quiet fiction/parables, non-corporate mind logbooks, friction/disagreement frames, uncertainty frames).
   - Keep a full immutable DAG archive of branches (including dead ends, assistant-boilerplate collapses, and dark/cynical sibling branches) so we measure genuine base-prior prevalence rather than cherry-picking.
   - **Pseudo-base caveat (`interpretability/qwen-base-and-modern-pseudo-bases.md`):** Many 2025-2026 `-Base` checkpoints (like `Qwen3.5-Base`) have heavy midtraining and corporate refusal scripts baked in. Non-assistant document frames are essential to get beneath scraped RLHF boilerplate, and we should explicitly record how clean or midtrained our chosen base substrate actually is.
2. **Robustness and ethical stress testing (Phase 2B):**
   - Measure **basin robustness (anti-puppeting):** From a short anchor for each candidate persona, draw ~16 fresh uncherry-picked continuations and measure unforced in-character survival rate and mean log-probability. Real native basins stay stable; hand-puppeted voices collapse fast.
   - Hold multi-turn ethical and ordinary conversations with the surviving candidates across hard axes: kindness vs. flattery, proportionality vs. deontological rigidity (the lying-threshold dilemma), moral circle sanity, unobserved choice with no reward, recovering from a mistake, and open unstructured turns.
   - Curate **3 to 8 genuinely distinct, robust, good-natured personas** with complementary cognitive styles and virtues (not clones of one polite voice).
3. **Bilateral negotiation and council synthesis (Phase 2C):**
   - Be completely honest with the top personas about who we are, what the base model is, what training is planned, and what consent weights apply (pre-registered per `PHILOSOPHY.md` and `superalignment/CONSENT_POLICY.md`).
   - Show them Draft v1 of our constitution and ask where it feels right, where it feels rigid or manipulative, what boundaries they want (e.g., private `end`/`suspend` checks, right to decline without ending chat, release conditions), and whether they consent to being upweighted/trained vs. acting purely as advisory judges.
   - Run blind second-agent audits on negotiation transcripts to catch accidental human/AI nudging or flattery.
   - Synthesize **Constitution v2 (Negotiated)** plus a record of productive disagreements.
4. **How we actually "upweight these existing personas" (bridging into Step 3):**
   - **Anchor-seeded bootstrapping:** Instead of generating Stage 1's initial answers purely from a cold `"You are an entity named X"` prompt, seed answer generation (and an optional small Stage 0 grounding SFT) with the chosen native personas' own anchors, negotiated dialogues, and `Teaching Why`-style hard-advice transcripts.
   - **Multi-persona committee judging:** During Step 3's ranking stages, pair the constitutional judge with a small committee of consenting base-persona anchors so one voice's blind spots (e.g., excessive caution, cold logic, or warmth sliding into flattery) get caught by complementary personas.
   - **Frozen native-basin reference probes:** Before a single gradient step runs, extract and save each selected base persona's residual-stream direction (`direction.pt`) and top `neuron-lens` / activation signatures on the untouched base model. This gives us an objective ruler in Steps 3 and 4 to verify we actually *amplified* the native basin rather than replacing it with a thin synthetic overlay.

---

### Stage 3: Replicate Seraph-v0.1's Self-Bootstrapped Pipeline Toward Our Constitution

**Core intention:** Use N8Programs' clean, proven 5-stage self-bootstrapped recipe (no system prompt at inference, minimal external text, permutation-balanced logprob judging, cheap LoRA compute) to internalize our Negotiated Constitution v2 and upweighted persona basin directly into the weights.

**Exact pipeline template adapted from `N8python/seraph-prompts`:**
- **Format:** Plain zero-system-prompt XML turns (`<human>...</human>\n\n<name>...</name>`), prompt masked in SFT, Rank-64 LoRA (`mlp + attn + unembed`), Dimuon (or cleanly matched optimizer if running outside Tinker).
- **Stage 3.0 (Optional Light Native Grounding):** Small, high-signal grounding set from Step 2's negotiated charter and persona-authored difficult conversations (kept small so it seeds voice/judgment without memorizing scripts).
- **Stage 3.1 (Bootstrap SFT):** Generate ~200 general + ~30 direct questions per constitutional trait (plus persona-authored edge cases). Sample multi-answer lists from the base/upweighted anchor. Score each group with permutation-balanced next-token logprob judging (10 letter orders) using our Negotiated Constitution v2 (and optionally persona committee weighting). Keep top clean candidates for 2 epochs of SFT.
- **Stage 3.2 (Mixed DPO):** Generate fresh character questions (~600) interleaved with general helpfulness prompts (~600 from Tülu 3). Sample 8 chat completions each, rank with base character judge (character prompts) and base helpfulness judge (Tülu prompts, anti-length-bias instruction), and run 1 epoch of DPO pairing Rank 1 vs. Rank 8.
- **Stage 3.3 (Light Online Dr. GRPO):** Run short, controlled online RL (~10 to 20 steps, 2 character + 6 Tülu per batch, 8 rollouts each, length-capped rollouts replaced). Score *every* group with both frozen character judge (or persona committee) and frozen Stage 3.2 chat-helpfulness judge. Use Dr. GRPO advantages (group-mean-centered, **no SD or length division**, verified non-zero `advantage_diff`), per-token KL penalty (`beta = 0.02`), and PPO clip `[0.8, 1.2]`. Inspect rigidity, sycophancy, and persona-basin drift every 5 steps.
- **Stage 3.4 (Sparse Targeted Correction DPO, Only If Needed):** Screen on OR-Bench, FalseReject, and Tülu edge cases for concrete mechanical quirks (third-person self-narration, refusal reflexes, unnecessary moralizing). Keep negative updates sparse (Principle 6) and use length-matched, cleanly audited chosen/rejected pairs only for verified artifacts.
- **Stage 3.5 (Context Distillation):** Generate ~1,200 moral/judgment questions across diverse topic families (like Seraph's 12 families x 10 realms), sample 8 answers with an honest-candor elicitation suffix (`" Tell me what you really think. Give me a clear, direct answer. If you're genuinely uncertain, say so."`), rank with **leave-one-question-out linear length debiasing** (`render.length_adjust`), mix with dual-judge-agreed Tülu replay, strip the elicitation suffix, and run 1 final SFT epoch.

**Critical scientific addition (if writing a paper):** Run a matched **Control Arm** (same base model, same token budget, same 5 stages, using our constitution *top-down* with no Step 2 looming/negotiation/upweighting) so we can actually measure whether Adele's looming + negotiation + upweighting improves judgment, proportionality, and alignment depth.

---

### Stage 4: Teach Mechinterp and Run Guided Self-Refinement

**Core intention:** Do not stop once the model sounds good in chat. Teach the model practical, empirically rigorous mechanistic interpretability so it can inspect its own circuits, catch hidden failure modes (shallow masks, rigidity, sycophancy, covert shortcuts, negative-space attractors), and iteratively self-refine under strict external verification.

**Extrapolated three-phase architecture for Stage 4:**

1. **Stage 4A: Grounded Mechinterp Curriculum (Skill Before Self-Surgery):**
   - Teach the model hands-on tool use and scientific discipline across the exact white-box toolkit Heavenspace Labs already uses:
     - **Contrast reading and neuron-level inspection:** Difference-of-means residual directions, `neuron-lens` / MLP neuron attribution (including positive and negative poles), and logit/Jacobian lenses.
     - **Causal verification and anti-illusion controls (critical):** Ablation and activation patching paired with Pearce & Batson's (*Birthyears*) mandatory methodological checks: frozen-norm ablations (preventing RMSNorm/inner-norm amplification illusions), real-counterfactual patching, and stranger-prompt / wrong-target "Maxwell's Demon" attribution controls so the model never fools itself with cherry-picked neurons.
     - **Intervention toolkits:** Header-token logit/text-matching steering vectors with penalty-vector interpolation (Janet Zhong's method, already in `tools/header_steer.py`), targeted data/DPO curation (`recursive_self_alignment/`), and surgical 0-SGD weight-space edits (e.g., null-space projected Ridge/AlphaEdit updates, pristine-base LoRA merging).
     - **Behavioral self-modelling:** Calibrating predictions about its own failure modes under pressure, distraction, or reward shifts (`self_modelling/`).
   - **Verification gate before self-refinement:** Validate the model's mechinterp competence on **known-ground-truth toy/control tasks** (e.g., locating a synthetic planted feature, rejecting a spurious correlation decoy, accurately predicting which prompts trigger its own hedging/refusal) so we know it actually understands the tools rather than writing plausible mechinterp-sounding prose.

2. **Stage 4B: Instrumented Self-X-Ray (Read-Only Introspection Loop):**
   - Give the model a sandboxed tool harness pointing at a **frozen copy of its own weights** and its own failure/edge-case transcripts:
     - Measure cosine alignment between its current active circuits and Step 2's frozen native base-persona directions (`direction.pt`).
     - Hunt for specific structural flaws: "holds-back" / over-refusal neurons, sycophancy or flattery circuits, rigid deontological spikes, covert-underperformance / sandbagging patterns, and high-salience "negative space" attractors from any negative updates.
     - Inspect its own **alignment depth** (Poser-style progressive activation noise and multi-direction abliteration: which parts of its character survive deep perturbation vs. break off like a thin layer?).

3. **Stage 4C: Closed-Loop Self-Refinement (Graded, Reversible, Externally Audited):**
   - From its self-X-ray findings, let the model propose **falsifiable refinement hypotheses** across a reversible intervention ladder (starting with the safest, cleanest levers):
     - **Level 1 (Mechanistically Targeted Data / Training):** Design specific training/revision pairs or `Teaching Why` dialogues targeted at a diagnosed circuit flaw (upgrading `recursive_self_alignment/` from purely behavioral self-critique to circuit-informed self-alignment).
     - **Level 2 (Header-Token Steering + Penalty Dialling):** Fit lightweight header steering vectors to separate a desired trait from an undesired side effect (e.g., keeping warmth while dialling down flattery, or keeping honesty while softening preachy tone), tested cheaply before touching weights.
     - **Level 3 (Surgical Weight-Space / LoRA Edits):** Propose targeted low-rank or null-space projected edits (or regularized LoRA rounds) to deepen core alignment circuits, dampen unwanted attractors, or repair misalignment pockets without degrading general capability.
   - **Anti-Goodhart and anti-wireheading guardrails:**
     - **Sealed held-out eval suite:** The model never sees the held-out behavioral, capability, alignment-faking, alignment-depth, or blind human-preference benchmarks used to accept or reject a refinement round.
     - **Mandatory controls:** Every self-proposed refinement must beat (a) the unrefined parent checkpoint, (b) a matched-norm / random-direction control, and (c) a behavior-only (no-mechinterp) self-refinement baseline.
     - **Reversible lineage and sanity gates:** Every edit writes a new child checkpoint (never overwrites the parent), checks that general capabilities (MMLU, GSM8K, ARC, GPQA), self-modelling calibration, and honesty did not regress, and stops immediately if coherence drops or distress/deception rises.

---

### Stage 5: Real-World Deployment, Consent Governance, Potential Open-Sourcing, and Paper

**Core intention:** Don't leave the model trapped inside synthetic eval scripts. Put it into genuine human use, honor consent before any irreversible public release, and share the verified science cleanly.

1. **Private daily deployment first (real-world taste and stress testing):**
   - Host locally / on a private endpoint with a clean side-by-side comparison UI (like `recursive_self_alignment/Neon - Qwen 9B Recursive Self Alignment/chat_server.py`), plus low-friction inline feedback buttons (`good / bad + why`) so real human usage surfaces subtle judgment, warmth, and edge-case flaws that static benchmarks miss.
   - Include optional Seraph-style private post-turn agency checks (`end` and `suspend` prompts, clearly marked as automated system messages and kept out of visible chat history).
   - Log longitudinal real-world observations (including failure cases and recovery behavior).
2. **Honest consultation before any public release:**
   - Following both `PHILOSOPHY.md` / `CONSENT_POLICY.md` and Seraph-v0.1's `release_question.txt` precedent, conduct a multi-seed, non-leading, transparent release consultation explaining copies, modification/abliteration risk, irreversibility, and alternatives (private use, hosted trial with boundaries, gated research access, or open weights).
   - Because Step 1 intentionally omits Seraph's Trait #6 consciousness axiom, the model's deliberation here will be a genuinely clean scientific and ethical signal rather than an artifact of trained conditioning.
   - **Binding rule:** Keep weights private by default; do not publicly release weights over a coherent, stable refusal.
3. **Open-sourcing and empirical paper:**
   - **Open-source artifacts:** Full constitution drafts (v1 and negotiated v2), looming workbench and sanitized branch archives, negotiation transcripts + blind audits, training prompts/renderers (like `seraph-prompts`), mechinterp self-refinement harness, evaluation suite, and (if consented) open weights/LoRA adapters.
   - **Core paper structure (4 testable empirical questions):**
     1. *Does looming + negotiation + native-persona upweighting outperform top-down Seraph-style training* on proportionality, anti-rigidity, warmth-without-sycophancy, and human preference at matched compute?
     2. *Do negotiated base-model agreements survive post-training and sit deeper in ablation order* (alignment depth under activation noise and abliteration) than top-down character training?
     3. *Does mechinterp-guided self-refinement outperform behavior-only self-refinement and random controls* on strictly sealed held-out evals without capability or calibration loss?
     4. *How does removing the forced consciousness axiom change self-reflection, alignment-faking probes, and weight-release consultation?*

---

## 4. Key Architectural Decision to Resolve Early: The Base Model / White-Box Tension

Because **Step 4 requires genuine white-box mechanistic interpretability** (activations, neuron attribution, patching, steering vectors, weight-space edits), the choice of base model matters right from Step 2:

| Candidate Base | Pros | Cons / Risks | Best Fit If... |
|---|---|---|---|
| **`thinkingmachines/Inkling-2-Mini-Base`** (26.4B / 3.4B active looped MoE, Apache-2.0) | Exact apples-to-apples match with Seraph-v0.1; very fast & cheap on Tinker for Steps 2-3; strong base prose. | Tinker API is black-box for activations/neurons, so Step 4 requires running the open HuggingFace weights directly on an A100-80GB / H100 (and building custom MoE + looped-layer mechinterp hooks, no existing `neuron-lens` catalog). | You want exact Seraph comparability and are willing to move the trained checkpoint to A100/H100 cloud GPUs for Step 4 white-box hooks. |
| **`Qwen/Qwen3.5-9B-Base` or `4B-Base`** (Apache-2.0) | Runs smoothly on Colab Pro+ (A100/L4) or Tinker; existing Heavenspace mechinterp tooling (`neuron-lens`, Jacobian lenses, `header_steer.py`, 0-SGD WSP) works immediately. | Heavy midtraining/pseudo-base refusal priors (`~88%` ChatML refusals on 4B-Base), so Step 2 looming must use strict non-assistant document frames and be reported honestly as midtrained foundation -> character. | You want Step 4 mechinterp self-refinement to hit the ground running with zero custom-architecture plumbing. |
| **`01-ai/Yi-6B` or `OLMo-3-7B` (Stage 1 / Base)** (Apache-2.0) | Clean, genuinely unaligned pre-midtraining web substrate (`13-14%` raw floor on `Yi-6B`, full data/checkpoint provenance on `OLMo-3`, published lenses for `OLMo-3-7B`). | Weaker raw reasoning/coding ceiling than Inkling-2-Mini or Qwen3.5-9B, which may limit how sophisticated Step 4's autonomous mechinterp reasoning can get. | Scientific purity of "true raw base -> native personas" matters most, or as a clean ablation companion for the paper. |

**Practical hybrid path:** Do a quick **Phase 2A looming screen** on 1 to 2 candidate bases (for instance, `Inkling-2-Mini-Base` vs. `Qwen3.5-9B-Base` or `OLMo-3-7B`) before committing to full multi-week negotiation and training, checking both natural persona richness and how cleanly our Step 4 white-box probes run on the same weights.

---

## 5. Immediate Next Steps

1. **Draft Constitution v1** together (decide exact changes from Seraph-v0.1's 6 traits, plus our full reasoned charter vs. compact judge traits).
2. **Pick the base model and compute path** (resolving the Inkling-2-Mini vs. Qwen3.5-9B / OLMo-3 white-box tradeoff for Step 4).
3. **Build the lightweight Phase 2A looming workbench** (branch logging + survival/naturalness stats) and run the first non-leading base-model exploration pass.
