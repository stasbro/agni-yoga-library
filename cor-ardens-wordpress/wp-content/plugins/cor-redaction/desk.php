<?php
namespace CorArdens\Desk;
defined('ABSPATH') || exit;
$asset = fn($file) => esc_url(plugins_url($file,__FILE__).'?v='.filemtime(__DIR__.'/'.$file));
$url = home_url('/redaction/');
$people = $signed && chief() && trim($wp->request,'/')==='redaction/users';
$editing = $signed && !$people && trim($wp->request,'/') !== 'redaction';
?>
<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title><?= $people?'Пользователи':($editing?'Статья':(chief() || !$signed?'Редакторская':'Авторская')) ?> · Cor Ardens</title>
<link rel="icon" type="image/svg+xml" href="<?= $asset('favicon.svg') ?>">
<link rel="stylesheet" href="<?= $asset('archive.css') ?>">
<link rel="stylesheet" href="<?= $asset('desk.css') ?>">
<script defer src="<?= $asset('desk.js') ?>"></script>
</head>
<body data-chief="<?= (int)chief() ?>" data-account="<?= esc_url(rest_url('agni/v1/account/')) ?>" data-nonce="<?= $signed ? esc_attr(wp_create_nonce('cor_desk')) : '' ?>">
<?php if (!$signed):
$media=glob(__DIR__.'/login-media/*.gif');
?>
<div class="entry-layout">
<section class="intro">
<a class="wordmark" href="<?= esc_url($url) ?>">COR ARDENS</a>
<?php if($media): ?><img class="history" src="<?= $asset('login-media/'.basename($media[array_rand($media)])) ?>" alt=""><?php endif ?>
<h1>Редакторская<br> Cor Ardens</h1>
</section>
<?php endif ?>
<div class="<?= $signed ? ($editing?'editing':'shell') : 'guest' ?>">
<main class="main" id="top">
<header class="brand">
<?php if ($signed): ?>
<a class="wordmark" href="<?= esc_url($url) ?>">COR ARDENS</a>
<?php if ($editing): ?>
<a class="journal-action" href="<?= esc_url($url) ?>">Статьи</a>
<?php else: ?>
<a class="journal-action" id="create" href="<?= esc_url($url.'new/') ?>">Добавить статью</a>
<?php endif ?>
<button id="menu-open" class="square" aria-label="Меню" aria-haspopup="dialog" aria-controls="desk-menu" aria-expanded="false"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h18M3 17h18"/></svg></button>
<dialog id="desk-menu" aria-label="Меню">
<button class="square" id="menu-close" aria-label="Закрыть"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="m3 3 14 14M17 3 3 17"/></svg></button>
<div class="identity"><span class="desk-name"><?= esc_html(wp_get_current_user()->display_name) ?></span><small><?= esc_html(wp_get_current_user()->user_email) ?></small></div>
<nav aria-label="Разделы кабинета">
<a href="<?= esc_url($url) ?>"><?= chief()?'Редакторская':'Авторская' ?></a>
<?php if(owner_admin()): ?><a href="<?= esc_url(admin_url()) ?>">Админка</a><?php endif ?>
<?php if(chief()): ?><a id="authors-open" href="<?= esc_url($url.'users/') ?>">Пользователи</a><?php endif ?>
</nav>
<div class="desk-menu-footer"><a class="desk-exit" href="<?= esc_url(wp_logout_url($url)) ?>"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h5M14 7l5 5-5 5M9 12h10"/></svg>Выход</a>
<button id="theme" class="themeToggle" aria-label="Сменить тему" title="Сменить тему"></button></div>
</dialog>
<?php else: ?><div class="brandActions"><button id="theme" class="themeToggle" aria-label="Сменить тему"></button></div><?php endif ?>
</header>
<?php if ($signed && !$editing): ?><header class="hero">
<div class="eyebrow">Журнал Cor Ardens</div>
<h1><?= $people?'Пользователи':(chief()?'Редакторская':'Авторская') ?></h1>
</header><?php endif ?>
<?php if (!$signed): ?>
<div class="auth-panel"><h2 id="entry-title">Войти</h2>
<p>Введите почту и пароль, чтобы продолжить.</p>
<p class="hint">Одноразовый пароль пришлём на почту. Доступ открывает редактор.</p>
<?php if(is_user_logged_in()): ?><p>У текущего профиля нет доступа. Войдите как автор или обратитесь к редактору.</p><?php endif ?>
<form id="auth">
<label>Электронная почта<input type="email" required name="email" autocomplete="email" maxlength="254"></label>
<button class="primary">Получить код</button>
</form>
<form id="verify" hidden>
<label>Код из письма<input name="code" pattern="[0-9]{5}" maxlength="5" inputmode="numeric" autocomplete="one-time-code" required></label>
<button class="primary">Войти</button>
<button type="button" class="smallbtn" id="again">Изменить адрес</button>
</form>
<p id="notice" role="status"></p>

</div>
<?php else: ?>

