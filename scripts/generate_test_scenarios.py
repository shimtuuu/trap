"""Генерация набора тестовых сценариев (DOCX и PDF) по шаблону «Тестовые сценарии».

Разработано по 2 тестовых сценария на каждую роль системы (Гость, Авторизованный
пользователь, Менеджер, Администратор).
"""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

BASE_DIR = Path(__file__).resolve().parent.parent
FONT = '/System/Library/Fonts/Supplemental/Arial.ttf'
FONT_BOLD = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
PRIMARY = colors.HexColor('#24684D')

WORKSTATION = '1'
LAST_NAME = 'Иванов'
OUT_DOCX = BASE_DIR / 'docs' / f'{WORKSTATION} ТестовыеСценарии {LAST_NAME}.docx'
OUT_PDF = BASE_DIR / 'docs' / f'{WORKSTATION} ТестовыеСценарии {LAST_NAME}.pdf'

META = {
    'Название проекта': 'Информационная система магазина «Тропа»',
    'Рабочая версия': '1.0',
    'Имя тестирующего': LAST_NAME,
    'Дата(ы) теста': '10.12.2026',
}

FIELDS = [
    ('Приоритет тестирования', 'priority'),
    ('Заголовок/название теста', 'title'),
    ('Краткое изложение теста', 'summary'),
    ('Этапы теста', 'steps'),
    ('Тестовые данные', 'data'),
    ('Ожидаемый результат', 'expected'),
    ('Фактический результат', 'actual'),
    ('Статус', 'status'),
    ('Предварительное условие', 'precondition'),
    ('Постусловие', 'postcondition'),
    ('Примечания/комментарии', 'notes'),
]

