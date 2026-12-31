import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from kaio import Options

from main.agent_db import agent_database

opts = Options()

# "ENVIROMENT" is an old misspelling that existing configurations may still use.
# Environment variables win over the file, whichever spelling each one uses.
ENVIRONMENT = str(
    os.environ.get("ENVIRONMENT")
    or os.environ.get("ENVIROMENT")
    or opts.get("ENVIRONMENT")
    or opts.get("ENVIROMENT")
    or "DEVELOP"
).upper()

# Claude Code sets CLAUDECODE in every command it runs. app.ini points to real
# research data, so an agent must never get as far as opening that connection.
if os.environ.get("CLAUDECODE") and ENVIRONMENT != "AGENT":
    raise ImproperlyConfigured(
        "AI agents may only run this project with ENVIRONMENT=AGENT."
    )


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/4.2/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
if ENVIRONMENT == "AGENT":
    SECRET_KEY = "agent-database-only-not-a-secret"
else:
    SECRET_KEY = str(opts.get("SECRET_KEY") or "")
    if not SECRET_KEY:
        raise ImproperlyConfigured(
            "SECRET_KEY is missing from app.ini. See docs/deploy.md to create one."
        )

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = opts.get("DEBUG", True)


ALLOWED_HOSTS = ["miqvm.pythonanywhere.com", "127.0.0.1", "localhost"]


# Application definition

INSTALLED_APPS = [
    "main",
    "items",
    "people",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "kaio",
    "django_extensions",
    "dal",
    "dal_select2",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "main.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# Database
# https://docs.djangoproject.com/en/4.2/ref/settings/#databases


if ENVIRONMENT == "AGENT":
    DATABASES = {"default": agent_database()}
elif ENVIRONMENT == "PROD":
    DATABASES = {
        "default": {
            "ENGINE": opts.get("DATABASE_ENGINE"),
            "NAME": opts.get("DATABASE_NAME"),
            "USER": opts.get("DATABASE_USER"),
            "PASSWORD": opts.get("DATABASE_PASSWORD"),
            "HOST": opts.get("DATABASE_HOST"),
            "OPTIONS": {
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
                "charset": "utf8mb4",
                "autocommit": True,
            },
        }
    }
    WSGI_APPLICATION = "main.wsgi.application"
else:
    DATABASES = {
        "default": {
            "ENGINE": opts.get("DATABASE_ENGINE"),
            "NAME": opts.get("DATABASE_NAME"),
            "USER": opts.get("DATABASE_USER"),
            "PASSWORD": opts.get("DATABASE_PASSWORD"),
            "HOST": opts.get("DATABASE_HOST"),
            "PORT": opts.get("DATABASE_PORT"),
        }
    }


# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# The read-only pages share the login page of the admin.
LOGIN_URL = "admin:login"


# Internationalization
# https://docs.djangoproject.com/en/4.2/topics/i18n/

LANGUAGE_CODE = "ca"
LANGUAGES = [
    ("ca", "Català"),
]
TIME_ZONE = "Europe/Madrid"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.2/howto/static-files/


STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "static"


# Default primary key field type
# https://docs.djangoproject.com/en/4.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
