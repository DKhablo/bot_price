import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.types import Message
from aiogram.filters import Command

from config import BOT_TOKEN, CHAT_ID, CHECK_INTERVAL
from monitor import PriceMonitor

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Инициализация
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
monitor = PriceMonitor()

def format_price(price: int) -> str:
    """Форматирование цены с пробелами"""
    return f"{price:,}".replace(',', ' ') + " ₽"

def format_product_name(name: str, max_length: int = 100) -> str:
    """Обрезка длинных названий"""
    return name if len(name) <= max_length else name[:max_length] + "..."

async def send_notifications(new_products, changed_prices, missing_products):
    """Отправить уведомления о изменениях в нужном формате"""
    # НОВЫЕ ТОВАРЫ (0 ----> Цена)
    if new_products:
        # Разбиваем на несколько сообщений, если много товаров
        for i in range(0, len(new_products), 10):
            chunk = new_products[i:i+10]
            message = "🆕 **НОВЫЕ ТОВАРЫ!**\n\n"

            for product in chunk:
                name = format_product_name(product['name'])
                price = format_price(product['price_int'])
                message += f"📱 **{name}**\n"
                message += f"0 ----> {price}\n\n"

            if i + 10 < len(new_products):
                message += f"...и еще {len(new_products) - i - 10} товаров"

            await bot.send_message(CHAT_ID, message, parse_mode='Markdown')
            await asyncio.sleep(0.5)  # Небольшая задержка между сообщениями

    # ИЗМЕНЕНИЯ ЦЕН (Старая ----> Новая)
    if changed_prices:
        for i in range(0, len(changed_prices), 10):
            chunk = changed_prices[i:i+10]
            message = "💰 **ИЗМЕНЕНИЯ ЦЕН!**\n\n"

            for change in chunk:
                name = format_product_name(change['name'])
                old_price = format_price(change['old_price'])
                new_price = format_price(change['new_price'])
                diff = change['new_price'] - change['old_price']
                emoji = "📈" if diff > 0 else "📉"

                message += f"📱 **{name}**\n"
                message += f"{old_price} ----> {new_price} {emoji}\n\n"

            if i + 10 < len(changed_prices):
                message += f"...и еще {len(changed_prices) - i - 10} изменений"

            await bot.send_message(CHAT_ID, message, parse_mode='Markdown')
            await asyncio.sleep(0.5)

    # ПРОПАВШИЕ ТОВАРЫ (Цена ----> 0)
    if missing_products:
        for i in range(0, len(missing_products), 10):
            chunk = missing_products[i:i+10]
            message = "❌ **ПРОПАВШИЕ ТОВАРЫ!**\n\n"

            for product in chunk:
                name = format_product_name(product['name'])
                price = format_price(product['price_int'])
                message += f"📱 **{name}**\n"
                message += f"{price} ----> 0\n\n"

            if i + 10 < len(missing_products):
                message += f"...и еще {len(missing_products) - i - 10} товаров"

            await bot.send_message(CHAT_ID, message, parse_mode='Markdown')
            await asyncio.sleep(0.5)

# Команды бота
@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "👋 Привет! Я бот для мониторинга цен\n\n"
        "Доступные команды:\n"
        "/check - Проверить обновления сейчас\n"
        "/stats - Показать статистику\n"
    )

@dp.message(Command("check"))
async def cmd_check(message: Message):
    await message.answer("🔍 Проверяю обновления...")
    new, changed, missing = monitor.check_and_notify()

    if new or changed or missing:
        # Отправляем уведомления
        await send_notifications(new, changed, missing)
        await message.answer(
            f"📊 Найдено изменений:\n"
            f"🆕 Новых: {len(new)}\n"
            f"💰 Изменений цен: {len(changed)}\n"
            f"❌ Пропало: {len(missing)}"
        )
    else:
        await message.answer("✅ Изменений не найдено")

@dp.message(Command("stats"))
async def cmd_stats(message: Message):
    products = monitor.load_products()

    if not products:
        await message.answer("❌ Нет данных")
        return

    # Считаем статистику
    total = len(products)
    by_category = {}

    for p in products.values():
        cat = p['category_name']
        by_category[cat] = by_category.get(cat, 0) + 1


    # Формируем сообщение
    message_text = "📊 **СТАТИСТИКА**\n\n"
    message_text += f"📦 Всего товаров: {total}\n"
    message_text += "📂 **По категориям:**\n"

    for cat, count in sorted(by_category.items()):
        message_text += f"• {cat}: {count} шт.\n"

    await message.answer(message_text, parse_mode='Markdown')

# Фоновый мониторинг
async def background_monitor():
    """Фоновая задача для периодической проверки"""
    while True:
        try:
            logging.info("🔄 Запуск плановой проверки...")
            # Получаем изменения
            new, changed, missing = monitor.check_and_notify()

            # Отправляем уведомления если есть изменения
            if new or changed or missing:
                logging.info("📢 Отправка уведомлений...")
                await send_notifications(new, changed, missing)

            await asyncio.sleep(CHECK_INTERVAL)
        except Exception as e:
            logging.error(f"Ошибка в фоновом мониторинге: {e}")
            await asyncio.sleep(60)

async def main():
    # Запускаем фоновую задачу
    asyncio.create_task(background_monitor())

    # Запускаем бота
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())