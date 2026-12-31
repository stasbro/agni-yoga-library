# Working on the Agni Yoga library

Read `PROJECT_MAP.md` first. It maps features to their source files; do not recursively read or index the whole workspace for a small change. Run searches from this repository root and keep output bounded. Search for the relevant function, then read that function and its callers rather than dumping entire minified files.

## Source and generated files

- `dist/*.js`, `dist/style.css`, and `dist/api/*.php` are the actual hand-maintained application sources, despite the directory name. Edit them directly.
- `templates/app.html` is the page shell. `build_pages.py` generates `dist/index.html`, reading pages, route manifests, search indexes and sitemap. `dist/route-migrations.json` is also a large generated mapping and is excluded from Git. Do not patch thousands of generated pages individually.
- Public book data and sanitized assets are included. Keep private account data and access settings out of Git.
- Never inspect or index `private/`, `private-backups/`, old deployment copies, archives or backup trees to answer a source-code question. Do not print credentials, tokens, SMTP settings, user records or session data.
- `CONTENT_RULES.md` governs editorial imports. `NOTEBOOKS_IMPORT_2026-11-17.md` records notebook layout and source ambiguities. Preserve original documents.

## Efficient changes

Use Git status/diff to see what changed. For a UI task start with its mapped JS file and relevant CSS selectors. For content imports start with the importer and one target JSON. For auth/sync start with the client and matching PHP/Python service. Avoid whole-repo reads and repeated full test runs without a new reason.

Check the current public GitHub HEAD before publication.

## Checks and local preview

- Local preview: `python3 -B serve.py` on `http://localhost:8765/` (binds loopback only).
- Python checks: `python3 -B -m unittest discover -s tests -p 'test_*.py'`.
- Relevant JS checks are in `tests/*.cjs`; run them in an available Node runtime. Do not install dependencies simply to satisfy an assumed tool setup.
- Use the packaged public inputs to build the Python site.
- Preserve numeric notebook page URLs, note positions/colours, favourite formatting, and account ownership guards.

Changes stay local unless deployment is requested. Deployment uses `server-tools/build_release.py` and always excludes scans and PDF files; never package the project root, `.git`, personal data or private configuration.

The initial GitHub snapshot `3ab5a5d` is byte-identical to local `f89324a`; web upload created a separate history. See ignored `SOURCE_UPLOAD_VERIFICATION.json` for the verified mapping. Read changed files locally until the remote index is refreshed.

Contents menus must show a meaningful opening sentence alongside the page/paragraph number, rather than repeating the number as the entry title. Notebook 327 is paginated by source spreads, not dates; page labels and headings use the source spread number.

Custom pickers must wrap the selected text in `.picker-label`: flexible width, `min-width:0`, single-line ellipsis, inherited font and colour. The arrow is a separate sibling with a fixed non-shrinking slot. Apply this on all screen sizes. Book body text is PT Serif 18px/25px; reader headings use Agipo Regular/Bold with default letter spacing and kerning.

Search result previews must highlight query matches, show the complete result count and link to a bookmarkable results page. In-book previews and full pages use the shared book-search.js matcher and context excerpt helper; preserve reader controls and notebook metadata on results pages.
