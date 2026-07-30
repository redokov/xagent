"""
Генератор тестовых .docx файлов для neurodoc-summary.
Требует: python-docx (есть в .venv neuronir)
Запуск: .venv/Scripts/python tests/gen_docx.py
"""
from docx import Document
import os

TESTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

def make_docx_v1():
    """Договор v1 — с персональными данными."""
    d = Document()
    d.add_heading("Договор поставки № 2024/07-001", 0)
    d.add_paragraph("г. Москва, 01 июля 2024 г.")
    d.add_paragraph(
        'ООО "Ромашка", в лице генерального директора Иванова Ивана Ивановича '
        '(далее — Поставщик), и ООО "Василёк", в лице генерального директора '
        'Петрова Петра Петровича (далее — Покупатель), заключили настоящий договор.'
    )
    d.add_heading("1. Предмет договора", 1)
    d.add_paragraph("Поставщик обязуется поставить товар согласно спецификации.")
    d.add_heading("2. Цена и порядок расчетов", 1)
    d.add_paragraph("Общая сумма: 1 500 000 (Один миллион пятьсот тысяч) рублей.")
    d.add_paragraph("Реквизиты Поставщика:")
    d.add_paragraph("ИНН 7701234567, КПП 770101001")
    d.add_paragraph("Р/с 40702810800000001234 в ПАО Сбербанк, БИК 044525225")
    d.add_heading("3. Контакты", 1)
    d.add_paragraph("Поставщик: +7 (495) 123-45-67, sale@romashka-ooo.ru")
    d.add_paragraph("Покупатель: +7 (495) 765-43-21, buy@vasilek-ooo.ru")
    d.save(os.path.join(TESTS_DIR, "contract_v1.docx"))

def make_docx_v2():
    """Договор v2 — с изменениями и добавленным пунктом о штрафах."""
    d = Document()
    d.add_heading("Договор поставки № 2024/07-001", 0)
    d.add_paragraph("г. Москва, 01 июля 2024 г.")
    d.add_paragraph(
        'ООО "Ромашка", в лице генерального директора Иванова Ивана Ивановича '
        '(далее — Поставщик), и ООО "Василёк", в лице генерального директора '
        'Петрова Петра Петровича (далее — Покупатель), заключили настоящий договор.'
    )
    d.add_heading("1. Предмет договора", 1)
    d.add_paragraph("Поставщик обязуется поставить товар согласно спецификации.")
    d.add_heading("2. Цена и порядок расчетов", 1)
    d.add_paragraph("Общая сумма: 1 500 000 (Один миллион пятьсот тысяч) рублей.")
    d.add_paragraph(
        "Добавлено: В случае просрочки оплаты Покупатель уплачивает пеню "
        "в размере 0.1% от неоплаченной суммы за каждый день просрочки."
    )
    d.add_paragraph("Реквизиты Поставщика:")
    d.add_paragraph("ИНН 7701234567, КПП 770101001")
    d.add_paragraph("Р/с 40702810800000001234 в ПАО Сбербанк, БИК 044525225")
    d.add_heading("3. Ответственность сторон", 1)
    d.add_paragraph(
        "Новый раздел: Стороны несут ответственность за неисполнение "
        "обязательств в соответствии с законодательством РФ."
    )
    d.add_paragraph("Споры решаются в Арбитражном суде г. Москвы.")
    d.add_heading("4. Контакты", 1)
    d.add_paragraph("Поставщик: +7 (495) 123-45-67, sale@romashka-ooo.ru")
    d.add_paragraph("Покупатель: +7 (495) 765-43-21, buy@vasilek-ooo.ru")
    d.save(os.path.join(TESTS_DIR, "contract_v2.docx"))

def make_docx_no_pii():
    """Документ без персональных данных."""
    d = Document()
    d.add_heading("Техническое описание архитектуры", 0)
    d.add_paragraph("Документ описывает архитектуру модуля логирования.")
    d.add_heading("Компоненты", 1)
    for item in [
        "Модуль сбора логов",
        "Модуль ротации",
        "Модуль отправки в центральное хранилище",
    ]:
        d.add_paragraph(item, style="List Bullet")
    d.add_heading("Конфигурация", 1)
    d.add_paragraph('logLevel: INFO')
    d.add_paragraph('maxFileSize: 100MB')
    d.add_paragraph('retentionDays: 30')
    d.save(os.path.join(TESTS_DIR, "no_pii.docx"))

def make_docx_large():
    """Большой документ ~50 параграфов."""
    d = Document()
    d.add_heading("Большой документ для нагрузочного тестирования", 0)
    d.add_paragraph(
        "Документ содержит большое количество текста для проверки "
        "производительности neuronir на объёмных файлах."
    )
    for i in range(50):
        d.add_heading(f"Раздел {i+1}", 1)
        d.add_paragraph(
            f"Содержание раздела {i+1}. Здесь находится текст, который может "
            f"содержать персональные данные различных типов."
        )
        if i % 5 == 0:
            d.add_paragraph(f"Контакт: Иванов И.И., тел. +7 (999) {100+i:05d}, "
                          f"email: user{i}@example.com")
        if i % 7 == 0:
            d.add_paragraph(f"Адрес: г. Москва, ул. Тестовая, д. {i}")
        if i % 3 == 0:
            d.add_paragraph(f"Счет № 40702810{i:08d} в банке ТестБанк")
    d.save(os.path.join(TESTS_DIR, "large_v1.docx"))
    # v2 = v1 + одно изменение
    d.add_paragraph("НОВЫЙ ПУНКТ В КОНЦЕ ДОКУМЕНТА: дополнение к разделу 50.")
    d.save(os.path.join(TESTS_DIR, "large_v2.docx"))


if __name__ == "__main__":
    print("Generating test .docx files...")
    make_docx_v1()
    make_docx_v2()
    make_docx_no_pii()
    make_docx_large()
    print("Done:")
    for f in os.listdir(TESTS_DIR):
        if f.endswith(".docx"):
            size = os.path.getsize(os.path.join(TESTS_DIR, f))
            print(f"  {f}: {size:,} bytes")
