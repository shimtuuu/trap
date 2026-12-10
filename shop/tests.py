"""Тесты информационной системы магазина «Тропа»."""
from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import AppUser, Order, OrderItem, Product, ProductVariant


class TropaTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Загружаем реальные данные заказчика (Приложение 2).
        call_command('import_data')

    def login(self, login):
        return self.client.post(reverse('login'), {'login': login})

    def test_catalog_accessible_to_guest(self):
        response = self.client.get(reverse('catalog'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Рюкзак «Мох»')
        self.assertContains(response, 'Каталог туристического снаряжения')

    def test_discount_prices(self):
        # Зарница не была в майских заказах -> скидка 25%: 4750 * 0.75 = 3562.50
        zarnitsa = Product.objects.get(article='TR-005')
        self.assertEqual(zarnitsa.discounted_price, Decimal('3562.50'))
        # Перевал был в майском заказе -> базовая цена без скидки.
        pereval = Product.objects.get(article='TR-006')
        self.assertEqual(pereval.discounted_price, Decimal('8880.00'))

    def test_login_success_and_failure(self):
        response = self.login('l.drozdova')
        self.assertRedirects(response, reverse('catalog'))
        self.assertEqual(self.client.session['user_id'], AppUser.objects.get(login='l.drozdova').id)

        self.client.post(reverse('logout'))
        response = self.client.post(reverse('login'), {'login': 'no.such.user'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'не найден')

    def test_api_requires_login(self):
        response = self.client.get(reverse('api_products'))
        self.assertEqual(response.status_code, 302)

    def test_search_filter_sort(self):
        self.login('l.drozdova')
        # Поиск по наименованию.
        response = self.client.get(reverse('api_products'), {'q': 'палатка'})
        data = response.json()['products']
        self.assertTrue(all('Палатка' in p['name'] for p in data))
        # Фильтр по категории.
        response = self.client.get(reverse('api_products'), {'category': 'Рюкзаки'})
        data = response.json()['products']
        self.assertTrue(all(p['category'] == 'Рюкзаки' for p in data))
        # Сортировка по возрастанию цены.
        response = self.client.get(reverse('api_products'), {'sort': 'price_asc'})
        prices = [Decimal(p['price'].replace(',', '.')) for p in response.json()['products']]
        self.assertEqual(prices, sorted(prices))

    def test_client_order_flow(self):
        self.login('l.drozdova')
        variant = ProductVariant.objects.filter(stock_quantity__gte=2).first()
        before = variant.stock_quantity

        response = self.client.post(
            reverse('cart_add'), {'variant_id': variant.id, 'quantity': 2}
        )
        self.assertRedirects(response, reverse('cart'))

        response = self.client.post(reverse('cart_confirm'))
        self.assertRedirects(response, reverse('catalog'))

        variant.refresh_from_db()
        self.assertEqual(variant.stock_quantity, before - 2)

        order = Order.objects.filter(client__login='l.drozdova').latest('id')
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.items.first().variant_id, variant.id)
        # Цена на момент оформления соответствует правилу скидки.
        self.assertEqual(
            order.items.first().unit_price, variant.product.discounted_price
        )

    def test_insufficient_stock_rejected(self):
        self.login('l.drozdova')
        variant = ProductVariant.objects.filter(stock_quantity=0).first()
        orders_before = Order.objects.count()
        response = self.client.post(
            reverse('cart_add'), {'variant_id': variant.id, 'quantity': 1}
        )
        self.assertRedirects(response, reverse('product_detail', args=[variant.product.id]))
        # Товар не добавлен в корзину, новый заказ не создан.
        cart = self.client.session.get('cart', {})
        self.assertEqual(cart.get('items', []), [])
        self.assertEqual(Order.objects.count(), orders_before)

    def test_role_access(self):
        # Клиент не имеет доступа к списку заказов.
        self.login('l.drozdova')
        response = self.client.get(reverse('orders_list'))
        self.assertRedirects(response, reverse('catalog'))

        # Менеджер имеет доступ.
        self.client.post(reverse('logout'))
        self.login('o.nosova')
        response = self.client.get(reverse('orders_list'))
        self.assertEqual(response.status_code, 200)

        # Администратор может открыть редактирование заказа.
        self.client.post(reverse('logout'))
        self.login('m.belov')
        order = Order.objects.first()
        response = self.client.get(reverse('order_edit', args=[order.id]))
        self.assertEqual(response.status_code, 200)

    def test_manager_order_delete_restores_stock(self):
        self.login('o.nosova')
        order = Order.objects.first()
        items = list(order.items.all())
        stocks_before = {i.variant_id: i.variant.stock_quantity for i in items}

        self.client.post(reverse('order_delete', args=[order.id]))

        for i in items:
            i.variant.refresh_from_db()
            self.assertEqual(i.variant.stock_quantity, stocks_before[i.variant_id] + i.quantity)
        self.assertFalse(Order.objects.filter(pk=order.pk).exists())
