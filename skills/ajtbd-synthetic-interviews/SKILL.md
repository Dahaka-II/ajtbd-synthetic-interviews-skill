---
name: ajtbd-synthetic-interviews
description: >
  Conduct isolated synthetic Applied Jobs to be Done (AJTBD v3.3) interviews
  via parallel subagents for any B2C or B2B product. Use when the user asks to
  run synthetic custdev, simulate customer interviews across cohorts, uncover
  jobs/triggers/barriers with subagents, stress-test an offer before field
  interviews, or build a reproducible synthetic interview corpus — even if they
  don't explicitly say "AJTBD". Do NOT use for analyzing already-recorded human
  interviews, writing standalone marketing copy, or claiming real-market demand
  validation.
---

# AJTBD Synthetic Interviews

Run reproducible, isolated synthetic AJTBD v3.3 interviews on any product using parallel subagents. Each respondent lives in an isolated `room` (`runs/<run_id>/Rxxx_<cohort>/`) and has zero visibility into other respondents, preventing groupthink and answer contamination.

> **Epistemic boundary:** Synthetic interviews map hypotheses, triggers, fears, and offer friction before field research. Never present synthetic counts as proven real-market demand or willingness to pay.

## Runtime pre-flight

Before creating files or launching subagents, run the pre-flight check → `references/runtime-setup.md`. If Python 3.11+ or an isolated subagent runner is unavailable, stop and report what is missing.

## Choosing the isolated subagent runner

Pick the execution mechanism available in the current environment (check `references/runtime-setup.md`):

| Environment capability | Runner to use | Isolation guarantee |
| :--- | :--- | :--- |
| Native subagent tool available | Spawn one subagent per `room` with only its `prompt.md` path | Separate agent context per respondent |
| Orchestrator CLI threads (e.g., `bb thread spawn`) | Spawn child threads per `room` in batches | Separate thread context per respondent |
| Headless model CLI (e.g., `agy --print`, `claude -p`, `codex exec`) | Run `scripts/run_batch_cli.py` with `--cmd-template` | Separate OS subprocess per respondent |

Never simulate multiple respondents sequentially inside the same conversation context — prior transcripts bleed into later respondents and collapse diversity.

---

## Workflow (5 steps with 4 Decision Gates)

### Step 1. Grill-me intake: interview the user and lock `brief.json`

Before creating `profiles.json` or scaffolding rooms, interview the user interactively using the **grill-me** protocol in `references/grill-me-intake.md`. Walk through all 6 decision branches (business goal, factual offer vs. unknowns, B2C/B2B audience & diversity quotas, sample size & cohorts, `do_not_assume` boundaries, runner choice) — one focused branch per turn, always offering a recommended default.

- **Key point:** Read any existing files/copy first, ask only unresolved branches, and move every unspecified commercial term (exact price, location, refund rules, group size) into `UNKNOWN_CONDITIONS`.
- **Why:** Starting profile generation from a one-sentence request makes the agent guess the wrong audience, wrong cohorts, and fake product guarantees — burning 30–100 subagent runs on a broken brief.

**Cohort selection rule:**
- Exploring value and post-purchase transformation only → 100% buyers (flag survivorship bias explicitly).
- Exploring barriers, price resistance, and alternatives → mix cohorts (default: 40% bought / 30% interested-deferred / 30% chose alternative or dropped off).

**Gate 0 — Intake complete (inline checklist):**
- [ ] All 6 grill-me branches resolved (or explicit fast-track confirmed with gaps flagged)
- [ ] Clean factual `product_offer` separated from `unknown_conditions`
- [ ] Cohorts, `sample_size`, diversity quotas, and real alternatives agreed
- [ ] `runs/<run_id>/brief.json` written and approved by the user

---

### Step 2. Build `profiles.json` inside a versioned `run directory`

Create a fresh versioned `run directory`: `runs/v1/` (for any subsequent re-sampling or cohort change, create `runs/v2/`, never overwrite in place). Follow `references/sampling-and-profiles.md` to generate `runs/<run_id>/profiles.json`.

- **Key point:** Enforce explicit occupation/age/city/budget quotas BEFORE generating profiles, and split every profile into `public_profile` (known to Interviewer) and `private_scenario` (known only to Respondent, including `do_not_assume`).
- **Why:** Without hard quotas, LLMs default to homogeneous IT/tech managers in capital cities, producing useless B2C insights and forcing full re-runs.

**Gate 1 — Review sample before scaffolding (inline checklist):**
- [ ] Every cohort matches the requested counts in `COHORTS`
- [ ] Occupation/segment quotas hold (no accidental IT dominance unless product is for IT)
- [ ] Every `anchor_episode` is a concrete past event, not a vague chronic mood
- [ ] Profiles include skeptical, hesitant, and non-buying stances (not all enthusiastic)
- [ ] User approved the summary table of `profiles.json`

---

### Step 3. Scaffold isolated `rooms`

Run the deterministic scaffolder to build one `room` per respondent (`R001_<cohort>/profile.json` + `prompt.md`) from `references/subagent-master-prompt.md` and `brief.json`:

