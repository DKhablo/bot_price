import os
from dotenv import load_dotenv

load_dotenv()

# Telegram
BOT_TOKEN = os.getenv('BOT_TOKEN')
CHAT_ID = os.getenv('CHAT_ID')  # ID чата/пользователя для уведомлений

# URL фида
FEED_URL = "https://nistone.ru/export/feed_yandex_yml3_priceru_v2.xml"

# ID нужных категорий iPhone 17
TARGET_CATEGORIES = {
    '976': 'Apple iPhone 17 Pro Max',
    '977': 'Apple iPhone 17 Pro',
    '978': 'Apple iPhone 17',
    '979': 'Apple iPhone Air',
    '1137': 'Apple iPhone 17e'
}

# Интервал проверки (в секундах)
CHECK_INTERVAL = 15 * 60  # 15 минут

# Файлы
PRODUCTS_FILE = 'products.json'