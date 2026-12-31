---
name: add-page
description: Use before adding or changing a web page outside the Django admin, such as browsing, searching or presenting the research.
---

# Adding a page outside the admin

There are no such pages yet: `/` redirects to the admin. The first one sets the pattern, so agree on its look and purpose with the user before building it.

1. **Access.** The site is on the internet. Every page requires login (`LoginRequiredMixin`, with `LOGIN_URL = "admin:login"`) unless the user explicitly asks for a public one. Test that an anonymous visitor is sent to the login page.
2. **Privacy.** Never show contacts outside the admin. On a public page, ask the user which fields may appear; consultation notes, for example, are working notes.
3. **Code.** Use class-based views in the app that owns the data, and named URLs under that app's prefix. Create one `main/templates/main/base.html` and extend it.
4. **Simple tools.** Use Django templates and plain CSS. Ask before adding a JavaScript framework or a build step.
5. **Text.** Write it in Catalan, with `<html lang="ca">`.
6. **Static files.** Put sources in `<app>/static/<app>/`, run `collectstatic --noinput` and commit the result in `src/static`: the live site serves that folder.
7. **Speed.** Use `select_related` and `prefetch_related` for relations and `paginate_by` for lists.
8. **Tests.** Cover the page with data, with an empty database, and with optional fields left empty.