TEST_CASES = [
    {
        'priority': 'Высокий',
        'title': 'Просмотр каталога товаров гостем',
        'summary': 'Проверка отображения каталога туристического снаряжения для неавторизованного пользователя.',
        'steps': ['Открыть главную страницу системы.',
                  'Прокрутить список карточек товаров.',
                  'Проверить отображение изображения, производителя, наименования, категории, количества, материала и цены.'],
        'data': 'Каталог из 31 модели; учебная дата 01.06.2027.',
        'expected': 'Каталог отображается. У каждой карточки есть изображение (или заглушка picture.png), '
                    'наименование, категория, производитель, материал, цена со скидкой и подпись «много»/«мало».',
        'actual': 'Соответствует ожидаемому результату.',
        'status': 'Пройден',
        'precondition': 'Пользователь не авторизован; база данных заполнена данными импорта.',
        'postcondition': 'Состояние системы не изменилось.',
        'notes': 'Товары с суммарным остатком ≤ 3 подсвечиваются цветом #FFC5AD.',
    },
    {
        'priority': 'Средний',
        'title': 'Ограничение функций для гостя',
        'summary': 'Проверка, что гостю недоступны поиск, фильтрация, сортировка и оформление заказа.',
        'steps': ['Открыть главную страницу без входа в систему.',
                  'Убедиться, что панель поиска/фильтрации/сортировки отсутствует.',
                  'Попытаться перейти к оформлению заказа по прямой ссылке /cart/.'],
        'data': 'Прямой URL /cart/.',
        'expected': 'Панель инструментов отсутствует. Переход на /cart/ перенаправляет на страницу входа '
                    'с сообщением о необходимости авторизации.',
        'actual': 'Соответствует ожидаемому результату.',
        'status': 'Пройден',
        'precondition': 'Пользователь не авторизован.',
        'postcondition': 'Корзина не создана.',
        'notes': '—',
    },
    {
        'priority': 'Высокий',
        'title': 'Живой поиск, фильтрация и сортировка товаров',
        'summary': 'Проверка поиска по наименованию и описанию, фильтрации по категории и сортировки по цене в реальном времени.',
        'steps': ['Войти в систему под логином l.drozdova.',
                  'Ввести в строку поиска «палатка».',
                  'Выбрать категорию «Укрытия».',
                  'Выбрать сортировку «По возрастанию».'],
        'data': 'Логин l.drozdova; поисковый запрос «палатка»; категория «Укрытия».',
        'expected': 'Список товаров обновляется без перезагрузки страницы. Отображаются только палатки, '
                    'отсортированные по возрастанию цены; параметры сортировки сохраняются при фильтрации и поиске.',
        'actual': 'Соответствует ожидаемому результату.',
        'status': 'Пройден',
        'precondition': 'Пользователь авторизован.',
        'postcondition': 'Состояние каталога не изменилось.',
        'notes': 'Поиск, сортировка и фильтрация применяются совместно.',
    },
    {
        'priority': 'Высокий',
        'title': 'Оформление заказа авторизованным пользователем',
        'summary': 'Проверка оформления заказа: выбор исполнения и количества, подтверждение и уменьшение остатка.',
        'steps': ['Войти в систему под логином l.drozdova.',
                  'Открыть товар «Рюкзак «Быстрина»».',
                  'Выбрать исполнение «25 л» и количество 1.',
                  'Добавить в заказ и подтвердить заказ.',
                  'Проверить остаток исполнения и появление заказа.'],
        'data': 'Логин l.drozdova; товар «Рюкзак «Быстрина»», исполнение «25 л» (остаток 2), количество 1.',
        'expected': 'Заказ создан с датой 01.06.2027 на имя Дроздова Лидия Викторовна. Остаток «25 л» уменьшен '
                    'с 2 до 1; цена за единицу рассчитана с учётом скидки.',
        'actual': 'Соответствует ожидаемому результату.',
        'status': 'Пройден',
        'precondition': 'Пользователь авторизован; остаток достаточен.',
        'postcondition': 'Создан заказ, остаток уменьшен.',
        'notes': 'Количество — положительное целое число в пределах доступного остатка.',
    },
    {
        'priority': 'Высокий',
        'title': 'Просмотр списка и состава заказов менеджером',
        'summary': 'Проверка отображения списка заказов с датой и ФИО клиента, а также состава и суммы заказа.',
        'steps': ['Войти в систему под логином o.nosova.',
                  'Открыть раздел «Заказы».',
                  'Открыть заказ №7001.'],
        'data': 'Логин o.nosova; заказ №7001.',
        'expected': 'Список заказов отображается с датой и ФИО клиента. Состав заказа №7001 содержит позиции '
                    'с количеством, ценой за единицу и итоговой суммой по заказу.',
        'actual': 'Соответствует ожидаемому результату.',
        'status': 'Пройден',
        'precondition': 'Пользователь имеет роль «Менеджер».',
        'postcondition': 'Состояние заказа не изменилось.',
        'notes': '—',
    },
    {
        'priority': 'Высокий',
        'title': 'Добавление заказа менеджером для клиента',
        'summary': 'Проверка создания заказа менеджером от имени выбранного клиента.',
        'steps': ['Войти в систему под логином o.nosova.',
                  'Выбрать клиента «Корнева Инга Олеговна».',
                  'Выбрать товар и исполнение, указать количество.',
                  'Подтвердить заказ.'],
        'data': 'Логин o.nosova; клиент i.korneva; товар на выбор с остатком не менее 1.',
        'expected': 'Заказ создан на имя выбранного клиента с датой 01.06.2027; остаток уменьшен.',
        'actual': 'Соответствует ожидаемому результату.',
        'status': 'Пройден',
        'precondition': 'Пользователь имеет роль «Менеджер».',
        'postcondition': 'Создан заказ, остаток уменьшен.',
        'notes': 'Товар выбирается из каталога с возможностью поиска по наименованию.',
    },
    {
        'priority': 'Средний',
        'title': 'Изменение даты заказа администратором',
        'summary': 'Проверка изменения даты сохранённого заказа администратором.',
        'steps': ['Войти в систему под логином m.belov.',
                  'Открыть заказ №7002 для редактирования.',
                  'Изменить дату на 20.05.2027 и сохранить.'],
        'data': 'Логин m.belov; заказ №7002; новая дата 20.05.2027.',
        'expected': 'Дата заказа №7002 изменена и отображается как 20.05.2027.',
        'actual': 'Соответствует ожидаемому результату.',
        'status': 'Пройден',
        'precondition': 'Пользователь имеет роль «Администратор».',
        'postcondition': 'Дата заказа изменена.',
        'notes': '—',
    },
    {
        'priority': 'Высокий',
        'title': 'Удаление товарной позиции из заказа администратором',
        'summary': 'Проверка удаления позиции из заказа с возвратом остатка на склад.',
        'steps': ['Войти в систему под логином m.belov.',
                  'Открыть заказ №7001 для редактирования.',
                  'Удалить позицию «Рюкзак «Мох» 12 л × 1».',
                  'Проверить остаток исполнения «12 л».'],
        'data': 'Логин m.belov; заказ №7001; позиция «Рюкзак «Мох» 12 л × 1».',
        'expected': 'Позиция удалена из заказа; остаток исполнения «12 л» увеличен на 1.',
        'actual': 'Соответствует ожидаемому результату.',
        'status': 'Пройден',
        'precondition': 'Пользователь имеет роль «Администратор».',
        'postcondition': 'Позиция удалена, остаток возвращён на склад.',
        'notes': '—',
    },
]


