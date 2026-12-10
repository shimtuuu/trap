"""Генерация диаграммы прецедентов (Use Case) в форматах DRAWIO и PDF.

Диаграмма описывает основных акторов системы «Тропа», варианты использования
и связи между ними (ассоциации, обобщения, включения и расширения).
"""
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

BASE_DIR = Path(__file__).resolve().parent.parent
FONT = '/System/Library/Fonts/Supplemental/Arial.ttf'
FONT_BOLD = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
PRIMARY = colors.HexColor('#24684D')
INK = colors.HexColor('#1f2937')
GREY = colors.HexColor('#6b7280')

WORKSTATION = '1'
LAST_NAME = 'Иванов'
OUT_DRAWIO = BASE_DIR / 'docs' / f'{WORKSTATION} ДиаграммаПрецедентов {LAST_NAME}.drawio'
OUT_PDF = BASE_DIR / 'docs' / f'{WORKSTATION} ДиаграммаПрецедентов {LAST_NAME}.pdf'

# Логическая система координат (начало в левом верхнем углу, ось Y вниз).
# Каждая точка задана как (cx, cy) — центр элемента.
ACTORS = [
    ('admin', 'Администратор', 90, 120),
    ('manager', 'Менеджер', 90, 280),
    ('client', 'Авторизованный\nпользователь', 90, 440),
    ('guest', 'Гость', 90, 600),
]

GENERALIZATIONS = [
    ('admin', 'manager'),
    ('manager', 'client'),
]

USE_CASES = [
    ('login', 'Войти в систему', 480, 130, 180, 50),
    ('view_catalog', 'Просмотреть\nкаталог', 480, 620, 170, 55),
    ('search', 'Искать товары', 430, 300, 160, 50),
    ('filter', 'Фильтровать\nпо категории', 430, 400, 180, 55),
    ('sort', 'Сортировать\nпо цене', 430, 500, 160, 55),
    ('order', 'Оформить\nзаказ', 660, 430, 170, 60),
    ('select_variant', 'Выбрать исполнение\nи количество', 920, 360, 200, 55),
    ('cancel_order', 'Отказаться\nот заказа', 920, 530, 170, 55),
    ('view_orders', 'Просмотреть\nсписок заказов', 760, 150, 190, 55),
    ('view_order', 'Просмотреть\nсостав заказа', 760, 260, 190, 55),
    ('add_order', 'Добавить\nзаказ', 760, 380, 150, 55),
    ('delete_order', 'Удалить\nзаказ', 760, 480, 150, 50),
    ('edit_date', 'Изменить дату\nзаказа', 1020, 150, 170, 55),
    ('remove_item', 'Удалить позицию\nиз заказа', 1020, 260, 190, 55),
]

ASSOCIATIONS = [
    ('guest', 'view_catalog'),
    ('client', 'login'),
    ('client', 'view_catalog'),
    ('client', 'search'),
    ('client', 'filter'),
    ('client', 'sort'),
    ('client', 'order'),
    ('manager', 'view_orders'),
    ('manager', 'view_order'),
    ('manager', 'add_order'),
    ('manager', 'delete_order'),
    ('admin', 'edit_date'),
    ('admin', 'remove_item'),
]

INCLUDES = [('order', 'select_variant')]
EXTENDS = [('cancel_order', 'order')]

BOUNDARY = (360, 80, 1080, 690)  # x1, y1, x2, y2

# Параметры отрисовки PDF.
PAGE = landscape(A4)
SCALE = 0.7
OFFSET_X = 15
OFFSET_Y = 15


def actor_pos(key):
    for k, name, cx, cy in ACTORS:
        if k == key:
            return cx, cy
    return None


def use_case_pos(key):
    for k, name, cx, cy, w, h in USE_CASES:
        if k == key:
            return cx, cy, w, h
    return None


# --------------------------------------------------------------------------- #
# PDF                                                                          #
# --------------------------------------------------------------------------- #

