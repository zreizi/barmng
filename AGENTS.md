# barmng — сайт BAR MNG + приём заявок

Карта проекта. Читать это, а не весь код. Актуальные номера строк: `py tools\outline.py barmng\index.html` / `barmng\server.py`.
Картинки (`*.jpg.png`, ~10 МБ) — бинарники, не читать.

## Что делает
`index.html` (лендинг) + `server.py` (aiohttp): `GET /` → сайт, `GET /static/{name}` → только белый список файлов,
`POST /api/lead` → заявка в @barmng_leads_bot через админ-бота, `GET /api/health`. Токенов на фронте нет.
GitHub: `zreizi/barmng` (доступ через `gh`).

## Файлы
| Файл | Назначение |
|---|---|
| `index.html` | Лендинг, 830 строк (карта блоков ниже) |
| `server.py` | Сервер, 187 строк: статика, API, валидация, антиспам |
| `config.py` | Реальный конфиг (токен, ADMIN_ID, HOST/PORT, лимит заявок) — в `.gitignore` |
| `config.example.py` | Шаблон конфига |
| `*.jpg.png` | 7 картинок лендинга (~10 МБ; сжать — задача № 11) |
| `server.log` | Лог UTF-8 |
| `_archive/` | Старая версия сайта и прототип Gemini — только справка, наружу не отдаются, не читать без нужды |

## index.html — карта блоков
| Блок | Строка |
|---|---|
| Tailwind CDN (убрать — задача № 10) | L13 |
| Инлайн-стили `<style>` | L51 |
| Шапка / меню | L130 / L150 |
| Первый экран (hero) | L171 |
| Диагностика БОРЩ (`#borsch`) | L317 |
| 6 ролей (`#roles`) | L347 |
| Контраст «до/после» (`#contrast`) | L369 |
| Форма заявки (`#form`, `<form id="leadForm">`) | L412 / L427 |
| Контакты, футер | L502 |
| JS: валидация формы, тест БОРЩ, отправка | L538–L830 |

## Что исправить → куда идти
| Задача | Где |
|---|---|
| Текст / блок / картинка на странице | `index.html` — блок по таблице выше |
| Список ролей в форме | `index.html` (select в форме) и `ROLES` в `server.py` (L23) — держать одинаковыми |
| Валидация заявки на сервере | `validate()` (L41) |
| Текст уведомления в Telegram | `build_message()` (L65); отправка `send_to_admin()` (L86) |
| Антиспам / лимит с IP | `allowed(ip)` (L32), `RATE_LIMIT_PER_MINUTE` в `config.py` |
| Что отдаётся наружу | `STATIC_DIRS` / `STATIC_PREFIX` (L109), `static_file()` (L113) |
| Порт / хост | `config.py`: `HOST`, `PORT` |
| Хостинг (задача № 12) | нужны VPS + домен: systemd- unit, nginx + SSL перед `py server.py` |

## Запуск / перезапуск
1. Остановить старый процесс `py server.py` (pid показывает `py tools\check_all.py`).
2. `Start-Process powershell -WorkingDirectory "I:\pogrammirowanie\Bots\barmng" -ArgumentList '-NoExit','-Command','py server.py'`
3. Проверка: `http://127.0.0.1:8080/api/health` → `{"ok": true}`; `/config.py` → 404; страница открывается, форма отправляется.
   Снаружи VPN проверять через `curl.exe` (например `curl.exe -s -m 6 -w " %{http_code}" http://127.0.0.1:8080/api/health`): `Invoke-WebRequest` и Python `urllib` без обхода прокси ходят через системный прокси Hiddify и получают обрыв соединения — это ложный «сайт не отвечает».
4. После правок: `git add -A && git commit -m "..." && git push` (внутри `barmng/`).

## Нельзя ломать
- Никогда `add_static("/", BASE_DIR)` — наружу уйдут `config.py` с токеном, `.git`, логи.
- Токены только в `config.py`; лог — в файл, UTF-8; сервер повторяет валидацию полей.
