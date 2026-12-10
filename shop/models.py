from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from django.db import models
from django.db.models import Q

# Учебная дата расчёта цен и оформления новых заказов.
TEACHING_DATE = date(2027, 6, 1)
# Предыдущий календарный месяц (для определения скидки).
PREVIOUS_MONTH_START = date(2027, 5, 1)
PREVIOUS_MONTH_END = date(2027, 5, 31)

DISCOUNT = Decimal('0.25')


def round_money(value: Decimal) -> Decimal:
    """Округление цены до копеек."""
    return value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


class AppUser(models.Model):
    """Учётная запись пользователя системы. Вход выполняется только по логину."""

    ROLE_ADMIN = 'admin'
    ROLE_MANAGER = 'manager'
    ROLE_CLIENT = 'client'

    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Администратор'),
        (ROLE_MANAGER, 'Менеджер'),
        (ROLE_CLIENT, 'Авторизованный пользователь'),
    ]

    login = models.CharField('Логин', max_length=50, unique=True)
    last_name = models.CharField('Фамилия', max_length=100)
    first_name = models.CharField('Имя', max_length=100)
    patronymic = models.CharField('Отчество', max_length=100, blank=True)
    role = models.CharField('Роль', max_length=20, choices=ROLE_CHOICES)

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return self.login

    @property
    def full_name(self):
        parts = [self.last_name, self.first_name, self.patronymic]
        return ' '.join(p for p in parts if p)

    @property
    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    @property
    def is_manager(self):
        return self.role == self.ROLE_MANAGER

    @property
    def is_client(self):
        return self.role == self.ROLE_CLIENT


class Product(models.Model):
    """Модель (товар) из каталога туристического снаряжения."""

    article = models.CharField('Артикул', max_length=20, unique=True)
    category = models.CharField('Категория', max_length=100)
    subcategory = models.CharField('Подкатегория', max_length=100)
    image = models.CharField('Изображение', max_length=200, blank=True, null=True)
    name = models.CharField('Наименование', max_length=200)
    producer = models.CharField('Производитель', max_length=100)
    description = models.TextField('Описание')
    material = models.CharField('Материал', max_length=200)
    base_price = models.DecimalField('Базовая цена, руб.', max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['article']

    def __str__(self):
        return f'{self.article} {self.name}'

    @property
    def total_stock(self):
        """Сумма остатков по всем исполнениям модели."""
        return sum(v.stock_quantity for v in self.variants.all())

    @property
    def image_name(self):
        return self.image or 'picture.png'

    @property
    def image_url(self):
        if self.image:
            return f'/media/Images/{self.image}'
        return '/media/picture.png'

    @property
    def discounted_price(self) -> Decimal:
        """Цена с учётом скидки относительно учебной даты.

        Если хотя бы одно исполнение модели встречается в заказах за предыдущий
        календарный месяц (май 2027 г.), показывается базовая цена; иначе
        применяется скидка 25 %.
        """
        if self.sold_in_previous_month:
            return round_money(self.base_price)
        return round_money(self.base_price * (Decimal('1') - DISCOUNT))

    @property
    def sold_in_previous_month(self) -> bool:
        """Была ли модель заказана в предыдущем календарном месяце."""
        return OrderItem.objects.filter(
            variant__product=self,
            order__date__gte=PREVIOUS_MONTH_START,
            order__date__lte=PREVIOUS_MONTH_END,
        ).exists()


class ProductVariant(models.Model):
    """Товарная позиция: сочетание модели и исполнения с доступным остатком."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='variants', verbose_name='Модель'
    )
    variant = models.CharField('Исполнение', max_length=50)
    stock_quantity = models.IntegerField('Доступный остаток, шт.')

    class Meta:
        verbose_name = 'Исполнение товара'
        verbose_name_plural = 'Исполнения товаров'
        ordering = ['product', 'variant']
        constraints = [
            models.UniqueConstraint(fields=['product', 'variant'], name='unique_model_variant'),
            models.CheckConstraint(
                condition=Q(stock_quantity__gte=0), name='stock_non_negative'
            ),
        ]

    def __str__(self):
        return f'{self.product.name} — {self.variant}'


class Order(models.Model):
    """Заказ: принадлежит одному клиенту, может содержать несколько позиций."""

    number = models.IntegerField('Номер заказа', unique=True)
    date = models.DateField('Дата заказа')
    client = models.ForeignKey(
        AppUser, on_delete=models.PROTECT, related_name='orders', verbose_name='Клиент'
    )

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-date', 'number']

    def __str__(self):
        return f'Заказ №{self.number}'

    @property
    def total(self) -> Decimal:
        return sum((item.quantity * item.unit_price for item in self.items.all()), Decimal('0'))


class OrderItem(models.Model):
    """Строка заказа: исполнение модели, количество и цена на момент оформления."""

    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='items', verbose_name='Заказ'
    )
    variant = models.ForeignKey(
        ProductVariant, on_delete=models.PROTECT, related_name='order_items', verbose_name='Позиция'
    )
    quantity = models.PositiveIntegerField('Количество, шт.')
    unit_price = models.DecimalField('Цена за единицу, руб.', max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказов'
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name='quantity_positive'),
        ]

    def __str__(self):
        return f'{self.order} — {self.variant} × {self.quantity}'

    @property
    def amount(self) -> Decimal:
        return self.quantity * self.unit_price
