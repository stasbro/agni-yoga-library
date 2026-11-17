# Working on the Agni Yoga library

Read `PROJECT_MAP.md` first. It maps features to their source files; do not recursively read or index the whole workspace for a small change. Run searches from this repository root and keep output bounded. Search for the relevant function, then read that function and its callers rather than dumping entire minified files.

## Source and generated files

- `dist/*.js`, `dist/style.css`, and `dist/api/*.php` are the actual hand-maintained application sources, despite the directory name. Edit them directly.
- `templates/app.html` is the page shell. `build_pages.py` generates `dist/index.html`, reading pages, route manifests, search indexes and sitemap. `dist/route-migrations.json` is also a large generated mapping and is excluded from Git. Do not patch thousands of generated pages individually.
- `dist/data/` contains book texts. `dist/assets/` contains fonts, scans, source DOCX and icons. They remain local and are intentionally outside Git. Read a specific data file only when the task concerns its content; use explicit paths or a targeted `rg --no-ignore` when necessary.
- Never inspect or index `private/`, `private-backups/`, old deployment copies, archives or backup trees to answer a source-code question. Do not print credentials, tokens, SMTP settings, user records or session data.
- `CONTENT_RULES.md` governs editorial imports. `NOTEBOOKS_IMPORT_2026-11-17.md` records notebook layout and source ambiguities. Preserve original documents.

## Efficient changes

Use Git status/diff to see what changed. For a UI task start with its mapped JS file and relevant CSS selectors. For content imports start with the importer and one target JSON. For auth/sync start with the client and matching PHP/Python service. Avoid whole-repo reads and repeated full test runs without a new reason.

Graphify is connected to private `stasbro/agni-yoga-library`. Query the relevant symbols with a small context budget; use outlines before definition bodies. Compare the graph's indexed commit with HEAD, and inspect working-tree changes locally. Never treat a stale graph as current source.

## Checks and local preview

- Local preview: `python3 -B serve.py` on `http://localhost:8765/` (binds loopback only).
- Python checks: `python3 -B -m unittest discover -s tests -p 'test_*.py'`.
- Relevant JS checks are in `tests/*.cjs`; run them in an available Node runtime. Do not install dependencies simply to satisfy an assumed tool setup.
- Notebook importer reads the two local DOCX sources; see its file paths before running it. Building reading pages requires local book JSON and assets, which are not in the source-only repository.
- Preserve numeric notebook page URLs, note positions/colours, favourite formatting, and account ownership guards.

Changes stay local unless deployment is requested. Deployment uses `server-tools/build_release.py` and always excludes scans and PDF files; never package the project root, `.git`, personal data or private configuration.

The initial GitHub snapshot `3ab5a5d` is byte-identical to local `f89324a`; web upload created a separate history. See ignored `SOURCE_UPLOAD_VERIFICATION.json` for the verified mapping. Read changed files locally until the remote index is refreshed.
