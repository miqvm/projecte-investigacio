"""The database AI agents work on: research data without contacts or users."""

from configparser import ConfigParser
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

AGENT_INI = Path(__file__).resolve().parent.parent / "agent.ini"
AGENT_DB_NAME = "investigacio_agent"

# Every model of this project must be in one of these two lists; a test checks it.
# Shared models are copied to the agent database, parents before children.
SHARED_MODELS = [
    "items.Location",
    "items.Category",
    "items.KeyWord",
    "items.Material",
    "items.Image",
    "items.ConsultationDate",
    "people.Collective",
    "people.DirectSourceAuthor",
    "people.BibliographicResourceAuthor",
    "items.DirectSource",
    "items.BibliographicResource",
]
# Private models hold personal data and are never copied.
PRIVATE_MODELS = [
    "people.Contact",
    "people.ContactTag",
]


def agent_database():
    """Return the Django connection settings stored in agent.ini."""
    config = ConfigParser(interpolation=None)
    if not config.read(AGENT_INI):
        raise ImproperlyConfigured(
            "src/agent.ini does not exist. The user (not an agent) has to run: "
            "uv run python manage.py setup_agent_db"
        )
    section = config["Database"]
    return {
        "ENGINE": "django.db.backends.mysql",
        "NAME": AGENT_DB_NAME,
        "USER": section["USER"],
        "PASSWORD": section["PASSWORD"],
        "HOST": section["HOST"],
        "PORT": section["PORT"],
    }


def is_disposable(connection):
    """Tell whether a connection is to the agent database or a test database."""
    name = str(connection.settings_dict["NAME"])
    return name == AGENT_DB_NAME or name.startswith("test_")
