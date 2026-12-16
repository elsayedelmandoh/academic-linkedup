# Architecture

## Shape of the system

Three Django apps, each owning one part of the domain, plus a `config` package for settings and
URL wiring. There is no service layer beyond `matching/services.py`: views, API viewsets and
management commands all call the same functions, so the interface and the API cannot drift apart.

```
accounts/        User, StudentProfile, TeacherProfile, UniversityProfile
matching/        Skill, Match, engine.py (pure maths), services.py (database glue)
opportunities/   Opportunity, Application
```

## Data model

```
User (email, full_name, role)
 ├── StudentProfile   skills M2M, interests M2M, degree, city, graduation_year
 ├── TeacherProfile   subjects M2M, degree, city, years_experience
 └── UniversityProfile name, city, website
        └── Opportunity  title, kind, level, city, description, skills M2M
               ├── Match      score, matched_skills, missing_skills, interest_hits, explanation
               └── Application applicant FK, note, status
```

- **One user model, four roles.** `role` decides what an account can do: universities post
  opportunities and read shortlists, students and teachers hold profiles and read
  recommendations, administrators see everything. A profile row is created with the account.
- **One skill vocabulary.** `matching.Skill` is the only place a skill name lives. Profile skills,
  profile interests, teacher subjects and opportunity requirements all point at it, which is what
  makes the two vectors comparable at all.
- **Matches are stored.** A `Match` row holds the score and its breakdown for one candidate and
  one opportunity, unique on that pair. It is written whenever a shortlist or a recommendation
  list is computed, so the database keeps the evidence behind every number a page shows.

## Request flow

Ranking candidates for a posting:

```
POST /opportunities/new/            (university)
  → OpportunityCreateView.form_valid
  → matching.services.rank_candidates_for(opportunity)
      → load every StudentProfile and TeacherProfile
      → build a Candidate for each (skills, interests)
      → matching.engine.rank_candidates(candidates, opportunity skill names)
      → persist one Match row per candidate
  → redirect to the posting, which reads those rows back
```

Ranking openings for a candidate:

```
GET /recommendations/               (student or teacher)
  → matching.services.recommend_for_user(user)
      → build the signed-in candidate's vector once
      → score every active opportunity
      → persist Match rows, sort best first
  → template renders score, bar, matched/missing skills and the explanation
```

The API endpoints `/api/recommendations/` and `/api/opportunities/{id}/candidates/` call the same
two service functions, so a score is identical whichever surface asks for it.

## Boundaries worth keeping

- `matching/engine.py` imports nothing from Django. It takes plain names and returns plain
  results, which is why it can be tested without a database and reused outside a request.
- `matching/services.py` is the only module that reads profiles and writes matches.
- Permissions are explicit per surface: `IsOwnerOrReadOnly` for profiles, a university-owner check
  for shortlists, role checks in the page views, and queryset scoping for applications.

## Deliberate limits

- SQLite is the default so a checkout runs with no external service; swap `DATABASES` for
  PostgreSQL in production.
- Scores are recomputed when a shortlist or recommendation page is requested, not on a background
  queue. With a few thousand profiles that is fast enough; beyond that, move
  `rank_candidates_for` behind a task queue and invalidate `Match` rows on profile or posting
  changes.
- There is no email delivery, no file uploads for CVs and no billing. Each would be its own app.