def draw_actor(c, x, y, name):
    # Голова
    c.setStrokeColor(INK)
    c.setLineWidth(1.1)
    c.circle(x, y - 14, 7, fill=0, stroke=1)
    # Туловище
    c.line(x, y - 21, x, y - 40)
    # Руки
    c.line(x - 11, y - 30, x + 11, y - 30)
    # Ноги
    c.line(x, y - 40, x - 8, y - 52)
    c.line(x, y - 40, x + 8, y - 52)
    # Подпись
    c.setFillColor(INK)
    c.setFont('Arial-Bold', 10)
    lines = name.split('\n')
    ty = y - 64
    for line in lines:
        c.drawCentredString(x, ty, line)
        ty -= 13


def draw_use_case(c, cx, cy, w, h, label):
    x = cx - w / 2
    y = cy - h / 2
    c.setFillColor(colors.white)
    c.setStrokeColor(PRIMARY)
    c.setLineWidth(1.2)
    c.ellipse(x, y, x + w, y + h, fill=1, stroke=1)
    c.setFillColor(INK)
    c.setFont('Arial', 9)
    lines = label.split('\n')
    line_h = 12
    total = len(lines) * line_h
    ty = cy + total / 2 - line_h + 2
    for line in lines:
        c.drawCentredString(cx, ty, line)
        ty -= line_h


def draw_line(c, x1, y1, x2, y2, dashed=False, arrow=False):
    c.setStrokeColor(GREY)
    c.setLineWidth(1.0)
    if dashed:
        c.setDash(4, 3)
    else:
        c.setDash()
    c.line(x1, y1, x2, y2)
    c.setDash()
    if arrow:
        # Маленькая стрелка на конце.
        c.setFillColor(GREY)
        dx, dy = x2 - x1, y2 - y1
        import math
        length = math.hypot(dx, dy) or 1
        ux, uy = dx / length, dy / length
        px, py = -uy, ux
        c.line(x2, y2, x2 - ux * 8 - px * 4, y2 - uy * 8 - py * 4)
        c.line(x2, y2, x2 - ux * 8 + px * 4, y2 - uy * 8 + py * 4)


def build_pdf():
    pdfmetrics.registerFont(TTFont('Arial', FONT))
    pdfmetrics.registerFont(TTFont('Arial-Bold', FONT_BOLD))

    c = canvas.Canvas(str(OUT_PDF), pagesize=PAGE)
    W, H = PAGE

    c.setFillColor(colors.white)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    def tx(x):
        return OFFSET_X + x * SCALE

    def ty(y):
        return H - OFFSET_Y - y * SCALE

    c.setFillColor(PRIMARY)
    c.setFont('Arial-Bold', 15)
    c.drawCentredString(W / 2, H - 28, 'Диаграмма прецедентов (Use Case) — магазин «Тропа»')

    # Граница системы.
    bx1, by1, bx2, by2 = BOUNDARY
    c.setStrokeColor(PRIMARY)
    c.setLineWidth(1.2)
    c.setDash(4, 3)
    c.roundRect(tx(bx1), ty(by2), (bx2 - bx1) * SCALE, (by2 - by1) * SCALE, 6, fill=0, stroke=1)
    c.setDash()
    c.setFillColor(PRIMARY)
    c.setFont('Arial-Bold', 11)
    c.drawString(tx(bx1) + 10, ty(by1) + 12, 'Информационная система «Тропа»')

    # Акторы.
    for key, name, cx, cy in ACTORS:
        draw_actor(c, tx(cx), ty(cy), name)

    # Обобщения между акторами.
    for parent, child in GENERALIZATIONS:
        px, py = actor_pos(parent)
        cxx, cyy = actor_pos(child)
        draw_line(c, tx(px), ty(py + 40), tx(cxx), ty(cyy - 55), arrow=True)

    # Прецеденты.
    for key, name, cx, cy, w, h in USE_CASES:
        draw_use_case(c, tx(cx), ty(cy), w * SCALE, h * SCALE, name)

    # Ассоциации.
    for actor, uc in ASSOCIATIONS:
        ax, ay = actor_pos(actor)
        cx, cy, w, h = use_case_pos(uc)
        draw_line(c, tx(ax) + 14, ty(ay - 20), tx(cx) - w * SCALE / 2, ty(cy))

    # Включения и расширения.
    for src, dst in INCLUDES:
        sx, sy, sw, sh = use_case_pos(src)
        dx, dy, dw, dh = use_case_pos(dst)
        draw_line(c, tx(sx) - sw * SCALE / 2, ty(sy), tx(dx) + dw * SCALE / 2, ty(dy), dashed=True, arrow=True)
    for src, dst in EXTENDS:
        sx, sy, sw, sh = use_case_pos(src)
        dx, dy, dw, dh = use_case_pos(dst)
        draw_line(c, tx(sx) - sw * SCALE / 2, ty(sy), tx(dx) - dw * SCALE / 2, ty(dy), dashed=True, arrow=True)

    c.save()
    print(f'Сохранено: {OUT_PDF}')


