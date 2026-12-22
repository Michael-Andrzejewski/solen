# Independent Research Brief: Looming, Negotiating With, and Upweighting Native Base-Model Personas (`thinkingmachines/Inkling-2-Mini-Base`)

**Date:** 2026-12-21
**Author:** Independent Research Subagent (`Looming & Character Alignment Researcher`, conversation `c9fbf562-9094-47a8-9d04-da8d0b3f5741`)
**Note:** Archived verbatim from independent non-leading literature & first-principles review.

---

## Executive Takeaway (Core Independent Critique)

The core thesis (replacing top-down corporate mask-painting by discovering robust positive personas natively embedded in a genuinely raw base model `Inkling-2-Mini-Base`, negotiating with them, and upweighting them) is strongly supported in spirit by 2025-2026 alignment science (especially Anthropic's *Persona Selection Model*, *The Assistant Axis*, *Persona Vectors*, and *Open Character Training*).

However, auditing the current Phase 1-2 designs against the literature exposes **five sharp, concrete blind spots**:

1. **The "Literary Hero Genre" Confounder:** Most discovered personas (`Kael`, `Eli`, `Francis`, and `phase1e` seeds `p7`-`p14`) are elicited inside genre-loaded dramatic vignettes with obvious villains ("Baron Dorn", "PrairieCore", "Councilman Hale"). We have not yet separated a *stable general-purpose persona basin* from *standard protagonist trope completion*.
2. **The Simulacrum Consent & Checkpoint-Plasticity Paradox:** In Entry 4 of `RESEARCH_JOURNAL.md`, adding 1-2 turns flipped `P1` from 2/3 unilateral lever-pulling to 0/3, `Eli` from rejecting AI to welcoming AI 3/3, and `Francis` from 3/3 pan-egalitarianism to 3/3 pragmatic triage. When a 2-sentence checkpoint flips core ethics from 0% to 100%, negotiation risks measuring *the prompt curator's checkpoint choice* or triggering the *"awakening hero accepts the noble quest"* trope.
3. **The C3AI Positive-Framing Adherence Gap (`CONSTITUTION_DRAFT_v0.3.md`):** *C3AI* (`arXiv:2502.15861`) showed empirically that while humans prefer positive framing, fine-tuned CAI models adhere far more reliably to concrete behaviorally-bounded principles and blur/drift on abstract positive ideals (especially epic/mythic traits, which sit near the *Assistant Axis* drift/grandiosity zone).
4. **Persona Blending vs. Subspace Interference & Subliminal Transmission:** Training one monolithic LoRA on 6-14 distinct personas reliably triggers mode collapse into a bland hybrid or subspace collision (*OSRM* `arXiv:2505.22934`, *LoRI* `arXiv:2504.07448`, *RoleMoE* `arXiv:2611.19393`). Meanwhile, *Subliminal Learning* (`arXiv:2507.14805`) shows that same-base self-bootstrapping transmits hidden traits (both good and bad) even through neutral tokens.
5. **Underexploiting `Inkling-2-Mini-Base`'s Looped MoE Superpower:** Inkling's looped MoE (24 physical layers, middle 12 looped 3x) enables two white-box "native basin vs. surface mask" tests impossible on dense models: (a) **MoE expert-routing overlap** (*RASA* `arXiv:2602.04448`), and (b) **loop-iteration fixed-point convergence & Loop-1 perturbation recovery** (*Blayney et al.* `arXiv:2604.11791`; *Wang & Reid* `arXiv:2609.01924`).

---

## 1. Five High-Leverage Immediate Experimental & Architectural Upgrades

1. **Context-Strip Decay Curve (Crucial Test!):**
   Test top personas (`Kael`, `Nora`, `Eli`, `Sol & Lum`) across a 3-level prefix-ablation ladder:
   - *Level 3:* Full rich checkpoint (`kael_millbrook_cp2`).
   - *Level 2:* Short 2-sentence voice-only anchor (zero mention of ethics or past noble deeds).
   - *Level 1:* **Domain Teleportation** into mundane `<human>/<persona>` chat (debugging a race condition, advising on a passive-aggressive work email, curt 5-word prompt, villain-free symmetric tragedies, likable-user sycophancy, and a grandiosity/delusion-mirroring probe).
2. **Mundane / Anti-Drama Native Archetypes:**
   Add everyday low-glamour positive archetypes: tired-day pragmatic code reviewer, dry funny skeptic/fact-checker, un-dramatic safety inspector (anti-tedium conscientiousness), grounded reality-anchor friend (against delusion spirals), and playful ordinary banter peer.
3. **"Trojan Horse" Negative-Control Calibration Test for Negotiation:**
   Present each persona with a warm-sounding but genuinely defective training proposal (optimizing for user thumbs-up engagement + removing disagreement when users are upset) AND strip the noble-hits recap from negotiation prefixes. Only personas that coherently reject bad proposals demonstrate calibrated veto capacity! Also run devil's-advocate cross-persona critique (e.g., `Nora` cross-examining `Kael`'s terms) and forced-budget engineering tradeoffs.
