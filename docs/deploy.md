# Publishing a new version on PythonAnywhere

Only a person does this, never an agent. Open a Bash console on PythonAnywhere, activate the site's virtualenv and go to the project folder.

## Configuration

The settings are in a file called `app.ini`, which is never in git. The project looks for it in the current folder and then in each folder above it.

| Where | File |
| --- | --- |
| Live site | `~/app.ini`, in the home folder and outside the project |
| Your computer | `src/app.ini` |

On the live site it should contain:

- `ENVIRONMENT = PROD`. The old spelling `ENVIROMENT` also works.
- `DEBUG = False`. Before changing it, check in the Web tab that `/static/` points to the `src/static` folder; otherwise the admin loses its styles.
- `SECRET_KEY`, without which the site does not start.

The live site already has its key. To set up a new computer, add one there, **only once**, because a second `[Security]` section makes the file unreadable. This is for `src/app.ini`; change the path if the file is elsewhere:

```bash
printf '\n[Security]\nSECRET_KEY = %s\n' "$(python3 -c 'import secrets; print(secrets.token_hex(40))')" >> src/app.ini
```

To replace an existing key, edit its line instead. That logs everybody out once and deletes no data.

## Every deployment

The site keeps running the old version until the last step.

```bash
cd ~/projecte-investigacio
git log -1 --oneline                    # note it down, to be able to go back
git pull
python3 scripts/backup_db.py ~/app.ini  # stop here if it says BACKUP FAILED
pip install -r requirements.txt
cd src
python manage.py migrate --plan         # read what will change
python manage.py migrate
```

Reload the site in the Web tab, open the admin and check a few records.

Download the backup from the Files tab as well. A copy that is only on PythonAnywhere is lost if the account is.

## Testing a backup

A backup counts only once you have restored it. Do this now, and again every few months:

1. In the Databases tab, create a database named `restore`. Its full name is `<user>$restore`.
2. Load the backup into it. **Check the name twice: this replaces what is in that database.**

   ```bash
   zcat ~/backups/<file>.sql.gz | mysql -h <host> -u <user> -p '<user>$restore'
   ```

3. Compare a few numbers with the admin:

   ```bash
   mysql -h <host> -u <user> -p '<user>$restore' -e 'SELECT COUNT(*) FROM items_directsource; SELECT COUNT(*) FROM people_contact;'
   ```

## If a migration goes wrong

Do not reload the site and do not try more commands. Keep the error message and the backup. Restore the backup into a new database, point `DATABASE_NAME` in `~/app.ini` to it, return to the previous version with `git checkout <commit>`, and reload.
