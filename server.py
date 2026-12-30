"""
BAR MNG — веб-сервер: раздаёт лендинг и принимает заявки.
Токен бота остаётся на сервере; браузер шлёт только поля формы.

Запуск:  py server.py        (или: py server.py --port 8080)
"""
import asyncio
import html
import json
import logging
import re
import sys
import time
from pathlib import Path

from aiohttp import ClientSession, TCPConnector, web

import config

BASE_DIR = Path(__file__).resolve().parent
LOG_FILE = BASE_DIR / "server.log"

ROLES = {
    "Практик (1 800 ₽)", "Завсегдатай", "Затейник", "Хлебосол", "Соратник",
    "Сомелье смыслов", "Билет 03.02.2027", "Диагностика БОРЩ", "Подбор партнёров",
}

# --- антиспам ---------------------------------------------------------------
_hits: dict[str, list[float]] = {}


def allowed(ip: str) -> bool:
    now = time.time()
    lst = [t for t in _hits.get(ip, []) if now - t < 60]
    lst.append(now)
    _hits[ip] = lst
    return len(lst) <= config.RATE_LIMIT_PER_MINUTE


# --- валидация (повторяет проверки на странице) ----------------------------
def validate(d: dict) -> str | None:
    name = str(d.get("name", "")).strip()
    contact = str(d.get("contact", "")).strip()
    email = str(d.get("email", "")).strip()
    role = str(d.get("role", "")).strip()

    if not name or len(name) > 100:
        return "Укажите, пожалуйста, имя."
    if not contact or len(contact) > 100:
        return "Укажите телефон или Telegram."
    is_tg = re.fullmatch(r"@?[a-zA-Z0-9_]{5,32}", contact) and contact.startswith("@")
    digits = re.sub(r"\D", "", contact)
    is_phone = re.fullmatch(r"[\d\s()+-]+", contact) and 10 <= len(digits) <= 15
    if not (is_tg or is_phone):
        return "Укажите корректный телефон (от 10 цифр) или Telegram (@username)."
    if role not in ROLES:
        return "Выберите роль или формат участия."
    if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        return "Проверьте корректность Email."
    if not d.get("consent"):
        return "Нужно согласие на обработку персональных данных."
    return None


def build_message(d: dict) -> str:
    e = lambda s: html.escape(str(s))  # noqa: E731
    now = time.strftime("%d.%m.%Y %H:%M:%S")
    lines = [
        "🔥 <b>Новая заявка BAR MNG</b>",
        f"👤 Имя: {e(d['name'])}",
        f"📞 Контакт: {e(d['contact'])}",
    ]
    if d.get("email"):
        lines.append(f"📧 Email: {e(d['email'])}")
    if d.get("city"):
        lines.append(f"🏙 Город: {e(d['city'])}")
    lines.append(f"🎭 Роль / формат: {e(d['role'])}")
    if d.get("test_role"):
        lines.append(f"🧪 Тест БОРЩ: {e(d['test_role'])}")
    if d.get("ref"):
        lines.append(f"🔗 Ref-код: {e(d['ref'])}")
    lines += ["✅ Согласие ПД: получено", f"⏰ Дата-время: {now}"]
    return "\n".join(lines)


async def send_to_admin(text: str) -> None:
    url = f"https://api.telegram.org/bot{config.ADMIN_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": config.ADMIN_ID, "text": text, "parse_mode": "HTML"}
    if config.PROXY_URL:
        from aiohttp_socks import ProxyConnector
        connector = ProxyConnector.from_url(config.PROXY_URL)
    else:
        connector = TCPConnector()
    async with ClientSession(connector=connector) as s:
        async with s.post(url, json=payload, timeout=aiohttp_timeout()) as r:
            if r.status != 200:
                body = await r.text()
                raise RuntimeError(f"Telegram {r.status}: {body[:200]}")


def aiohttp_timeout():
    from aiohttp import ClientTimeout
    return ClientTimeout(total=20)


# --- handlers ---------------------------------------------------------------
# Отдавать только файлы сайта. НИКОГДА не add_static("/", BASE_DIR):
# иначе наружу уходят config.py с токеном, server.log и .git.
STATIC_DIRS = {".jpg", ".jpeg", ".png", ".webp", ".svg", ".gif", ".ico", ".css", ".js", ".woff", ".woff2", ".webmanifest", ".json"}
STATIC_PREFIX = ("logo-", "book.", "bar.", "city.", "eagle.", "founder.", "alero.", "manifest", "sw.", "icon", "favicon")


async def static_file(request: web.Request) -> web.FileResponse:
    name = request.match_info["name"]
    p = (BASE_DIR / name).resolve()
    if (
        p.parent != BASE_DIR.resolve()
        or p.suffix.lower() not in STATIC_DIRS
        or not name.startswith(STATIC_PREFIX)
        or not p.is_file()
    ):
        raise web.HTTPNotFound()
    return web.FileResponse(p, headers={"Cache-Control": "public, max-age=86400"})


async def index(request: web.Request) -> web.FileResponse:
    return web.FileResponse(BASE_DIR / "index.html")


async def api_lead(request: web.Request) -> web.Response:
    # За nginx реальный IP в X-Forwarded-For
    ip = (request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote or "?")
    if not allowed(ip):
        return web.json_response({"ok": False, "error": "Слишком много попыток. Попробуйте через минуту."}, status=429)

    try:
        d = await request.json()
    except Exception:
        d = {}
    for k in ("name", "contact", "email", "city", "role", "test_role", "ref"):
        d[k] = str(d.get(k, ""))[:200]

    err = validate(d)
    if err:
        return web.json_response({"ok": False, "error": err}, status=400)

    try:
        await send_to_admin(build_message(d))
    except Exception as e:
        logging.error("Не удалось отправить заявку: %r", e)
        return web.json_response(
            {"ok": False, "error": "Не удалось отправить заявку. Напишите нам в Telegram."},
            status=502,
        )
    return web.json_response({"ok": True})


async def api_health(request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "project": config.PROJECT_NAME})


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8")],
    )
    if config.ADMIN_BOT_TOKEN.startswith("ВСТАВЬТЕ"):
        sys.exit("Заполните ADMIN_BOT_TOKEN в config.py")

    port = config.PORT
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])

    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/index.html", index)
    app.router.add_get("/{name}", static_file)
    app.router.add_post("/api/lead", api_lead)
    app.router.add_get("/api/health", api_health)

    logging.info("%s запущен: http://%s:%s", config.PROJECT_NAME, config.HOST, port)
    web.run_app(app, host=config.HOST, port=port, print=None)


if __name__ == "__main__":
    main()
