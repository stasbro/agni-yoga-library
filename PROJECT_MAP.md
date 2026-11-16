# Карта проекта

Сайт — обычные HTML/CSS/JavaScript и PHP, без сборки React. Python запускает локальный сервер, импортирует тексты и формирует статические страницы. Исходный код интерфейса хранится непосредственно в `dist/`.

| Задача | С чего начать | Связанные файлы |
| --- | --- | --- |
| Маршруты, каталог, чтение, содержание, поиск в книге | `dist/app.js`: `route`, `renderMenu`, `wireReaderSearch` | `dist/navigation.js`, `dist/reader-links.js` |
| Карточка и раскрытие описания тетради № 327 | `dist/archive-notebooks.js`: `archiveNotebook327Card`, `archiveNotebookDetails`, `wireArchiveNotebookDetails` | `dist/style.css`: `.archive-reader-info-327`, `[data-notebook="327"]` |
| Сноски и окна примечаний | `dist/reader-ui.js`: `annotatedHTML`, `showAnnotation`, `closeAnnotation` | `safe_markup.py`, `dist/style.css`: `.note-number`, `.annotation-close` |
| Избранное, папки, комментарии и выделения | `dist/favorites.js` | `dist/account.js`, `tests/favorite_*`, `tests/notebook_card_test.cjs` |
| Вход и синхронизация | `dist/account.js`, `dist/api/account.php` | `account_backend.py`, `local_mail.py`, `tests/test_state_security.py`, `tests/account_sync_security_test.cjs` |
| Общий поиск и морфология | `dist/api/search.php`, `search_backend.py` | `dist/api/morphology.php`, `morphology.py`, `dist/morphology.js` |
| Офлайн-книги и кэш браузера | `dist/offline.js`, `dist/sw.js` | `dist/manifest.webmanifest` |
| Подборки Урусвати и ссылки на письма | `dist/urusvati.js` | `import_urusvati*.py`, `audit_urusvati_sources.py` |
| Импорт двух DOCX тетрадей | `import_archive_notebooks.py` | Локальные `sources/notebooks/`, `dist/data/84.json` и `85.json`; `tests/test_archive_notebooks.py` |
| Статические страницы, SEO, версии ресурсов | `build_pages.py`, `templates/app.html` | `dist/seo.js`, `dist/navigation.js` |
| О проекте, правовые страницы | `dist/legal.js`, `faq_content.json`, `dist/legal/*.html` | `build_pages.py` |
| Локальный сервер | `serve.py` | `account_backend.py`, `search_backend.py`, `local_backups.py` |
| Публикация | `server-tools/build_release.py` | `dist/.htaccess`, `tests/test_release_security.py` |
| Telegram | `server-tools/telegram-cli.php` | `server-tools/rustelekom/`; пул текстов и секреты остаются локальными |

## Что не нужно читать для обычной правки

Сканы и другие бинарные файлы, книги `dist/data/`, автоматически созданные страницы `dist/books/`, `dist/notebooks/`, `dist/worlds/`, поисковые JSONL, старые копии сайта, архивы загрузок и резервные копии. Эти материалы не входят в Git. Исключение из Git не удаляет их с диска.

## Идентификаторы

- 84 — архивная тетрадь 278 / номер Урусвати 134 / музейный PDF 236.
- 85 — архивная тетрадь 327 / номер Урусвати 183 / музейный PDF 181.
- Тетрадь 327 начинается со страницы 3; пустые записи 1–2 исключены из навигации без сдвига остальных URL.

## Перед поиском

Уточните раздел по таблице, выполните один точечный поиск по функции или CSS-селектору, прочитайте небольшой связанный участок. Для Graphify потребуется отдельно подключённый удалённый репозиторий и завершённый индекс; локальный Git сам по себе облачный граф не создаёт.
