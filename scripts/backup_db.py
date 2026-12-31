"""Save a compressed copy of the database that app.ini points to.

Needs mysqldump, so run it on the live site: python3 scripts/backup_db.py ~/app.ini
Copies are kept in ~/backups and never deleted.
"""

import gzip
import os
import subprocess
import sys
from configparser import ConfigParser
from datetime import datetime
from pathlib import Path

APP_INI = Path(__file__).resolve().parent.parent / "src" / "app.ini"


def main():
    config = ConfigParser()
    path = sys.argv[1] if len(sys.argv) > 1 else APP_INI
    if not config.read(path):
        sys.exit(f"Not found: {path}. Pass the location of app.ini as an argument.")
    options = {
        name: value for section in config for name, value in config[section].items()
    }

    command = [
        "mysqldump",
        f"--host={options['database_host']}",
        f"--port={options.get('database_port') or 3306}",
        f"--user={options['database_user']}",
        "--single-transaction",
        "--no-tablespaces",
        "--set-gtid-purged=OFF",
        "--default-character-set=utf8mb4",
        options["database_name"],
    ]
    environment = {**os.environ, "MYSQL_PWD": options["database_password"]}
    result = subprocess.run(command, env=environment, stdout=subprocess.PIPE)
    if result.returncode != 0 or b"-- Dump completed" not in result.stdout[-200:]:
        sys.exit("BACKUP FAILED. Do not migrate.")

    folder = Path.home() / "backups"
    folder.mkdir(mode=0o700, exist_ok=True)
    target = folder / f"investigacio-{datetime.now():%Y%m%d-%H%M%S}.sql.gz"
    target.touch(mode=0o600)
    target.write_bytes(gzip.compress(result.stdout))
    tables = result.stdout.count(b"CREATE TABLE")
    print(f"Backup saved: {target} ({tables} tables, {target.stat().st_size} bytes)")


main()
