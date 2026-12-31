---
name: add-export
description: Use before adding exports (CSV, Excel, bibliography formats) or statistics and charts based on the research data.
---

# Exports and analysis

Numbers and references may end up in the thesis, so a wrong result is worse than an error.

1. **Agree on the output.** Ask which columns, order and format the user needs. For bibliographies, ask for the citation style.
2. **Where.** To export a selection, add an admin action, so that filters and searches apply. For analysis, add a management command or a page (see `add-page`).
3. **Check the data exists.** `BibliographicResource` has no publisher, journal, pages or DOI, so a complete citation needs new fields first (see `change-model`). Never fill gaps with guesses.
4. **Missing values.** Leave them empty and say how many records were left out of each statistic. Many dates are optional.
5. **Counting.** Joining several many-to-many relations multiplies rows: use `Count(..., distinct=True)`. A work with two categories counts in both, so say when totals exceed the number of works.
6. **CSV.** Use the `csv` module and start with a UTF-8 byte order mark (`utf-8-sig`), or Excel breaks the Catalan accents. Put an apostrophe before text that starts with `=`, `+`, `-` or `@`.
7. **Privacy.** Do not export contacts unless the user asks for exactly that. Never commit exported files.
8. **Tests.** Compare the full output with an expected result for a few invented records, including accents, empty fields and several authors.
