"""Представления информационной системы магазина «Тропа»."""
from datetime import date
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.db import transaction
from django.db.models import Max, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import (
    PREVIOUS_MONTH_END,
    PREVIOUS_MONTH_START,
    TEACHING_DATE,
    AppUser,
    Order,
    OrderItem,
    Product,
    ProductVariant,
    round_money,
)

DISCOUNT = Decimal('0.25')


def format_price(value: Decimal) -> str:
    """Единый формат цены для отображения: рубли и копейки через запятую."""
    return f'{value:.2f}'.replace('.', ',')


# --------------------------------------------------------------------------- #
# Аутентификация и роли                                                        #
# --------------------------------------------------------------------------- #

def get_current_user(request):
    """Возвращает авторизованного пользователя или None (гость)."""
    user_id = request.session.get('user_id')
    if user_id is None:
        return None
    try:
        return AppUser.objects.get(pk=user_id)
    except AppUser.DoesNotExist:
        return None


def login_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if get_current_user(request) is None:
            messages.error(request, 'Для выполнения этого действия необходимо войти в систему.')
            return redirect('login')
        return view(request, *args, **kwargs)
    return wrapper


def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            user = get_current_user(request)
            if user is None:
                messages.error(request, 'Для выполнения этого действия необходимо войти в систему.')
                return redirect('login')
            if user.role not in roles:
                messages.error(request, 'У вашей роли нет доступа к этому разделу.')
                return redirect('catalog')
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


# --------------------------------------------------------------------------- #
# Работа с корзиной (черновиком заказа)                                        #
# --------------------------------------------------------------------------- #

def get_cart(request):
    return request.session.get('cart', {'client_id': None, 'items': []})


def save_cart(request, cart):
    request.session['cart'] = cart
    request.session.modified = True


# --------------------------------------------------------------------------- #
# Вспомогательная логика расчёта цены и каталога                               #
# --------------------------------------------------------------------------- #

def sold_articles_in_previous_month():
    """Артикулы моделей, которые были в заказах за предыдущий календарный месяц."""
    return set(
        OrderItem.objects.filter(
            order__date__gte=PREVIOUS_MONTH_START,
            order__date__lte=PREVIOUS_MONTH_END,
        ).values_list('variant__product__article', flat=True)
    )


def discounted_price(base_price, article, sold_articles):
    if article in sold_articles:
        return round_money(base_price)
    return round_money(base_price * (Decimal('1') - DISCOUNT))


def get_catalog_data(search='', category=None, sort=None):
    """Возвращает список словарей с данными карточек товаров."""
    qs = Product.objects.annotate(stock_sum=Sum('variants__stock_quantity')).prefetch_related(
        'variants'
    )

    if search:
        qs = qs.filter(Q(name__icontains=search) | Q(description__icontains=search))
    if category:
        qs = qs.filter(category=category)

    qs = qs.order_by('article')

    sold = sold_articles_in_previous_month()
    result = []
    for p in qs:
        total_stock = p.stock_sum or 0
        price = discounted_price(p.base_price, p.article, sold)
        result.append({
            'id': p.id,
            'article': p.article,
            'name': p.name,
            'producer': p.producer,
            'category': p.category,
            'material': p.material,
            'image_url': p.image_url,
            'price': price,
            'total_stock': total_stock,
            'stock_label': 'много' if total_stock > 5 else 'мало',
            'highlight': total_stock <= 3,
        })

    # Сортировка выполняется по отображаемой цене (с учётом скидки).
    if sort == 'price_asc':
        result.sort(key=lambda x: x['price'])
    elif sort == 'price_desc':
        result.sort(key=lambda x: x['price'], reverse=True)

    for item in result:
        item['price'] = format_price(item['price'])
    return result


# --------------------------------------------------------------------------- #
# Страницы                                                                     #
# --------------------------------------------------------------------------- #

