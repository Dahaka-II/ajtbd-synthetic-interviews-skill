# Sampling, Brief, and `profiles.json` Specification

Use this reference during **Step 1** and **Step 2** of the workflow.

## 1. Product Brief (`brief.json`)

Save the confirmed facts from the **grill-me intake** (`references/grill-me-intake.md`) into `runs/<run_id>/brief.json`:

```json
{
  "product_name": "Product or service name",
  "business_goal": "Concrete decision to be made after the research (e.g., repackage offer, adjust program, prepare custdev)",
  "target_audience": "Who the potential customer is (age, geography, B2C/B2B context, exclusions)",
  "sample_size": 30,
  "cohorts": "40% Bought / 30% Interested-Deferred / 30% Alternative-or-Dropped",
  "quotas": "Max 10% IT, 40% mass/service occupations, 30% humanitarian/office, 20% small business/self-employed",
  "known_alternatives": "Real competitors, DIY workarounds, or 'doing nothing' options people currently hire",
  "global_do_not_assume": "Assumptions subagents must never fabricate across the sample",
  "product_offer": "Pure factual description of the offer: modules/features, duration, schedule, delivery format, stated outcome.",
  "unknown_conditions": "Exact price (if unset), exact address/location, group size, refund terms, specific instructors/vendors."
}
```

## 2. `profiles.json` Schema

Each element in `runs/<run_id>/profiles.json` represents one isolated respondent with two strict visibility layers:

- `public_profile`: the ONLY fields the Interviewer knows at the start of the conversation.
- `private_scenario`: hidden context known ONLY to the Respondent until revealed naturally in dialogue.

```json
[
  {
    "id": "R001",
    "category": "Купили",
    "folder": "R001_bought",
    "scenario_title": "Short life-situation label (without product name)",
    "public_profile": {
      "name": "First name",
      "age": 34,
      "occupation": "Concrete occupation (or B2B role + company size)",
      "city": "City"
    },
    "private_scenario": {
      "life_context": "Everyday workload, constraints, and background (2–4 sentences).",
      "anchor_episode": "One concrete recent trigger event ('last straw') with specific details — not a vague chronic mood.",
      "actions_and_observed_result": "What the respondent actually did (hired the product / chose an alternative / abandoned before checkout / took no action) and what happened.",
      "previous_experience_and_spending": "Past attempts to solve the problem and approximate spend.",
      "available_one_off_budget": 0,
      "preferences_and_constraints": "Fears, time limits, skepticism, trust requirements.",
      "response_style_and_tension": "Speech style, occupational vocabulary, internal contradiction (what they hesitate to admit first).",
      "purchased_status": "Current status relative to the studied product.",
      "do_not_assume": "Explicit list of things the simulation must NOT invent or attribute to this respondent."
    }
  }
]
```

### B2B Adaptation

For B2B products:
- Set `public_profile.occupation` to `"<Role>, <company type and headcount>"` (e.g., `"Операционный директор, логистическая компания, 120 человек"`).
- Add `"buying_committee"` inside `private_scenario` (who decides, who blocks, who uses daily).

## 3. Prompt Template for Generating `profiles.json`

Use this prompt (filled from `brief.json`) to produce `runs/<run_id>/profiles.json`:

```markdown
You are an AJTBD v3.3 research methodologist. Design a diverse sample of {{sample_size}} fictional adult respondents for a synthetic qualitative study of "{{product_name}}" and save it to `runs/<run_id>/profiles.json`.

### Sample parameters
- Target audience: {{target_audience}}
- Cohorts and counts: {{cohorts}}
- Diversity quotas: {{quotas}}
- Product domain context (do NOT force the product as the only valid solution):
{{product_offer}}

### Mandatory sampling rules
1. **Enforce quotas strictly:** match the occupation, age, city, and budget distribution. Never default to homogeneous IT/tech managers unless the target audience is IT.
2. **Unique stories:** every respondent has a distinct name, occupation, concrete `anchor_episode` (one specific recent event), and speech style.
3. **Varied awareness and skepticism:** mix articulate and reserved respondents; include skepticism, inertia, refusal, and competitor choices as valid outcomes.
4. **Two-layer split:** populate `public_profile` and `private_scenario` (including `do_not_assume`) following the exact JSON schema.
5. **Realistic numbers:** all monetary figures are fictional scenario parameters proportional to the respondent's occupation and city.
6. **Clean folder slugs:** use `R001_<cohort_slug>` (ASCII lowercase, e.g. `R001_bought`, `R015_interested`, `R025_alternative`).

After writing `profiles.json`, print a summary breakdown table (counts by cohort, occupational sector, age bracket, and city) and stop for Gate 1 review.
```

## 4. Rules for Cohort Revisions

If the user changes cohort composition after a run (e.g., converting non-buyers into buyers):
1. Create a new `run directory` (`runs/v2/`).
2. Regenerate the changed profiles **completely** (including `anchor_episode`, `preferences_and_constraints`, and `actions_and_observed_result`).
3. Never patch `category` and `actions_and_observed_result` with a string template over an old refusal/conflict `anchor_episode` — that creates contradictory narratives inside the transcript.