```bash
uv run scripts/scaffold_run.py \
  --run-dir runs/v1 \
  --brief runs/v1/brief.json \
  --profiles runs/v1/profiles.json \
  --template <skill-dir>/references/subagent-master-prompt.md
```

- **Key point:** The `master prompt` embeds the **closed-envelope rule** (the `PRODUCT_OFFER` stays hidden until Block Ж) and splits one run into 3 sequential roles: Interviewer → Respondent → Analyst.
- **Why:** Showing the offer at the start turns the interview into a leading pitch; isolating the Analyst role stops the respondent from speaking in JTBD textbook jargon.

For the full AJTBD v3.3 question logic (frequency vs. sequential branches, 4 Forces of Progress, 10-item quality audit), consult `references/ajtbd-v33-guide.md`.

---

### Step 4. Calibrate on a pilot (1 → 2 subagents)

Run **one** pilot subagent (`R001`) first, read its `interview_result.md` end-to-end, then run **two** in parallel (`R002`, `R003`) to verify concurrency and latency.

Run the structural validator on the pilot rooms:

```bash
uv run scripts/validate_interviews.py --run-dir runs/v1 --only R001,R002,R003
```

**Gate 2 — Pilot approval before full batch (inline checklist):**
- [ ] Respondent uses natural occupational language (zero JTBD jargon in `Axx` lines)
- [ ] `PRODUCT_OFFER` is not revealed or hinted before Block Ж
- [ ] All 8 sections `## 8.1` through `## 8.8` and 3 `mermaid` blocks exist without truncation
- [ ] `do_not_assume` and `UNKNOWN_CONDITIONS` are respected
- [ ] User confirmed pilot quality (if any item fails, fix `master prompt` and re-run pilot)

---

### Step 5. Execute the parallel subagent pool and accept the corpus

Launch the remaining rooms in parallel (6–8 workers). When using a headless CLI, run:

```bash
uv run scripts/run_batch_cli.py \
  --run-dir runs/v1 \
  --workers 8 \
  --timeout 420 \
  --retries 2 \
  --cmd-template 'agy --model gemini-3.8-flash-medium --print {prompt_text}'
```

*(Pass `--stdin` if your CLI reads the prompt from stdin, e.g. `claude -p -`.)*

- **Key point:** Completion is gated by `scripts/validate_interviews.py` (byte size > 15 KB + all `## 8.1`–`## 8.8` headings + 3 `mermaid` blocks), never by file size alone.
- **Why:** Long outputs can hit token limits right inside `8.3`–`8.4` and still exceed 15 KB, silently dropping the job graphs and offer test needed for downstream synthesis.

**Gate 3 — Final corpus acceptance (inline checklist):**
- [ ] `uv run scripts/validate_interviews.py --run-dir runs/v1` reports 100% PASS against `profiles.json`
- [ ] Zero stale folders from prior iterations exist inside `runs/<run_id>/`
- [ ] Any failed or truncated rooms were regenerated and re-validated
- [ ] Report final stats (`passed/total`, avg bytes, duration) before handing off to synthesis

---

## Discipline guardrails (common rationalizations)

| Temptation | Why it breaks the corpus | Required action |
| :--- | :--- | :--- |
| "I'll guess the audience and offer details from one sentence and start generating profiles" | Wrong quotas, wrong cohorts, and invented product terms ruin the entire batch | Complete `references/grill-me-intake.md` (Gate 0) before Step 2 |
| "I'll generate 5 interviews in one prompt to save time" | Answers converge and lose diversity | Always execute 1 isolated subagent per `room` |
| "I'll edit `category` to `bought` in place to reuse profiles" | Old conflict episodes clash with pasted happy endings | Create `runs/v2/` and regenerate changed profiles cleanly |
| "File is 45 KB so it's obviously complete" | Model may truncate at `8.3`, omitting graphs and offer test | Validate every file with `scripts/validate_interviews.py` |
| "I'll skip the 1 → 2 pilot because the prompt looks good" | One bad phrasing ruins all 100 runs and burns tokens | Complete Gate 2 before launching the full pool |
| "I'll run `glob('R*')` over the parent folder" | Picks up leftover folders from earlier cohorts | Always iterate strictly over `runs/<run_id>/profiles.json` |

---

## Reference and script map

- `references/runtime-setup.md` — pre-flight environment checks and CLI runner examples
- `references/grill-me-intake.md` — interactive grill-me client interview protocol (6 decision branches → `brief.json`)
- `references/sampling-and-profiles.md` — brief template, `profiles.json` schema, and Profile Generation Prompt
- `references/subagent-master-prompt.md` — full universal `master prompt` compiled into each `room`
- `references/ajtbd-v33-guide.md` — AJTBD v3.3 branching rules, 4 Forces, and 10-point audit rubric
- `scripts/scaffold_run.py` — creates `runs/<run_id>/Rxxx_<cohort>/{profile.json, prompt.md}`
- `scripts/validate_interviews.py` — deterministic structural validator for `8.1`–`8.8`, `mermaid` blocks, and offer-leak check
- `scripts/run_batch_cli.py` — resumable parallel CLI runner with retries, progress tracking, and inline structural validation