def catalog(request):
    user = get_current_user(request)
    categories = list(
        Product.objects.values_list('category', flat=True).distinct().order_by('category')
    )
    context = {
        'current_user': user,
        'products': get_catalog_data(),
        'categories': categories,
    }
    return render(request, 'shop/catalog.html', context)


def login_view(request):
    if request.method == 'POST':
        login = (request.POST.get('login') or '').strip()
        try:
            user = AppUser.objects.get(login=login)
        except AppUser.DoesNotExist:
            messages.error(
                request,
                f'Пользователь с логином «{login}» не найден. '
                'Проверьте правильность ввода логина.',
            )
            return render(request, 'shop/login.html')
        request.session['user_id'] = user.id
        messages.success(request, f'Добро пожаловать, {user.full_name}!')
        return redirect('catalog')
    return render(request, 'shop/login.html')


def logout_view(request):
    request.session.pop('user_id', None)
    messages.info(request, 'Вы вышли из системы.')
    return redirect('catalog')


@login_required
def product_detail(request, pk):
    user = get_current_user(request)
    product = get_object_or_404(Product, pk=pk)
    variants = product.variants.all()
    sold = sold_articles_in_previous_month()
    price = discounted_price(product.base_price, product.article, sold)
    context = {
        'current_user': user,
        'product': product,
        'variants': variants,
        'price': price,
        'total_stock': sum(v.stock_quantity for v in variants),
    }
    return render(request, 'shop/product_detail.html', context)


# --------------------------------------------------------------------------- #
# API для живого поиска/фильтрации/сортировки                                  #
# --------------------------------------------------------------------------- #

@login_required
def api_products(request):
    search = (request.GET.get('q') or '').strip()
    category = request.GET.get('category') or None
    sort = request.GET.get('sort') or None
    if sort not in ('price_asc', 'price_desc'):
        sort = None
    products = get_catalog_data(search, category, sort)
    return JsonResponse({'products': products})


# --------------------------------------------------------------------------- #
# Корзина и оформление заказа                                                  #
# --------------------------------------------------------------------------- #

@login_required
def cart_view(request):
    user = get_current_user(request)
    cart = get_cart(request)
    client = None
    if cart.get('client_id'):
        client = AppUser.objects.get(pk=cart['client_id'])

    sold = sold_articles_in_previous_month()
    lines = []
    for idx, item in enumerate(cart['items']):
        variant = ProductVariant.objects.select_related('product').get(pk=item['variant_id'])
        price = discounted_price(variant.product.base_price, variant.product.article, sold)
        lines.append({
            'index': idx,
            'variant': variant,
            'quantity': item['quantity'],
            'price': price,
            'amount': price * item['quantity'],
        })
    total = sum(line['amount'] for line in lines)

    clients = None
    if user.is_manager or user.is_admin:
        clients = AppUser.objects.filter(role=AppUser.ROLE_CLIENT).order_by('last_name')

    context = {
        'current_user': user,
        'cart': cart,
        'client': client,
        'lines': lines,
        'total': total,
        'clients': clients,
        'need_client': (user.is_manager or user.is_admin) and client is None,
    }
    return render(request, 'shop/cart.html', context)


@require_POST
@login_required
def cart_set_client(request):
    user = get_current_user(request)
    if not (user.is_manager or user.is_admin):
        messages.error(request, 'Выбор клиента доступен только менеджеру или администратору.')
        return redirect('cart')
    client_id = request.POST.get('client_id')
    client = get_object_or_404(AppUser, pk=client_id, role=AppUser.ROLE_CLIENT)
    cart = get_cart(request)
    cart['client_id'] = client.id
    save_cart(request, cart)
    messages.info(request, f'Оформление заказа для клиента: {client.full_name}.')
    return redirect('cart')


