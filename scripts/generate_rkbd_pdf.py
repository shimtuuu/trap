"""Генерация PDF-документа о результате резервного копирования БД (РКБД)."""
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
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
BACKUP = BASE_DIR / 'backups' / f'user {WORKSTATION}.bak'
OUT = BASE_DIR / 'docs' / f'{WORKSTATION} РКБД {LAST_NAME}.pdf'


def main():
    pdfmetrics.registerFont(TTFont('Arial', FONT))
    pdfmetrics.registerFont(TTFont('Arial-Bold', FONT_BOLD))

    c = canvas.Canvas(str(OUT), pagesize=A4)
    W, H = A4

    c.setFillColor(colors.white)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    c.setFillColor(PRIMARY)
    c.setFont('Arial-Bold', 18)
    c.drawCentredString(W / 2, H - 60, 'Результат создания резервной копии базы данных')

    c.setFillColor(GREY)
    c.setFont('Arial', 11)
    c.drawCentredString(W / 2, H - 80, 'Модуль: «Разработка, администрирование и защита баз данных»')

    fields = [
        ('Номер рабочего места', WORKSTATION),
        ('Фамилия', LAST_NAME),
        ('Дата выполнения', date.today().strftime('%d.%m.%Y')),
        ('Система управления базами данных', 'SQLite (Django ORM)'),
        ('Имя базы данных', 'db.sqlite3'),
        ('Файл резервной копии', BACKUP.name),
        ('Размер резервной копии', f'{BACKUP.stat().st_size} байт'),
        ('Результат', 'Резервная копия создана успешно'),
    ]

    y = H - 130
    for label, value in fields:
        c.setFillColor(GREY)
        c.setFont('Arial', 11)
        c.drawString(60, y, label + ':')
        c.setFillColor(INK)
        c.setFont('Arial-Bold', 12)
        c.drawString(300, y, value)
        c.setStrokeColor(colors.HexColor('#e5e7eb'))
        c.setLineWidth(0.7)
        c.line(60, y - 12, W - 60, y - 12)
        y -= 40

    c.setFillColor(PRIMARY)
    c.setFont('Arial-Bold', 13)
    c.drawString(60, y - 10, 'Заключение:')
    c.setFillColor(INK)
    c.setFont('Arial', 11)
    text = (
        'Процедура резервного копирования выполнена средствами СУБД SQLite (online backup). '
        'Резервная копия пригодна для восстановления базы данных в случае аварийной ситуации '
        'и минимизирует риск потери данных.'
    )
    c.drawString(60, y - 28, text[:100])

    c.save()
    print(f'Сохранено: {OUT}')


if __name__ == '__main__':
    main()