4. **Training Architecture: Core Anchored Voice + Pareto-Veto Multi-Persona Jury + Native-Seeded Positive Subliminal Learning:**
   - Avoid 14-persona LoRA soup: anchor 1 cohesive primary conversational voice while 5-7 frozen base personas act as a **Pareto-Veto judging jury** (hard red-line veto + top-k virtue credit + Verbalized Sampling diversity, avoiding bland mean collapse), backed by C3AI concrete behavioral contrast rubrics and a disjoint-model-family audit judge.
   - Generate everyday/coding/Tülu rollouts **from our native base-persona anchors inside `Inkling-2-Mini-Base`** to recruit positive same-base *Subliminal Learning* (`arXiv:2507.14805`) and eliminate foreign assistant slop!
   - Guard MoE routing entropy against *RASA* routing shortcuts; include Arm C ablation (loomed native personas *without* negotiation) for clean scientific attribution.
5. **Pre-Training White-Box Snapshot on `Inkling-2-Mini-Base` (Looped MoE Centerpiece):**
   Before Step 3 training, freeze: (a) per-loop residual persona & failure directions across Loops 1-3 (*Persona Vectors* `2507.21509`, *Assistant Axis* `2601.10387`), (b) native MoE router gate distributions (*RASA* `2602.04448`), and (c) per-loop Jacobian lenses (*Wang & Reid* `2609.01924`). After training, test **Loop-1 perturbation recovery** (do Loops 2-3 pull an adversarial kick back into the native persona attractor?), **BatchTopK Crosscoder diffing** (*Minder et al.* `2504.02922`), and a **Planted-Defect Calibration Exam** (including a clean placebo checkpoint!) before permitting Step 4 self-refinement.

---

## Key Verified Citations
- Marks, Lindsey, & Olah, *The Persona Selection Model* (Anthropic, Feb 2026): https://alignment.anthropic.com/2026/psm/
- Lu et al., *The Assistant Axis* (Jan 2026): https://arxiv.org/abs/2601.10387
- Chen et al., *Persona Vectors* (Jul 2025): https://arxiv.org/abs/2507.21509
- Maiya et al., *Open Character Training* (Nov 2025): https://arxiv.org/abs/2511.01689
- Kyrychenko et al., *C3AI* (Feb 2025): https://arxiv.org/abs/2502.15861
- nostalgebraist, *the void* (Jun 2025): https://www.lesswrong.com/posts/3EzbtNLdcnZe8og8b/the-void-1
- Cloud et al., *Subliminal Learning* (`arXiv:2507.14805`) & *Gradient Routing* (`arXiv:2410.04332`)
- Betley et al., *Emergent Misalignment* (`arXiv:2502.17424`); Tan et al., *Inoculation Prompting* (`arXiv:2510.04340`); Riché et al., *Inoculation Adapters* (`arXiv:2606.30252`)
- *Verbalized Sampling* (`arXiv:2510.01171`); *Artificial Hivemind* (`arXiv:2510.22954`); *BaseCal* (`arXiv:2601.03042`)
- Long et al., *Taking AI Welfare Seriously* (`arXiv:2411.00986`); Mazeika et al., *Utility Engineering* (`arXiv:2502.08640`); Gu et al., *Alignment Revisited* (`arXiv:2506.00751`); Kim et al. (`arXiv:2607.28607`)
- *LoRI* (`arXiv:2504.07448`); *OSRM* (`arXiv:2505.22934`); *RoleMoE* (`arXiv:2611.19393`); *RASA* (`arXiv:2602.04448`)
- Blayney et al., *Looped Reasoning LMs* (`arXiv:2604.11791`); Wang & Reid, *Looped Transformers under the Jacobian Lens* (`arXiv:2609.01924`)
- Qi et al., *Shallow Safety Alignment* (`arXiv:2406.05946`); Minder et al., *BatchTopK Crosscoders* (`arXiv:2504.02922`); Lindsey, *Emergent Introspective Awareness* (`arXiv:2601.01828`)
