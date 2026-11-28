# Grill-Me Intake Interview (Pre-Research Alignment)

Run this interactive interview **before** generating `profiles.json` or scaffolding rooms. Its goal is to interview the user systematically until every branch of the research design is explicit and unambiguous.

## Rules of the Grill-Me Interview

1. **Inspect existing context first.** If the user attached files, landing copy, or a draft brief in the workspace, read them before asking anything. Never ask questions the provided files already answer.
2. **One focused branch per turn.** Ask one clear question (or one tight decision group via a structured question tool if available) instead of dumping a 15-question wall of text.
3. **Provide a recommended default on every question.** State your recommendation explicitly (with a one-line reason) so the user can confirm quickly or override with nuance.
4. **Follow the decision tree.** Adapt each next question to the previous answer: skip irrelevant branches and drill deeper where answers are vague, contradictory, or hide unstated assumptions.
5. **Distinguish facts from unknowns.** Anything the user has not decided yet (price, schedule, location, refund terms) goes straight into `unknown_conditions` — never invent placeholder promises.
6. **Respect an explicit fast-track.** If the user already provides a complete `brief.json` or explicitly asks to skip intake and use defaults, only probe blocking gaps (`product_offer`, `cohorts`, `quotas`), record assumptions explicitly, and proceed after one quick confirmation.

---

## Decision Tree (6 Branches to Resolve)

Walk through these branches in order, resolving dependencies as you go:

### Branch 1. Business Decision & Research Goal
- **What to resolve:** What concrete decision will the user make after the interviews (repackage offer, fix product structure, pick a segment, build content/custdev guide)?
- **Why it shapes everything:** Goal determines cohort mix and what to probe hardest in Block Ж.
- **Follow-up trigger:** If the user says "just understand my audience", push for the next real action ("Will you rewrite the landing page, change the curriculum/features, or test pricing first?").

### Branch 2. Product Facts vs. Unknown Conditions
- **What to resolve:** Exact factual `product_offer` (modules/features, duration, format, schedule, stated outcome) vs. `unknown_conditions` (what is unset or intentionally hidden).
- **Follow-up trigger:** Strip marketing adjectives ("unique", "transformative", "high-quality") down to observable facts. Explicitly ask: *"Is the price fixed and known, or should we keep price unknown during the offer test?"*

### Branch 3. Market Model (B2C / B2B), Audience & Diversity Quotas
- **What to resolve:**
  - B2C or B2B? *(If B2B: also capture decision-maker vs. daily user vs. blocker for `buying_committee`.)*
  - Target age, geography, income/company size, and **explicit occupational/segment quotas**.
  - Who must be **excluded** from the sample?
- **Recommended default (B2C mass market):** Cap IT/tech at ≤10% unless the product specifically targets IT; balance across mass/service, humanitarian/office, and self-employed/business segments.

### Branch 4. Sample Size, Cohorts & Real Alternatives
- **What to resolve:**
  - `sample_size`: recommend **30** for fast exploration, **50–100** for robust segment clustering.
  - `cohorts`:
    - *Recommended default:* **40% Bought / 30% Interested-Deferred / 30% Alternative-or-Dropped** (surfaces both value and real barriers).
    - *Buyers-only (100% Bought):* allow only when the user explicitly wants post-purchase value/Aha-moments and acknowledges survivorship bias.
  - **Real alternatives / "crutches":** What do people currently hire instead of this product (competitors, DIY, doing nothing, adjacent categories)?

### Branch 5. Sensitive Assumptions & Hypotheses to Stress-Test
- **What to resolve:**
  - What must subagents **never assume** (`do_not_assume` — e.g., trauma, marital dissatisfaction, willingness to pay, readiness to switch)?
  - Which specific elements, words, or requirements in the offer does the user suspect might scare or confuse people? (Ensure those exact elements appear verbatim in `product_offer` for Block Ж.)

### Branch 6. Execution Mode & Pilot Parameters
- **What to resolve:** Which isolated runner is available from `references/runtime-setup.md` (native subagents, orchestrator threads, or headless CLI + model), concurrency limit (default: 6–8), and confirmation of the **1 → 2 pilot** before full batch.

---

## Exit Gate: Research Contract (`brief.json`)

End the `grill-me` session only when all 6 branches are resolved. Present a compact summary of the agreed **Research Contract**:

1. Business goal and decision to be made
2. Clean factual `product_offer` + explicit list of `unknown_conditions`
3. Sample size, cohort split, and diversity quotas (plus exclusions)
4. Known alternatives/competitors and global `do_not_assume` guardrails
5. Selected isolated runner and pilot plan (`R001` → `R002, R003` → full batch)

Write the confirmed contract to `runs/<run_id>/brief.json` and wait for explicit user approval (**Gate 0**) before moving to Step 2 (`profiles.json` generation).
