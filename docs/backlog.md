# Backlog

Known problems, most important first. Remove an entry when it is fixed.

- **Django 4.2 no longer gets security fixes** (support ended in April 2026), and the site is on the internet. Move to 5.2 LTS, checking first which Python version PythonAnywhere uses and that django-kaio works with it.
- **`DEBUG` is on unless `app.ini` turns it off.** On a live site it shows internal details to anyone who triggers an error.
- **Author autocompletes only search the first name**, so typing a surname finds nothing (`people/views.py`).
- **Links in the admin use `format_html` with text that is already formatted**, which skips its escaping and fails on addresses containing `{}` (`items/admin.py`).
- **Consultation dates are shown in UTC** where they are listed by name, because `ConsultationDate.__str__` does not convert to local time. Near midnight the day is wrong.
- **`src/main/static/admin` duplicates files** that Django already provides.