@require_POST
@login_required
def cart_add(request):
    user = get_current_user(request)
    variant_id = request.POST.get('variant_id')
    try:
        quantity = int(request.POST.get('quantity', '1'))
    except (TypeError, ValueError):
        quantity = 0

    variant = get_object_or_404(ProductVariant.objects.select_related('product'), pk=variant_id)

    if quantity < 1:
        messages.error(request, 'Количество должно быть положительным целым числом.')
        return redirect('product_detail', pk=variant.product.id)
    if quantity > variant.stock_quantity:
        messages.error(
            request,
            f'Недостаточно товара на складе. Доступно: {variant.stock_quantity} шт. '
            'Уменьшите количество или выберите другое исполнение.',
        )
        return redirect('product_detail', pk=variant.product.id)

    cart = get_cart(request)
    if user.is_client:
        cart['client_id'] = user.id

    for item in cart['items']:
        if item['variant_id'] == variant.id:
            new_qty = item['quantity'] + quantity
            if new_qty > variant.stock_quantity:
                messages.error(
                    request,
                    f'Суммарное количество превышает остаток ({variant.stock_quantity} шт.).',
                )
                return redirect('product_detail', pk=variant.product.id)
            item['quantity'] = new_qty
            break
    else:
        cart['items'].append({'variant_id': variant.id, 'quantity': quantity})

    save_cart(request, cart)
    messages.success(request, f'«{variant.product.name}» ({variant.variant}) добавлен в заказ.')
    return redirect('cart')


@require_POST
@login_required
def cart_remove(request, index):
    cart = get_cart(request)
    try:
        cart['items'].pop(index)
    except IndexError:
        messages.error(request, 'Позиция не найдена.')
    save_cart(request, cart)
    return redirect('cart')


@require_POST
@login_required
def cart_update(request, index):
    cart = get_cart(request)
    try:
        quantity = int(request.POST.get('quantity', '1'))
    except (TypeError, ValueError):
        quantity = 0
    try:
        item = cart['items'][index]
    except IndexError:
        messages.error(request, 'Позиция не найдена.')
        return redirect('cart')

    variant = ProductVariant.objects.get(pk=item['variant_id'])
    if quantity < 1:
        messages.error(request, 'Количество должно быть положительным целым числом.')
        return redirect('cart')
    if quantity > variant.stock_quantity:
        messages.error(
            request,
            f'Количество превышает доступный остаток ({variant.stock_quantity} шт.).',
        )
        return redirect('cart')
    item['quantity'] = quantity
    save_cart(request, cart)
    return redirect('cart')


def _next_order_number():
    return (Order.objects.aggregate(m=Max('number'))['m'] or 7000) + 1


@require_POST
@login_required
def cart_confirm(request):
    user = get_current_user(request)
    cart = get_cart(request)
    items = cart.get('items', [])
    client_id = cart.get('client_id')

    if not items:
        messages.warning(request, 'Заказ пуст — добавьте хотя бы одну позицию.')
        return redirect('cart')

    if user.is_client:
        client_id = user.id
    if not client_id:
        messages.error(request, 'Укажите клиента, для которого оформляется заказ.')
        return redirect('cart')
    client = AppUser.objects.get(pk=client_id)

    sold = sold_articles_in_previous_month()
    variants = {
        v.pk: v
        for v in ProductVariant.objects.select_related('product').filter(
            pk__in=[i['variant_id'] for i in items]
        )
    }

    for item in items:
        variant = variants.get(item['variant_id'])
        if variant is None:
            messages.error(request, 'Одна из позиций заказа не найдена.')
            return redirect('cart')
        if item['quantity'] < 1:
            messages.error(request, f'Количество «{variant}» должно быть положительным.')
            return redirect('cart')
        if item['quantity'] > variant.stock_quantity:
            messages.error(
                request,
                f'Недостаточно остатка для «{variant}» (доступно {variant.stock_quantity} шт.).',
            )
            return redirect('cart')

    with transaction.atomic():
        order = Order.objects.create(
            number=_next_order_number(), date=TEACHING_DATE, client=client
        )
        for item in items:
            variant = variants[item['variant_id']]
            price = discounted_price(variant.product.base_price, variant.product.article, sold)
            OrderItem.objects.create(
                order=order, variant=variant, quantity=item['quantity'], unit_price=price
            )
            variant.stock_quantity -= item['quantity']
            variant.save(update_fields=['stock_quantity'])

    save_cart(request, {'client_id': None, 'items': []})
    messages.success(request, f'Заказ №{order.number} успешно оформлен на имя {client.full_name}.')
    if user.is_manager or user.is_admin:
        return redirect('orders_list')
    return redirect('catalog')


