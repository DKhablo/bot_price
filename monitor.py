import json
import logging
from datetime import datetime
from typing import Dict, List, Tuple
import xml.etree.ElementTree as ET
import requests
import certifi

from config import FEED_URL, TARGET_CATEGORIES, PRODUCTS_FILE

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('monitor.log'),
        logging.StreamHandler()
    ]
)

class PriceMonitor:
    def __init__(self):
        self.products_file = PRODUCTS_FILE

    def load_products(self) -> Dict[str, dict]:
        """Загрузить сохраненные товары"""
        try:
            with open(self.products_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {}
        except json.JSONDecodeError:
            logging.error("Ошибка чтения JSON файла")
            return {}

    def save_products(self, products: Dict[str, dict]):
        """Сохранить товары"""
        with open(self.products_file, 'w', encoding='utf-8') as f:
            json.dump(products, f, ensure_ascii=False, indent=2)

    def fetch_current_products(self) -> Dict[str, dict]:
        """Загрузить текущие товары из фида"""
        try:
            # Загружаем фид
            headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'}
            response = requests.get(FEED_URL, verify=certifi.where(),
                                  headers=headers, timeout=30)
            response.encoding = 'utf-8'

            # Парсим XML
            root = ET.fromstring(response.content)
            shop = root.find('shop')

            if shop is None:
                return {}

            # Собираем информацию о категориях для быстрого доступа
            categories = {}
            categories_elem = shop.find('categories')
            if categories_elem is not None:
                for cat in categories_elem.findall('category'):
                    cat_id = cat.get('id')
                    cat_name = cat.text.strip() if cat.text else ''
                    categories[cat_id] = cat_name

            # Собираем товары из нужных категорий
            products = {}
            offers = shop.find('offers')

            if offers is None:
                return {}

            for offer in offers.findall('offer'):
                category_id = offer.findtext('categoryId')

                if category_id in TARGET_CATEGORIES:
                    offer_id = offer.get('id')
                    name = offer.findtext('name')
                    price = offer.findtext('price')

                    if name and price:
                        # Очищаем цену от пробелов и преобразуем в число
                        price_clean = price.replace(' ', '').strip()

                        products[offer_id] = {
                            'id': offer_id,
                            'name': name.strip(),
                            'price': price_clean,
                            'price_int': int(price_clean) if price_clean.isdigit() else 0,
                            'category_id': category_id,
                            'category_name': TARGET_CATEGORIES[category_id],
                            'first_seen': datetime.now().isoformat(),
                            'last_seen': datetime.now().isoformat()
                        }

            logging.info(f"Загружено {len(products)} товаров")
            return products

        except Exception as e:
            logging.error(f"Ошибка загрузки фида: {e}")
            return {}

    def compare_products(self, old: Dict[str, dict],
                        new: Dict[str, dict]) -> Tuple[List[dict], List[dict], List[dict]]:
        """
        Сравнить товары и найти изменения
        Возвращает: (новые товары, измененные цены, пропавшие товары)
        """
        new_products = []
        changed_prices = []
        missing_products = []

        # Проверяем новые товары и изменения цен
        for product_id, new_data in new.items():
            if product_id not in old:
                # Новый товар
                new_products.append(new_data)
            else:
                # Сравниваем цены
                old_price = old[product_id].get('price_int', 0)
                new_price = new_data.get('price_int', 0)

                if old_price != new_price:
                    changed_prices.append({
                        'id': product_id,
                        'name': new_data['name'],
                        'old_price': old_price,
                        'new_price': new_price,
                        'category': new_data['category_name']
                    })

        # Проверяем пропавшие товары
        for product_id, old_data in old.items():
            if product_id not in new:
                missing_products.append(old_data)

        return new_products, changed_prices, missing_products

    def check_and_notify(self):
        """Проверить изменения и вернуть их"""
        logging.info("🔍 Проверка обновлений...")

        # Загружаем старые и новые данные
        old_products = self.load_products()
        current_products = self.fetch_current_products()

        if not current_products:
            logging.warning("Не удалось загрузить текущие товары")
            return [], [], []

        # Сравниваем
        new, changed, missing = self.compare_products(old_products, current_products)

        # Обновляем данные (сохраняем дату первого появления)
        for product_id, data in current_products.items():
            if product_id in old_products:
                data['first_seen'] = old_products[product_id].get('first_seen', data['first_seen'])

        self.save_products(current_products)


        return new, changed, missing

# Для отдельного запуска мониторинга
if __name__ == "__main__":
    monitor = PriceMonitor()
    monitor.check_and_notify()