# --------------------------------------------------------------------------- #
# DRAWIO                                                                       #
# --------------------------------------------------------------------------- #

def build_drawio():
    cells = []
    cell_id = 2

    def add_cell(value, style, vertex, x, y, w, h, parent='1', source=None, target=None):
        nonlocal cell_id
        cid = f'c{cell_id}'
        cell_id += 1
        attrs = f'id="{cid}" value="{escape(value)}" style="{escape(style)}"'
        if vertex:
            attrs += f' vertex="1" parent="{parent}"'
        else:
            attrs += f' edge="1" parent="{parent}" source="{source}" target="{target}"'
        geom = f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
        cells.append(f'<mxCell {attrs}>{geom}</mxCell>')
        return cid

    # Акторы.
    actor_ids = {}
    for key, name, cx, cy in ACTORS:
        actor_ids[key] = add_cell(
            name, 'shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;'
                  'outlineConnect=0;fontSize=12;', True, cx - 15, cy - 25, 30, 50
        )

    # Обобщения.
    for parent, child in GENERALIZATIONS:
        add_cell('', 'endArrow=block;endFill=0;html=1;', False, 0, 0, 0, 0,
                 source=actor_ids[parent], target=actor_ids[child])

    # Прецеденты.
    uc_ids = {}
    for key, name, cx, cy, w, h in USE_CASES:
        uc_ids[key] = add_cell(
            name, 'ellipse;whiteSpace=wrap;html=1;fontSize=12;', True,
            cx - w / 2, cy - h / 2, w, h
        )

    # Ассоциации.
    for actor, uc in ASSOCIATIONS:
        add_cell('', 'endArrow=none;html=1;rounded=0;', False, 0, 0, 0, 0,
                 source=actor_ids[actor], target=uc_ids[uc])

    # Включения и расширения.
    for src, dst in INCLUDES:
        add_cell('«include»', 'endArrow=open;dashed=1;html=1;fontSize=11;', False, 0, 0, 0, 0,
                 source=uc_ids[src], target=uc_ids[dst])
    for src, dst in EXTENDS:
        add_cell('«extend»', 'endArrow=open;dashed=1;html=1;fontSize=11;', False, 0, 0, 0, 0,
                 source=uc_ids[src], target=uc_ids[dst])

    # Граница системы.
    bx1, by1, bx2, by2 = BOUNDARY
    add_cell('Информационная система «Тропа»',
             'rounded=0;whiteSpace=wrap;html=1;fillColor=none;dashed=1;verticalAlign=top;'
             'fontSize=13;fontStyle=1;', True, bx1, by1, bx2 - bx1, by2 - by1)

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<mxfile host="app.diagrams.net" modified="2026-12-10T00:00:00.000Z" agent="GigaCode" '
        'version="24.0.0" type="device">\n'
        '  <diagram id="tropa-usecase" name="Диаграмма прецедентов">\n'
        '    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" '
        'connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1160" pageHeight="780" '
        'math="0" shadow="0">\n'
        '      <root>\n'
        '        <mxCell id="0"/>\n'
        '        <mxCell id="1" parent="0"/>\n'
        + '\n'.join(f'        {cell}' for cell in cells) + '\n'
        '      </root>\n'
        '    </mxGraphModel>\n'
        '  </diagram>\n'
        '</mxfile>\n'
    )
    OUT_DRAWIO.write_text(xml, encoding='utf-8')
    print(f'Сохранено: {OUT_DRAWIO}')


if __name__ == '__main__':
    build_drawio()
    build_pdf()