@require_POST
@login_required
def cart_cancel(request):
    save_cart(request, {'client_id': None, 'items': []})
    messages.info(request, 'Формирование заказа отменено.')
    return redirect('catalog')


# --------------------------------------------------------------------------- #
# Работа с заказами (Менеджер и Администратор)                                 #
# --------------------------------------------------------------------------- #

@roles_required(AppUser.ROLE_MANAGER, AppUser.ROLE_ADMIN)
def orders_list(request):
    user = get_current_user(request)
    orders = Order.objects.select_related('client').prefetch_related('items').all()
    context = {'user': user, 'orders': orders}
    return render(request, 'shop/orders_list.html', context)


@roles_required(AppUser.ROLE_MANAGER, AppUser.ROLE_ADMIN)
def order_detail(request, pk):
    user = get_current_user(request)
    order = get_object_or_404(
        Order.objects.select_related('client').prefetch_related('items__variant__product'), pk=pk
    )
    context = {'user': user, 'order': order}
    return render(request, 'shop/order_detail.html', context)


@roles_required(AppUser.ROLE_MANAGER, AppUser.ROLE_ADMIN)
def order_add(request):
    """Точка входа для добавления заказа менеджером/администратором."""
    user = get_current_user(request)
    clients = AppUser.objects.filter(role=AppUser.ROLE_CLIENT).order_by('last_name')
    return render(request, 'shop/order_add.html', {'user': user, 'clients': clients})


@require_POST
@roles_required(AppUser.ROLE_MANAGER, AppUser.ROLE_ADMIN)
def order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    # При удалении заказа остаток возвращается на склад.
    with transaction.atomic():
        for item in order.items.all():
            item.variant.stock_quantity += item.quantity
            item.variant.save(update_fields=['stock_quantity'])
        number = order.number
        order.delete()
    messages.success(request, f'Заказ №{number} удалён, остатки возвращены на склад.')
    return redirect('orders_list')


@roles_required(AppUser.ROLE_ADMIN)
def order_edit(request, pk):
    user = get_current_user(request)
    order = get_object_or_404(
        Order.objects.select_related('client').prefetch_related('items__variant__product'), pk=pk
    )
    context = {'user': user, 'order': order}
    return render(request, 'shop/order_edit.html', context)


@require_POST
@roles_required(AppUser.ROLE_ADMIN)
def order_edit_date(request, pk):
    order = get_object_or_404(Order, pk=pk)
    date_str = request.POST.get('date')
    try:
        new_date = date.fromisoformat(date_str)
    except (TypeError, ValueError):
        messages.error(request, 'Укажите корректную дату заказа (ГГГГ-ММ-ДД).')
        return redirect('order_edit', pk=pk)
    order.date = new_date
    order.save(update_fields=['date'])
    messages.success(request, f'Дата заказа №{order.number} изменена.')
    return redirect('order_edit', pk=pk)


@require_POST
@roles_required(AppUser.ROLE_ADMIN)
def order_remove_item(request, pk, item_id):
    order = get_object_or_404(Order, pk=pk)
    item = get_object_or_404(OrderItem, pk=item_id, order=order)
    # Удаление позиции возвращает количество в остаток.
    item.variant.stock_quantity += item.quantity
    item.variant.save(update_fields=['stock_quantity'])
    item.delete()
    messages.success(request, 'Товарная позиция удалена, остаток возвращён на склад.')
    return redirect('order_edit', pk=pk)
