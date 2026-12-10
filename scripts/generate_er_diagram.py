"""Генерация ER-диаграммы базы данных «Тропа» в формате PDF.

Диаграмма содержит сущности, атрибуты, первичные/внешние ключи и связи
с указанием мощности (1:N). Запуск: python scripts/generate_er_diagram.py
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

BASE_DIR = Path(__file__).resolve().parent.parent
OUT = BASE_DIR / 'docs' / 'ER-диаграмма Тропа.pdf'

FONT = '/System/Library/Fonts/Supplemental/Arial.ttf'
FONT_BOLD = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'

PRIMARY = colors.HexColor('#24684D')
SECONDARY = colors.HexColor('#E5F1EA')
ACCENT = colors.HexColor('#FFC5AD')
INK = colors.HexColor('#1f2937')
GREY = colors.HexColor('#6b7280')
UQ_COLOR = colors.HexColor('#1d4ed8')
FK_COLOR = colors.HexColor('#b45309')

ROW_H = 15
HEADER_H = 22
BOX_W = 150


def draw_entity(c, x, y, w, title, attrs):
    """Отрисовка сущности. attrs — список (имя, маркер). Маркер: 'PK'/'FK'/'UQ'/''."""
    n = len(attrs)
    h = HEADER_H + n * ROW_H
    # Корпус
    c.setFillColor(colors.white)
    c.setStrokeColor(PRIMARY)
    c.setLineWidth(1.3)
    c.roundRect(x, y, w, h, 5, fill=1, stroke=1)
    # Заголовок
    c.setFillColor(PRIMARY)
    c.setStrokeColor(PRIMARY)
    c.roundRect(x, y + h - HEADER_H, w, HEADER_H, 5, fill=1, stroke=0)
    c.rect(x, y + h - HEADER_H + HEADER_H // 2, w, HEADER_H // 2, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont('Arial-Bold', 10)
    c.drawCentredString(x + w / 2, y + h - HEADER_H + 6, title)
    # Атрибуты
    for i, (name, marker) in enumerate(attrs):
        yy = y + (n - 1 - i) * ROW_H + 6
        c.setFillColor(INK)
        c.setFont('Arial', 8.5)
        c.drawString(x + 7, yy, name)
        if marker:
            color = {'PK': PRIMARY, 'FK': FK_COLOR, 'UQ': UQ_COLOR}[marker]
            c.setFillColor(color)
            c.setFont('Arial-Bold', 7)
            c.drawRightString(x + w - 7, yy, marker)
    return h


def crow_foot(c, x, y, direction):
    """Отрисовка «вилки» (crow's foot) на конце связи со стороны «многие»."""
    c.setLineWidth(1.1)
    c.setStrokeColor(GREY)
    if direction == 'left':  # вилка направлена влево
        c.line(x, y, x - 6, y + 6)
        c.line(x, y, x - 6, y)
        c.line(x, y, x - 6, y - 6)
    elif direction == 'right':
        c.line(x, y, x + 6, y + 6)
        c.line(x, y, x + 6, y)
        c.line(x, y, x + 6, y - 6)
    elif direction == 'up':
        c.line(x, y, x - 6, y + 6)
        c.line(x, y, x, y + 6)
        c.line(x, y, x + 6, y + 6)
    elif direction == 'down':
        c.line(x, y, x - 6, y - 6)
        c.line(x, y, x, y - 6)
        c.line(x, y, x + 6, y - 6)


def tick_one(c, x, y, direction):
    """Одиночная метка на конце связи со стороны «один»."""
    c.setLineWidth(1.1)
    c.setStrokeColor(GREY)
    if direction in ('left', 'right'):
        c.line(x, y - 6, x, y + 6)
    else:
        c.line(x - 6, y, x + 6, y)


def main():
    pdfmetrics.registerFont(TTFont('Arial', FONT))
    pdfmetrics.registerFont(TTFont('Arial-Bold', FONT_BOLD))

    page = landscape(A4)
    c = canvas.Canvas(str(OUT), pagesize=page)
    W, H = page

    c.setFillColor(colors.white)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    # Заголовок
    c.setFillColor(PRIMARY)
    c.setFont('Arial-Bold', 16)
    c.drawCentredString(W / 2, H - 40, 'ER-диаграмма базы данных «Тропа»')
    c.setFillColor(GREY)
    c.setFont('Arial', 9)
    c.drawCentredString(W / 2, H - 55, 'Схема реляционной базы данных (третья нормальная форма)')

    # Сущности
    entities = {
        'appuser': draw_entity(c, 30, 430, BOX_W, 'Пользователи\n(appuser)', [
            ('id', 'PK'), ('login', 'UQ'), ('last_name', ''), ('first_name', ''),
            ('patronymic', ''), ('role', ''),
        ]),
        'order': draw_entity(c, 235, 452, BOX_W, 'Заказы\n(order)', [
            ('id', 'PK'), ('number', 'UQ'), ('date', ''), ('client_id', 'FK'),
        ]),
        'orderitem': draw_entity(c, 440, 444, BOX_W, 'Позиции заказа\n(orderitem)', [
            ('id', 'PK'), ('order_id', 'FK'), ('variant_id', 'FK'),
            ('quantity', ''), ('unit_price', ''),
        ]),
        'productvariant': draw_entity(c, 440, 150, BOX_W, 'Исполнения\n(productvariant)', [
            ('id', 'PK'), ('product_id', 'FK'), ('variant', ''), ('stock_quantity', ''),
        ]),
        'product': draw_entity(c, 640, 120, BOX_W, 'Товары\n(product)', [
            ('id', 'PK'), ('article', 'UQ'), ('category', ''), ('subcategory', ''),
            ('image', ''), ('name', ''), ('producer', ''), ('description', ''),
            ('material', ''), ('base_price', ''),
        ]),
    }

    c.setStrokeColor(GREY)
    c.setLineWidth(1.1)

    # Связь 1: Пользователи 1 — N Заказы
    y1 = 490
    c.line(180, y1, 235, y1)
    tick_one(c, 186, y1, 'right')
    crow_foot(c, 229, y1, 'left')
    c.setFont('Arial', 8.5)
    c.setFillColor(GREY)
    c.drawCentredString(200, y1 + 8, '1')
    c.drawCentredString(214, y1 + 8, 'N')
    c.setFillColor(INK)
    c.setFont('Arial', 7)
    c.drawCentredString(207, y1 - 10, 'client_id')

    # Связь 2: Заказы 1 — N Позиции заказа
    c.line(385, y1, 440, y1)
    tick_one(c, 391, y1, 'right')
    crow_foot(c, 434, y1, 'left')
    c.setFillColor(GREY)
    c.setFont('Arial', 8.5)
    c.drawCentredString(405, y1 + 8, '1')
    c.drawCentredString(419, y1 + 8, 'N')
    c.setFillColor(INK)
    c.setFont('Arial', 7)
    c.drawCentredString(412, y1 - 10, 'order_id')

    # Связь 3: Позиции заказа N — 1 Исполнения
    c.line(515, 444, 515, 232)
    crow_foot(c, 515, 436, 'up')
    tick_one(c, 515, 240, 'down')
    c.setFillColor(GREY)
    c.setFont('Arial', 8.5)
    c.drawString(520, 420, 'N')
    c.drawString(520, 246, '1')
    c.setFillColor(INK)
    c.setFont('Arial', 7)
    c.drawString(522, 330, 'variant_id')

    # Связь 4: Исполнения N — 1 Товары
    y2 = 185
    c.line(590, y2, 640, y2)
    crow_foot(c, 596, y2, 'right')
    tick_one(c, 634, y2, 'left')
    c.setFillColor(GREY)
    c.setFont('Arial', 8.5)
    c.drawCentredString(607, y2 + 8, 'N')
    c.drawCentredString(621, y2 + 8, '1')
    c.setFillColor(INK)
    c.setFont('Arial', 7)
    c.drawCentredString(614, y2 - 10, 'product_id')

    # Легенда
    lx, ly = 30, 60
    c.setFont('Arial-Bold', 9)
    c.setFillColor(PRIMARY)
    c.drawString(lx, ly + 20, 'Легенда:')
    c.setFont('Arial', 8.5)
    items = [
        ('PK', PRIMARY, 'первичный ключ'),
        ('FK', FK_COLOR, 'внешний ключ'),
        ('UQ', UQ_COLOR, 'уникальное поле'),
        ('1 / N', GREY, 'мощность связи (один ко многим)'),
    ]
    cx = lx + 55
    for mark, color, text in items:
        c.setFillColor(color)
        c.setFont('Arial-Bold', 8)
        c.drawString(cx, ly + 20, mark)
        c.setFillColor(INK)
        c.setFont('Arial', 8.5)
        c.drawString(cx + 30, ly + 20, '— ' + text)
        cx += 30 + 30 + c.stringWidth(text, 'Arial', 8.5) + 22

    c.save()
    print(f'Сохранено: {OUT}')


if __name__ == '__main__':
    main()
