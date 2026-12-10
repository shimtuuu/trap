"""Импорт данных заказчика из xlsx-файлов (Приложение 2) в базу данных.

Файлы исходных данных лежат в каталоге import_data/. Команда полностью
пересоздаёт данные системы, поэтому выполняется один раз при развёртывании.
"""
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from openpyxl import load_workbook

from shop.models import AppUser, Order, OrderItem, Product, ProductVariant

BASE_DIR = Path(settings.BASE_DIR)


def rows(sheet):
    """Возвращает строки листа, пропуская заголовок."""
    values = list(sheet.iter_rows(values_only=True))
    return values[1:]


class Command(BaseCommand):
    help = 'Импортирует данные из xlsx-файлов ресурсов (Приложение 2).'

    def add_arguments(self, parser):
        parser.add_argument('--dir', default=str(BASE_DIR / 'import_data'))

    @transaction.atomic
    def handle(self, *args, **options):
        data_dir = Path(options['dir'])

        OrderItem.objects.all().delete()
        Order.objects.all().delete()
        ProductVariant.objects.all().delete()
        Product.objects.all().delete()
        AppUser.objects.all().delete()

        self.import_users(data_dir / 'Users_import.xlsx')
        self.import_products(data_dir / 'Products_import.xlsx')
        self.import_stock(data_dir / 'Stock_Items_import.xlsx')
        self.import_orders(data_dir / 'Orders_import.xlsx')

        self.stdout.write(self.style.SUCCESS('Импорт данных завершён.'))

    def import_users(self, path):
        wb = load_workbook(path, data_only=True)
        ws = wb.active
        role_map = {
            'Администратор': AppUser.ROLE_ADMIN,
            'Менеджер': AppUser.ROLE_MANAGER,
            'Авторизованный пользователь': AppUser.ROLE_CLIENT,
        }
        for last_name, first_name, patronymic, login, role in rows(ws):
            AppUser.objects.create(
                login=login,
                last_name=last_name,
                first_name=first_name,
                patronymic=patronymic or '',
                role=role_map[role],
            )
        self.stdout.write(f'Пользователи: {AppUser.objects.count()}')

    def import_products(self, path):
        wb = load_workbook(path, data_only=True)
        ws = wb.active
        for article, category, subcategory, image, name, producer, description, material, price in rows(ws):
            Product.objects.create(
                article=article,
                category=category,
                subcategory=subcategory,
                image=image or '',
                name=name,
                producer=producer,
                description=description,
                material=material,
                base_price=price,
            )
        self.stdout.write(f'Товары: {Product.objects.count()}')

    def import_stock(self, path):
        wb = load_workbook(path, data_only=True)
        ws = wb.active
        products_by_name = {p.name: p for p in Product.objects.all()}
        created = 0
        for name, producer, variant, quantity in rows(ws):
            product = products_by_name.get(name)
            if product is None:
                product = Product.objects.get(name=name, producer=producer)
            ProductVariant.objects.create(
                product=product, variant=variant, stock_quantity=quantity
            )
            created += 1
        self.stdout.write(f'Исполнения: {created}')

    def import_orders(self, path):
        wb = load_workbook(path, data_only=True)
        ws = wb.active
        users_by_name = {u.full_name: u for u in AppUser.objects.all()}

        orders = {}
        for number, date, fio, category, name, producer, variant, quantity, price in rows(ws):
            orders.setdefault(number, {'date': date, 'fio': fio, 'items': []})
            orders[number]['items'].append(
                {'name': name, 'producer': producer, 'variant': variant,
                 'quantity': quantity, 'price': price}
            )

        variants_cache = {}
        for number, data in orders.items():
            client = users_by_name[data['fio']]
            order_date = data['date'].date() if isinstance(data['date'], datetime) else data['date']
            order = Order.objects.create(number=number, date=order_date, client=client)
            for item in data['items']:
                key = (item['name'], item['producer'], item['variant'])
                variant = variants_cache.get(key)
                if variant is None:
                    product = Product.objects.get(name=item['name'], producer=item['producer'])
                    variant = ProductVariant.objects.get(product=product, variant=item['variant'])
                    variants_cache[key] = variant
                OrderItem.objects.create(
                    order=order,
                    variant=variant,
                    quantity=item['quantity'],
                    unit_price=item['price'],
                )
        self.stdout.write(f'Заказы: {Order.objects.count()}, позиций: {OrderItem.objects.count()}')
