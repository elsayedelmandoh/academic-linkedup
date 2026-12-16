# API reference

Base URL: `http://localhost:8000/api/`

All endpoints except token and registration require a token:

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/token/ \
  -d 'username=nour.hassan@example.edu&password=demo12345' | jq -r .token)
curl -H "Authorization: Token $TOKEN" http://localhost:8000/api/opportunities/
```

List endpoints are paginated at 25 per page (`?page=`).

## Authentication

### `POST /api/auth/token/`

Form-encoded `username` (email) and `password`. Returns `{"token": "..."}`.

### `POST /api/auth/register/`

```json
{
  "email": "new.student@example.edu",
  "full_name": "New Student",
  "password": "at-least-8-characters",
  "role": "student",
  "institution_name": "Only for role=university"
}
```

Returns `201` with `{"token": "...", "user": {...}}`. Roles: `student`, `teacher`, `university`.
A profile row is created with the account.

### `GET /api/auth/me/`

The signed-in account: `id`, `email`, `full_name`, `role`.

### `GET /api/skills/`

The skill vocabulary: `[{"name": "Python", "slug": "python"}, ...]`.

## Opportunities

### `GET /api/opportunities/`

Filters: `?kind=teaching|research|internship|scholarship|full_time`, `?city=Giza`,
`?skill=python`.

```json
{
  "count": 6,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "university": 1,
      "university_name": "Nile Valley University",
      "title": "Assistant lecturer, machine learning",
      "description": "Teach two tutorial groups per term ...",
      "kind": "teaching",
      "level": "graduate",
      "city": "Giza",
      "skills": ["python", "machine-learning", "deep-learning", "teaching"],
      "is_active": true,
      "created_at": "2026-12-16T15:00:00Z",
      "match_count": 7
    }
  ]
}
```

### `POST /api/opportunities/`

University accounts only; anyone else gets `400`. The posting is attached to the caller's
university profile and candidates are ranked immediately.

```json
{
  "title": "Assistant lecturer, machine learning",
  "description": "Teach two tutorial groups per term ...",
  "kind": "teaching",
  "level": "graduate",
  "city": "Giza",
  "skills": ["python", "machine-learning", "teaching"]
}
```

### `GET /api/opportunities/{id}/candidates/`

Posting university only (`403` otherwise). Every candidate, best first, with the breakdown:

```json
{
  "opportunity": "Research assistant, Arabic NLP",
  "count": 7,
  "candidates": [
    {
      "candidate": "Nour Hassan",
      "kind": "student",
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

## Recommendations

### `GET /api/recommendations/`

Student or teacher accounts. Every active opportunity, best first, with the same breakdown shape
as above plus `opportunity_id`, `title` and `university`.

## Applications

### `GET /api/applications/`

Scoped by role: a candidate sees their own, a university sees applications to its postings, an
administrator sees all.

### `POST /api/applications/`

```json
{"opportunity": 2, "note": "Two years of retrieval work in Python."}
```

`applicant` is taken from the token. A second application to the same posting returns `400`.

## Profiles

| Endpoint | Notes |
| --- | --- |
| `GET` `PATCH` `/api/students/{id}/` | Owner writes; `skills` and `interests` are lists of skill slugs |
| `GET` `PATCH` `/api/teachers/{id}/` | Owner writes; `subjects` is a list of skill slugs |
| `GET` `PATCH` `/api/universities/{id}/` | Owner writes; `name`, `city`, `website`, `description` |

Writing to a profile recalculates nothing by itself; the next recommendation or shortlist request
re-scores with the new skills.

## Errors

| Status | Meaning |
| --- | --- |
| `400` | Validation failed; the body names the field |
| `401` / `403` | No token, or the account is not allowed to do this |
| `404` | No such object, or not visible to this account |
