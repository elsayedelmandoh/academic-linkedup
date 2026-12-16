# Setup and operations

## Requirements

- Python 3.10 or newer
- No external database, cache or message broker for local work

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

The app is then at <http://localhost:8000>. `python manage.py createsuperuser` gives an admin
account for `/admin/`.

## Docker

```bash
docker compose up --build
```

The image installs the requirements, migrates, seeds the demo data and serves on port 8000.
To keep the database between container runs, mount a volume at `/app/data` and set
`DATABASE_PATH=/app/data/db.sqlite3`.

## Demo data

`python manage.py seed_demo` writes three fictional universities, five students, two teachers, six
openings and one application, then ranks every candidate against every posting. It is idempotent:
records are matched on their natural keys and updated, not duplicated.

All seeded accounts use the password `demo12345`:

| Role | Email |
| --- | --- |
| University | `hiring@nilevalley.example.edu` |
| University | `talent@delta-tech.example.edu` |
| University | `jobs@redsea-univ.example.edu` |
| Student | `nour.hassan@example.edu`, `youssef.adel@example.edu`, `salma.fathy@example.edu`, `karim.mostafa@example.edu`, `hana.ibrahim@example.edu` |
| Teacher | `mona.kamel@example.edu`, `tarek.sami@example.edu` |

Reset to a clean state:

```bash
rm db.sqlite3
python manage.py migrate
python manage.py seed_demo
```

## Tests

```bash
python manage.py test
```

The suite uses a throwaway SQLite database and needs no fixtures. Run a single module with
`python manage.py test matching`.

## Configuration

| Variable | Default | Notes |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | development key | Required in production |
| `DJANGO_DEBUG` | `1` | Set `0` in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,0.0.0.0,[::1]` | Comma-separated |
| `DATABASE_PATH` | `db.sqlite3` | Where the SQLite file lives |
| `INTEREST_WEIGHT` | `0.6` | Weight of an interest in the candidate vector |

## Moving to PostgreSQL

Replace the `DATABASES` block in `config/settings.py` with a PostgreSQL backend and add
`psycopg[binary]` to `requirements.txt`. Nothing else in the code is SQLite-specific: the only
JSON columns (`Match.matched_skills` and friends) map to `jsonb` on PostgreSQL.

## Before deploying

- set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0` and a real `DJANGO_ALLOWED_HOSTS`;
- run `python manage.py collectstatic` and serve `staticfiles/` from the web server or a CDN;
- put the app behind HTTPS (secure cookies and HSTS are off by default for local use);
- run `python manage.py migrate --noinput` as part of the release, not on every boot.
