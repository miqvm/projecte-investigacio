# Projecte d'investigació

Research database for an art history PhD: a Django 4.2 project on MySQL, used through the Django admin. The live site runs on PythonAnywhere and holds irreplaceable research data.

## Data safety

- Work only on the agent database. `ENVIRONMENT=AGENT` is set for you; never change it.
- Never open `app.ini` or a database dump, and never connect to the live site. The user runs `setup_agent_db`, backups and deployments; give them the steps instead.
- The agent database is a copy of the research data without contacts or users. You may read, change and refill it. If it is missing or broken, ask the user to run `setup_agent_db` (see README.md). If MySQL does not answer, ask them to run `./dev start` in `projecte-investigacio-env`.
- This repository is public. Never put research data in code, tests, commits or pull requests: use invented examples, as `populate_db` does.
- Contacts are personal data. If you find a real person's contact details in the agent database, tell the user where, without repeating them.

## Layout

- `src/items`: works and sources (`DirectSource`), bibliography (`BibliographicResource`) and their categories, keywords, materials, places, images and consultation dates.
- `src/people`: contacts, authors and collectives.
- `src/main`: settings, home page, `agent_db.py` (what agents may see) and management commands.
- `src/static` is the committed output of `collectstatic`. Never edit it, or `src/main/static/admin`, by hand.

## Commands

Run `manage.py` from `src/`; elsewhere it finds no tests.

- `scripts/check.sh` (from the root): lint, formatting, migrations and all tests. Must pass before every commit.
- `uv run python manage.py test items.tests.AutocompleteTests`: some tests only.
- `uv run python manage.py populate_db`: add sample data, including contacts.
- `uv run python manage.py runserver`: the site on the agent database. Create a login with `DJANGO_SUPERUSER_PASSWORD=agent uv run python manage.py createsuperuser --noinput --username agent --email agent@example.org`.
- `uv add <package>`, then `uv export --quiet --no-dev --no-hashes --no-header -o requirements.txt`: the live site installs from `requirements.txt`. Ask before adding a dependency.

## Conventions

- Code, comments and commits in English. Everything the user of the site sees in Catalan, including `verbose_name` and `help` texts.
- Follow the neighbouring code: admin classes in `admin.py`, widgets in `forms.py`, autocompletes based on `BasePublicationAutocomplete`.
- Every change in behaviour comes with a test.
- Read the matching skill first: `change-model` for models or migrations, `add-page` for pages outside the admin, `add-export` for exports and statistics.
- `docs/backlog.md` lists known problems. Add what you notice there instead of fixing it along the way.

## Git

1. Start from an updated `main` on a new branch: `feature/<name>` or `fix/<name>`.
2. Make small commits with the prefixes already in use: `feat:`, `fix:`, `docs:`, `chore:`.
3. When `scripts/check.sh` passes, push the branch and open a pull request to `main` with `gh pr create`. Say what changes for the user, how to try it, and whether it has migrations.
4. Stop there. Only the user merges and deploys.
