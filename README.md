# Projecte d'investigació

A Django application that stores the research data of an art history PhD: works, sources, bibliography, authors and contacts.

## Setup

You need [uv](https://docs.astral.sh/uv/) and a local MySQL server.

```bash
uv sync
cp src/app.ini.template src/app.ini   # fill in your database and SECRET_KEY
cd src
uv run python manage.py migrate
uv run python manage.py runserver
```

[docs/deploy.md](docs/deploy.md) explains how to create a `SECRET_KEY`, back up and publish.

## Working with AI agents

Agents work on their own database, a copy of your local MySQL one without contacts or users. Create it in your own terminal, from the folder of the local MySQL environment (`projecte-investigacio-env`, next to this one):

```bash
./dev backup
./dev manage migrate
./dev manage setup_agent_db --admin-cnf "$PWD/mysql/root.cnf"
```

Run the last command again for a fresh copy. It only reads from your database. MySQL must be running while an agent works: `./dev start`.

On another computer, configure `app.ini` for a local MySQL server and run `uv run python manage.py setup_agent_db` from `src/`. It asks for a MySQL administrator.

For each change:

1. Start a new Claude Code session and describe one result, such as "add a language field to bibliographic resources and let me filter by it".
2. For anything large, ask for a plan first.
3. The agent works on a branch, runs the checks and opens a pull request.
4. Try it on the agent database, then merge if you like it:

   ```bash
   cd src
   ENVIRONMENT=AGENT uv run python manage.py migrate
   ENVIRONMENT=AGENT uv run python manage.py createsuperuser   # after each setup_agent_db
   ENVIRONMENT=AGENT uv run python manage.py runserver
   ```

5. Publish it with [docs/deploy.md](docs/deploy.md).

| File | Purpose |
| --- | --- |
| [CLAUDE.md](CLAUDE.md) | Rules agents read in every session. Add one when an agent repeats a mistake. |
| [.claude/skills](.claude/skills) | Guides for models, pages and exports |
| [.claude/settings.json](.claude/settings.json) | What agents may do without asking, and what is blocked |
| [scripts/check.sh](scripts/check.sh) | Checks that must pass before a commit |
| [docs/backlog.md](docs/backlog.md) | Known problems |

The blocks prevent mistakes, but they are not a sandbox: an agent runs as your own Linux user. Keep reading what it asks permission for.