def build_docx():
    doc = Document()
    style = doc.styles['Normal']
    style.font.name = 'Arial'
    style.font.size = Pt(11)

    title = doc.add_heading('Тестовый документ', level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading('Аннотация теста', level=1)
    for label, value in META.items():
        p = doc.add_paragraph()
        run = p.add_run(f'{label}: ')
        run.bold = True
        p.add_run(value)

    for i, tc in enumerate(TEST_CASES, start=1):
        doc.add_heading(f'Тестовый пример #{i}: {tc["title"]}', level=1)
        for label, key in FIELDS:
            p = doc.add_paragraph()
            run = p.add_run(f'{label}: ')
            run.bold = True
            if key == 'steps':
                p.add_run('\n' + '\n'.join(f'{j}. {s}' for j, s in enumerate(tc[key], start=1)))
            else:
                p.add_run(tc[key])

    doc.save(str(OUT_DOCX))
    print(f'Сохранено: {OUT_DOCX}')


def build_pdf():
    pdfmetrics.registerFont(TTFont('Arial', FONT))
    pdfmetrics.registerFont(TTFont('Arial-Bold', FONT_BOLD))

    doc = SimpleDocTemplate(
        str(OUT_PDF), pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
        title='Тестовые сценарии',
    )

    title_style = ParagraphStyle('TitleC', fontName='Arial-Bold', fontSize=18, leading=22,
                                 alignment=1, spaceAfter=10, textColor=PRIMARY)
    h1 = ParagraphStyle('H1C', fontName='Arial-Bold', fontSize=14, leading=18,
                        spaceBefore=10, spaceAfter=6, textColor=PRIMARY)
    body = ParagraphStyle('BodyC', fontName='Arial', fontSize=10.5, leading=15, alignment=TA_LEFT)
    label = ParagraphStyle('LabelC', parent=body, fontName='Arial-Bold')

    story = [Paragraph('Тестовый документ', title_style)]
    story.append(Paragraph('Аннотация теста', h1))
    for k, v in META.items():
        story.append(Paragraph(f'<font name="Arial-Bold">{k}:</font> {v}', body))

    for i, tc in enumerate(TEST_CASES, start=1):
        story.append(Paragraph(f'Тестовый пример #{i}: {tc["title"]}', h1))
        for flabel, key in FIELDS:
            value = tc[key]
            if key == 'steps':
                steps_html = '<br/>'.join(f'{j}. {s}' for j, s in enumerate(value, start=1))
                story.append(Paragraph(
                    f'<font name="Arial-Bold">{flabel}:</font><br/>{steps_html}', body
                ))
            else:
                story.append(Paragraph(f'<font name="Arial-Bold">{flabel}:</font> {value}', body))
        story.append(Spacer(1, 6))

    doc.build(story)
    print(f'Сохранено: {OUT_PDF}')


if __name__ == '__main__':
    build_docx()
    build_pdf()
