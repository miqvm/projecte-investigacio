import secrets
from configparser import ConfigParser
from getpass import getpass
from pathlib import Path

import MySQLdb
from django.apps import apps
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections, transaction
from django.db.migrations.executor import MigrationExecutor

from main.agent_db import AGENT_DB_NAME, AGENT_INI, SHARED_MODELS, agent_database

LOCAL_HOSTS = ("127.0.0.1", "localhost")


class Command(BaseCommand):
    help = (
        "Creates the database for AI agents, or refreshes it with a new copy of "
        "your local research data, without contacts or users. Only reads from "
        "your own database."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--admin-cnf",
            help="MySQL options file with an administrator's login, to avoid typing it.",
        )

    def handle(self, *args, **options):
        self._check_source()
        if not AGENT_INI.exists():
            self._create_user(options["admin_cnf"])

        connections.databases["agent"] = connections.configure_settings(
            {"default": {}, "agent": agent_database()}
        )["agent"]
        self._recreate_database()
        call_command("migrate", database="agent", verbosity=0)
        self._copy()
        self.stdout.write(self.style.SUCCESS("The agent database is ready."))

    def _check_source(self):
        source = connections["default"]
        if settings.ENVIRONMENT == "AGENT":
            raise CommandError("Run this with your own database, not the agent's.")
        # The live site connects to a remote host, so this also refuses to run there.
        if source.vendor != "mysql" or source.settings_dict["HOST"] not in LOCAL_HOSTS:
            raise CommandError(
                "The project must be using a MySQL database on this computer, but it "
                f"uses {source.vendor} on '{source.settings_dict['HOST']}'."
            )
        if source.settings_dict["NAME"] == AGENT_DB_NAME:
            raise CommandError("The project is using the agent database itself.")

        executor = MigrationExecutor(source)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if pending:
            names = ", ".join(str(migration) for migration, _ in pending)
            raise CommandError(
                f"Your local database has pending migrations ({names}). "
                "Run the 'migrate' command first."
            )

    def _create_user(self, admin_cnf):
        """Create a MySQL user that can only reach the agent and test databases."""
        source = connections["default"].settings_dict
        host, port = source["HOST"], int(source["PORT"] or 3306)
        if admin_cnf:
            if not Path(admin_cnf).is_file():
                raise CommandError(f"Not found: {admin_cnf}")
            login = {"read_default_file": admin_cnf}
        else:
            self.stdout.write(
                "Creating a MySQL user for agents needs a MySQL administrator.\n"
                "Leave the name empty to use the project's own database user."
            )
            admin = input("MySQL administrator: ").strip()
            password = getpass("Password: ") if admin else str(source["PASSWORD"])
            login = {"user": admin or source["USER"], "password": password}
        agent_password = secrets.token_urlsafe(24)

        try:
            db = MySQLdb.connect(host=host, port=port, **login)
            with db.cursor() as cursor:
                user = f"'{AGENT_DB_NAME}'@'%'"
                cursor.execute(f"CREATE USER IF NOT EXISTS {user}")
                cursor.execute(f"ALTER USER {user} IDENTIFIED BY '{agent_password}'")
                for name in (AGENT_DB_NAME, f"test_{AGENT_DB_NAME}"):
                    # An unescaped underscore is a wildcard in GRANT.
                    pattern = name.replace("_", r"\_")
                    cursor.execute(f"GRANT ALL PRIVILEGES ON `{pattern}`.* TO {user}")
            db.close()
        except MySQLdb.Error as error:
            raise CommandError(f"MySQL refused to create the agent user: {error}")

        config = ConfigParser(interpolation=None)
        config["Database"] = {
            "USER": AGENT_DB_NAME,
            "PASSWORD": agent_password,
            "HOST": host,
            "PORT": str(port),
        }
        AGENT_INI.touch(mode=0o600)
        with AGENT_INI.open("w") as file:
            config.write(file)

    def _recreate_database(self):
        """Start from an empty database, as the agent user, which can reach no other."""
        agent = agent_database()
        try:
            db = MySQLdb.connect(
                host=agent["HOST"],
                port=int(agent["PORT"]),
                user=agent["USER"],
                password=agent["PASSWORD"],
            )
            with db.cursor() as cursor:
                cursor.execute(f"DROP DATABASE IF EXISTS `{AGENT_DB_NAME}`")
                cursor.execute(
                    f"CREATE DATABASE `{AGENT_DB_NAME}` CHARACTER SET utf8mb4"
                )
            db.close()
        except MySQLdb.Error as error:
            raise CommandError(
                f"Could not recreate the agent database: {error}. "
                "Delete src/agent.ini and run this again to reset its user."
            )

    def _copy(self):
        models = [apps.get_model(label) for label in SHARED_MODELS]
        links = [
            field.remote_field.through
            for model in models
            for field in model._meta.many_to_many
            if field.related_model in models
        ]
        with transaction.atomic(using="agent"):
            for model in models + links:
                rows = list(model._base_manager.using("default").order_by("pk"))
                model._base_manager.using("agent").bulk_create(rows, batch_size=500)
                self.stdout.write(f"  {model._meta.label}: {len(rows)}")
