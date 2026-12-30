"""Конфигурация BAR MNG. Скопируйте config.example.py -> config.py и заполните."""

PROJECT_NAME = "BAR MNG (сайт-лендинг)"

# Единый админ-бот (правило 5 .clinerules): токен хранится ТОЛЬКО здесь, не в index.html
ADMIN_BOT_TOKEN = "ВСТАВЬТЕ_ПОЛНЫЙ_ТОКЕН_АДМИН_БОТА"
ADMIN_ID = 9186580930

# Прокси VPN для Telegram (правило 3)
PROXY_URL = "socks5://127.0.0.1:12334"

# На каком адресе слушать сайт и API
HOST = "127.0.0.1"
PORT = 8080

# Антиспам: заявок с одного IP не больше N за минуту
RATE_LIMIT_PER_MINUTE = 5
