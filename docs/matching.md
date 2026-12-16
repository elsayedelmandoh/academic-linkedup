# The matching engine

## Why cosine similarity

Every candidate and every opportunity is described with the same vocabulary, so both can be
placed in the same space: one dimension per skill. The question "how well does this candidate fit
this posting?" becomes "how small is the angle between these two vectors?". Cosine similarity
answers that and has two properties this product needs:

- it ignores magnitude, so a long profile is not automatically a better match;
- it stays in `[0, 1]` for non-negative vectors, which reads naturally as a percentage.

## Building the vectors

Candidate (`matching/engine.py: build_candidate_vector`):

| Source | Weight |
| --- | --- |
| A skill on the profile | 1.0 |
| An interest on the profile | 0.6 (`INTEREST_WEIGHT`) |

An interest only fills a dimension a skill has not already claimed. Claiming to know Python and
being interested in Python is one dimension at weight 1.0, not two.

Opportunity (`build_opportunity_vector`): every required skill weighs 1.0. Equal weights mean the
score answers one question — how much of what the posting asks for the profile points at.

## The score

```
score = (Σ aᵢbᵢ) / (√Σaᵢ² · √Σbᵢ²)
```

Worked example. Opportunity skills: `Python, Machine Learning, Deep Learning, Teaching`.
Candidate: skills `Python, Machine Learning, NLP, SQL`, interests `Deep Learning`.

```
A = {python: 1.0, machine learning: 1.0, nlp: 1.0, sql: 1.0, deep learning: 0.6}
B = {python: 1.0, machine learning: 1.0, deep learning: 1.0, teaching: 1.0}

A·B = 1.0 + 1.0 + 0.6 = 2.6
||A|| = √(1+1+1+1+0.36) = 2.078
||B|| = 2.0
score = 2.6 / (2.078 × 2.0) = 0.626  →  62.6
```

The same candidate against `Python, Django, REST APIs, SQL`:

```
A·B = 1.0 + 1.0 = 2.0 ; ||B|| = 2.0 ; score = 2.0 / (2.078 × 2.0) = 0.481  →  48.1
```

The second posting has nothing to do with the candidate's specialism, and the score says so.

## The explanation

`score_candidate` returns, next to the number:

- `matched_skills` — opportunity skills the candidate lists as skills;
- `interest_hits` — opportunity skills the candidate lists only as interests;
- `missing_skills` — opportunity skills the candidate has neither as skill nor interest;
- `explanation` — one sentence built from those three lists.

Example: `Shares 3 of 4 listed skills (Machine Learning, NLP, Python). Interest overlap:
Research Methods.`

An opportunity with no skills cannot be scored and says so rather than returning a misleading
zero.

## Ordering and ties

Results sort by score descending, then by candidate name, so two candidates on the same score
appear in a stable order rather than in database order.

## What the score is not

- It is not a prediction of performance. It measures vocabulary overlap between a posting and a
  profile.
- It does not read CVs, grades or publications. Only the declared skill lists.
- It is not personalised by history: no clicks, no previous applications, no feedback loop.
- It does not account for seniority beyond the `level` field on the posting, which is shown to the
  reader but not weighted in the score.

Those are honest limits of a first version. The engine is deliberately small and pure so the next
version can add weights without touching the interface.

## Changing the behaviour

| Goal | Change |
| --- | --- |
| Trust interests more | raise `INTEREST_WEIGHT` (env var or the constant) |
| Weight some skills higher | give `build_opportunity_vector` per-skill weights |
| Require a minimum match | filter on `score` in `rank_candidates_for` |
| Add recency or seniority | add dimensions to both vectors, never to one side only |