<?php if($people): ?>
<section class="directory" aria-label="Управление пользователями">
<div class="pills" id="lists"><button class="pill active" data-entity="users" aria-pressed="true">Пользователи <span class="pillcount"></span></button><button class="pill" data-entity="subscribers" aria-pressed="false">Подписчики <span class="pillcount"></span></button></div>
<div class="toolrow"><label class="search"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/></svg><input type="search" id="person-filter" placeholder="Имя или почта" aria-label="Имя или почта"></label>
<button class="smallbtn" id="reload">Обновить</button><button class="smallbtn" id="csv">Экспорт CSV</button></div>
<p id="people-status" role="status"></p>
<table><thead><tr><th scope="col">Имя</th><th scope="col">Электронная почта</th><th scope="col" id="date-heading">Дата регистрации</th><th scope="col">Действия</th></tr></thead><tbody id="people-list"></tbody></table>
</section>
<dialog id="person-edit" aria-labelledby="person-title">
<form id="person-form"><h2 id="person-title">Редактировать запись</h2>
<label>Имя<input name="name" maxlength="120"></label>
<label>Электронная почта<input type="email" name="email" required maxlength="100"></label>
<p id="edit-hint">Смена почты завершит сеансы пользователя. Избранное и закладки сохранятся.</p>
<p role="alert" id="person-error"></p>
<div class="submit"><button type="button" class="smallbtn" id="cancel-person">Отмена</button><button class="primary">Сохранить</button></div></form></dialog>
<?php endif ?>
<div id="archive" <?= $editing || $people ? 'hidden' : '' ?>>
<div class="toolbar">
<div class="toolrow">
<div class="search"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/></svg><input id="search" type="search" placeholder="Поиск по заголовкам и текстам…" aria-label="Поиск по статьям"><button type="button" id="clear-search" hidden aria-label="Очистить поиск"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 5 14 14M5 19 19 5"/></svg></button></div>
<select id="month" aria-label="Выбрать месяц"><option value="">Все месяцы</option></select>

</div>
<div class="filter-line"><div class="pills" id="rubrics"></div><select id="sort-author" aria-label="Автор"><option value="">Все авторы</option></select></div></div>
<div class="actions"><span class="resultline" id="count"></span>
<div class="actiongroup"><button class="smallbtn" id="collapse">Свернуть всё</button>
<button class="smallbtn" id="expand">Раскрыть всё</button></div></div>
<p id="notice" role="status"></p>
<div id="cards" class="cards" aria-busy="true"><div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div></div>

</div>
</main>
<button hidden id="to-top" type="button" aria-label="К началу" title="К началу"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 15 7-7 7 7"/></svg></button>
<section id="editor" <?= !$editing ? 'hidden' : '' ?>>

<h1 id="modal-title" class="skeleton">Статья</h1><div id="loading-edit" class="skeleton"></div>
<form id="edit" hidden>
<label class="title-field"><span>Заголовок</span><output id="title-count" for="article-title" aria-label="Символов в заголовке">0</output>
<input id="article-title" name="title" required maxlength="35" aria-describedby="title-limit"></label>
<small id="title-limit" hidden>Максимум 35 символов. Прежний заголовок можно оставить без изменений.</small>
<label id="format">Текст статьи</label>
<div class="editor-tools">
<button type="button" id="bold" aria-label="Жирный" title="Жирный (Ctrl или ⌘ + B)"><strong>Ж</strong></button>
<button type="button" id="italic" aria-label="Курсив" title="Курсив (Ctrl или ⌘ + I)"><em>К</em></button>
<button type="button" id="link">Ссылка</button>
<button type="button" id="quote">Цитата</button>
<button type="button" id="heading">Подзаголовок</button>
</div>
<div id="body" class="prose" contenteditable="true" role="textbox" aria-multiline="true" aria-required="true" aria-labelledby="format" spellcheck="true"></div>
<input type="hidden" name="body"><input type="hidden" name="format" value="html">
<label for="tags" id="tag-help">Категории. Разделяйте хэштеги пробелом или нажмите Enter</label>
<div id="badges"><input id="tags" placeholder="#Теософия" autocomplete="off"></div>
<input type="hidden" name="category">
<label for="file">Обложка для карточки (необязательно) · JPEG, PNG, WebP до 2 МБ</label>
<input id="file" type="file" accept="image/png,image/jpeg,image/webp" name="image">
<div class="attachment" id="attachment" hidden>
<img id="preview" alt="Обложка" hidden>
<span id="file-label"></span>
<button type="button" id="remove-cover" aria-label="Удалить обложку" title="Удалить обложку">×</button></div>
<input type="hidden" name="remove_cover" value="0">
<div class="submit">
<button type="submit" value="save" id="save" class="primary">Сохранить</button>
<?php if (chief()): ?><button type="submit" value="publish" id="publish" class="primary">Опубликовать в журнале</button><?php endif ?>
</div>
<div role="alert" id="error"></div>
<div id="done" role="status" hidden><p></p><a id="published-link" hidden>Открыть статью в журнале</a><a href="<?= esc_url($url) ?>">Вернуться к статьям</a></div>
</form>
</section>
<dialog id="link-box" aria-labelledby="link-title">
<header><h2 id="link-title">Добавить ссылку</h2><button type="button" class="close" aria-label="Закрыть"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 5 14 14M5 19 19 5"/></svg></button></header>
<form><label>Текст ссылки<input required name="caption"></label>
<label>Адрес<input type="url" name="url" required pattern="https?://.+" placeholder="https://"></label>
<button class="primary">Вставить</button></form>
</dialog>
<footer class="desk-footer"><span>Dieu premier servi</span><a href="<?= esc_url(home_url('/faq/')) ?>">О библиотеке</a>
<p>© <?= esc_html(wp_date('Y')) ?> Библиотека Cor Ardens<br><a href="mailto:box@corardens.ru">box@corardens.ru</a></p></footer>
<dialog id="confirmation" aria-labelledby="question">
<h2 id="question"></h2>
<div class="submit"><button type="button" class="cancel" autofocus>Отмена</button><button type="button" class="primary" id="accept"></button></div>
</dialog>
<?php endif ?>
<?php if (!$signed): ?></main></div><?php endif ?>
</div></body></html>
