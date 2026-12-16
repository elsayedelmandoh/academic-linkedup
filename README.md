# Academic Linkup

An academic recruitment platform for the Egyptian higher-education sector: universities post
academic openings, students and teachers keep a skill profile, and a cosine-similarity
recommender ranks candidates against every posting and explains the score.

Django, Django REST Framework, a pure-Python matching engine and a server-rendered interface.

## Table of contents

- [Overview](#overview)
- [What it does](#what-it-does)
- [How the matching works](#how-the-matching-works)
- [Quick start](#quick-start)
- [Demo accounts](#demo-accounts)
- [API surface](#api-surface)
- [Tests](#tests)
- [Project layout](#project-layout)
- [Documentation](#documentation)
- [Graduation project](#graduation-project)
- [License](#license)
- [Author](#author)

## Overview

Hiring in academia runs on lists: a faculty posts an opening, a hundred CVs arrive, and someone
reads them in order. Academic Linkup replaces the list with a ranked shortlist. Every posting
declares the skills it needs, every candidate declares the skills they have, and the platform
scores each candidate against each posting with cosine similarity over those two vectors. The
score comes with the reason: which skills matched, which are missing, and which interests overlap.

The platform covers the whole loop:

- a university account posts an opportunity and immediately sees a ranked shortlist;
- a student or teacher account keeps a profile and sees the openings ranked for them;
- candidates apply, and applications are visible to the posting university.

## What it does

- **Four account roles** — student, teacher, university and administrator, on one custom user
  model with email login.
- **Profiles built from a shared skill vocabulary** — one `Skill` table feeds student skills,
  student interests, teacher subjects and opportunity requirements, so the vectors are comparable.
- **Opportunity postings** — teaching, research, internship, scholarship and full-time openings,
  with level, city, description and required skills.
- **Ranked shortlists** — every posting shows every candidate with a score, a score bar, the
  matched and missing skills, and a sentence explaining the number.
- **Ranked openings for candidates** — the same engine, run in the other direction.
- **Applications** — one application per candidate per posting, enforced in the database.
- **REST API and server-rendered pages** — the same data and the same engine behind both.
- **Seed data and a Docker image** — `docker compose up` gives a working platform in one command.

## How the matching works

Each side becomes a sparse vector over skill names.

```
candidate  = { skill: 1.0, ..., interest: 0.6 }
opportunity = { required_skill: 1.0, ... }

score = (A . B) / (||A|| * ||B||)        # cosine similarity, in [0, 1]
```

A listed skill weighs 1.0. An interest weighs 0.6: intent is a real signal, but weaker than a
skill the candidate claims. Because every opportunity dimension weighs the same, the score
answers one question — how much of what this posting asks for does this profile point at.

Two properties matter in practice:

- **Scale-free.** A profile with four skills and one with twelve are compared on direction, not
  size, so padding a profile with unrelated skills lowers the score instead of raising it.
- **Explainable.** The engine returns the matched skills, the missing ones and the interest
  overlap alongside the number, and that breakdown is what the interface and the API show.

Scores are persisted in a `Match` row per candidate and opportunity, so a shortlist is a stored
fact rather than a number recomputed on every page view. The engine itself is pure Python with
no third-party maths dependency: `matching/engine.py` has no imports from Django at all and is
tested on its own.

Full write-up: [`docs/matching.md`](docs/matching.md).

## Quick start

### Docker

```bash
docker compose up --build
```

The container migrates the database, loads the demo data and serves the app on
<http://localhost:8000>.

### Local

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open <http://localhost:8000>. The database is SQLite, created on first migrate; no external
service is needed.

Environment variables (all optional):

| Variable | Default | Purpose |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | development key | Set this before deploying |
| `DJANGO_DEBUG` | `1` | `0` turns debug off |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated hosts |
| `DATABASE_PATH` | `db.sqlite3` | SQLite file location |
| `INTEREST_WEIGHT` | `0.6` | Weight of an interest in the candidate vector |

## Demo accounts

`python manage.py seed_demo` loads three fictional universities, five students, two teachers and
six openings. Every seeded account uses the password `demo12345`.

| Role | Email | Sees |
| --- | --- | --- |
| University | `hiring@nilevalley.example.edu` | Its postings and the ranked shortlist for each |
| Student | `nour@example.edu` | Openings ranked for that profile |
| Teacher | `mona@example.edu` | Openings ranked for that profile |

The seed command is idempotent: run it again and it updates the same records instead of
duplicating them.

## API surface

Token authentication. Get a token with your email and password, then send
`Authorization: Token <key>` on every request.

| Method | Endpoint | Who | What |
| --- | --- | --- | --- |
| `POST` | `/api/auth/token/` | anyone | Exchange email and password for a token |
| `POST` | `/api/auth/register/` | anyone | Create an account (student, teacher or university) |
| `GET` | `/api/auth/me/` | signed in | The current account |
| `GET` | `/api/skills/` | signed in | The skill vocabulary |
| `GET` `POST` | `/api/opportunities/` | signed in / universities | List openings; post one |
| `GET` `PATCH` `DELETE` | `/api/opportunities/{id}/` | signed in / owner | Read or edit one opening |
| `GET` | `/api/opportunities/{id}/candidates/` | posting university | Ranked candidates with scores and explanations |
| `GET` | `/api/recommendations/` | student or teacher | Openings ranked for the signed-in profile |
| `GET` `POST` | `/api/applications/` | signed in | Applications, scoped to the caller |
| `GET` `PATCH` | `/api/students/{id}/` | owner | Student profile and its skills |
| `GET` `PATCH` | `/api/teachers/{id}/` | owner | Teacher profile and its subjects |
| `GET` `PATCH` | `/api/universities/{id}/` | owner | University profile |

Filters on `/api/opportunities/`: `?kind=`, `?city=`, `?skill=<slug>`.

Example — the ranked openings for a student:

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/token/ \
  -d 'username=nour@example.edu&password=demo12345' | jq -r .token)

curl -s http://localhost:8000/api/recommendations/ -H "Authorization: Token $TOKEN" | jq
```

```json
{
  "count": 6,
  "recommendations": [
    {
      "opportunity_id": 2,
      "title": "Research assistant, Arabic NLP",
      "university": "Nile Valley University",
      "score": 0.6939,
      "score_percent": 69.4,
      "matched_skills": ["Machine Learning", "NLP", "Python"],
      "missing_skills": [],
      "interest_hits": ["Research Methods"],
      "explanation": "Shares 3 of 4 listed skills (Machine Learning, NLP, Python). Interest overlap: Research Methods."
    }
  ]
}
```

Full endpoint reference: [`docs/api.md`](docs/api.md).

## Tests

```bash
python manage.py test
```

28 tests cover the cosine maths (identical, disjoint, partial and padded vectors), the scoring
and explanation output, ranking order, score persistence, the REST endpoints (permissions,
validation, sorted recommendations, duplicate applications) and the rendered pages.

## Project layout

```
academic-linkedup/
├── accounts/          # users, roles, the three profile types, auth and profile API
├── matching/          # skill vocabulary, cosine engine, services, stored Match rows
├── opportunities/     # postings and applications, plus their API
├── templates/         # server-rendered pages
├── static/css/        # one stylesheet
├── config/            # settings, URLs, WSGI/ASGI
├── docs/              # architecture, matching, API and setup notes
├── Dockerfile
└── manage.py
```

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — the apps, the data model and how a request moves through them
- [`docs/matching.md`](docs/matching.md) — the vector model, the weighting, worked examples and limits
- [`docs/api.md`](docs/api.md) — every endpoint with parameters, payloads and permissions
- [`docs/setup.md`](docs/setup.md) — local setup, Docker, seeding, environment and deployment notes

## Graduation project

The platform was built as a graduation project at the Faculty of Artificial Intelligence,
Egyptian Russian University, and the printed cover of the project book records it as
*Academic Linkup: Revolutionizing Education In Egypt*.

![Graduation project cover](assets/academic-linkup-graduation-cover.jpg)

| | |
| --- | --- |
| Faculty | Faculty of Artificial Intelligence, Egyptian Russian University |
| Title on the cover | Academic Linkup: Revolutionizing Education In Egypt |
| Instructor | Dr. Mohamed Ali |
| Teaching assistants | Eng. Walid Shaban, Eng. Mohamed Abdeldayem |
| Group of five | El-Sayed El-Mandoh (205038), Ali Ayman Soliman (205049), Ahmed Mostafa (205067), Mohamed Hesham (205090), Ahmed Khattab (205096) |

The cover artwork is bilingual by design and is reproduced here as printed.

## License

MIT — see [LICENSE](LICENSE).

## Author

**Elsayed Elmandoh** — [elsayedelmandoh.github.io](https://elsayedelmandoh.github.io/)
