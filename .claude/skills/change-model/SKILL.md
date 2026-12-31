---
name: change-model
description: Use before adding or changing a Django model, field or migration in this project, including any new field in the admin. Covers migrations that are safe for the live research data.
---

# Changing a model

The migration will run on irreplaceable data, on MySQL, which cannot undo a migration that fails halfway.

1. **Model.** Add a Catalan `verbose_name`. New fields need `null=True, blank=True` or a default, because existing rows have no value.
2. **Migration.** Run `makemigrations <app> --name <what_it_does>` and read the result. Never edit or delete a migration that is already in `main`.
3. **Stop and ask the user** if the migration removes a model or field, shortens a field, makes one required or unique, or changes its type. Explain which data could be lost. A rename must appear as `RenameField` or `RenameModel`, not as a removal plus an addition.
4. To replace a field, use separate pull requests: add the new one and copy the data; remove the old one only after the user has checked the live site.
5. **Privacy.** Put every new model in `SHARED_MODELS` or `PRIVATE_MODELS` in `src/main/agent_db.py`. Anything about living people that is not published research is private. If a shared model gets a field with personal data, ask the user first.
6. **Admin.** Add the field to the admin class (`DirectSourceAdmin` lists its `fields` one by one). For a relation, add an autocomplete: view, URL and form widget.
7. **Sample data.** Add invented values to `populate_db`. The admin tests open every page with that data.
8. **Try it.** Run `migrate` on the agent database, which has realistic data, then `scripts/check.sh`.
9. In the pull request, write "Has migrations: back up before deploying".
