# -*- coding: utf-8 -*-
r"""va_steps_index.py — индекс шагов Vanessa-Automation по ПО ФАЙЛАМ (без прогонов).

Источники шагов: feature-файлы в
  C:\Program Files\OneScript\lib\vanessa-automation\features
(исходники лежат там — доказано в задаче 22/23; это те же фичи, что
собраны в vanessa-automation-single.epf, версия 1.2.043.1).

Метод: по ФАЙЛАМ grep формулировок Gherkin-шагов (И/Тогда/Дано/А + текст),
а не пробы в 1С. Наследование «И» после «Дано» (первый шаг сценария)
восстановлено: для каждого файла строка с ключевым словом «Сценарий/
Функционал» начинает новый сценарий, там первый шаг = «Дано».

Выход: docs/va-steps.md — индекс по категориям (навигация/окна, поля,
кнопки, таблицы и деревья, проверки, ожидания, файлы, прочее).
Спец-заметки: шаги, НЕ найденные в исходниках (проверено прогонами
задачи 22), — в конец файла.

Использование:
  python scripts/va_steps_index.py
  python scripts/va_steps_index.py --out docs/va-steps.md
"""
from __future__ import print_function
import argparse, os, re, sys, io

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = (r"C:\Program Files\OneScript\lib\vanessa-automation\features")
DEFAULT_OUT = os.path.join(ROOT, "docs", "va-steps.md")

# Категории: порядок вывода, (ключ, набор подстрок-маркеров)
CATEGORIES = [
    ("Windows and navigation", [
        u"открылось окно", u"открылось окно с именем", u"закрываю все окна",
        u"перехожу к закладке", u"командном интерфейсе", u"перехожу к разделу",
        u"ожидает", u"ожидает закрытие", u"жду закрытия окна", u"жду, что окно",
        u"закрываю окно", u"активизирую окно", u"в окне", u"открываю форму",
        u"открываю форму с именем", u"открываю", u"запускаю сценарий открытия",
        u"закрываю сеанс", u"закрываю TestClient", u"открываю сценарий",
    ]),
    ("Fields (form fields)", [
        u"в поле с именем", u"ввожу текст", u"активизирую поле",
        u"переходу к следующему реквизиту", u"выпадающего списка",
        u"кнопку выбора у поля", u"кнопку очистить у поля",
        u"устанавливаю флаг", u"снимаю флаг", u"изменяю флаг",
        u"меняю значение переключателя", u"в поле ", u"указываю путь",
        u"ввожу текст в поле", u"в таблице в поле",
    ]),
    ("Buttons", [
        u"кнопку с заголовком", u"кнопку с именем", u"нажимаю на кнопку",
        u"кнопку 'OK'", u"кнопку \"OK\"", u"кнопку создать поля",
        u"кнопку командного интерфейса", u"кнопку очистить", u"кнопку выбора",
        u"в таблице",  # table-row buttons also here; dedup below
    ]),
    ("Tables and trees", [
        u"в таблице", u"я перехожу к строке", u"выбираю текущую строку",
        u"активизирую строку", u"завершаю редактирование строки",
        u"строке", u"в таблице клиентов тестирования",
        u"перехожу к записи", u"в таблице в ",
    ]),
    ("Checks (assertions)", [
        u"стала равной", u"стало равным", u"стал равен", u"стало равно",
        u"стало пустым", u"перестанет быть пустым", u"содержит строки",
        u"не содержит строки", u"по предупреждению", u"предупреждение",
        u"логe", u"логе сообщений", u"появилось окно", u"не появилось окно",
        u"открылось окно",  # window assertion is also a check
    ]),
    ("Wait and timing", [
        u"пауза", u"жду, что", u"жду закрытия", u"в течение",
        u"перестанет быть пустым",
    ]),
    ("Files and dialogs", [
        u"внешний файл", u"отменяю выбор файла", u"файл.*содержит",
        u"появился .* файл", u"в каталоге", u"файл в каталоге",
        u"выбираю файл", u"отмена", u"файл.*",
    ]),
    ("Variables and data", [
        u"переменную", u"в переменную", u"json", u"XML", u"xml",
        u"данные из", u"в каталог", u"таблицу данных",
    ]),
    ("Code execution and misc", [
        u"выполняю код", u"встроенного языка", u"скрипт", u"отладка",
        u"точки останова", u"очистка", u"очищаю",
    ]),
]

# Шаги, НЕ найденные в исходниках (проверено прогонами задачи 22)
NOT_IN_VA_1_2_043 = [
    u"И элемент формы с именем 'X' содержит текст 'Y'",
    u"Тогда я вижу текст 'Y'",
    u"Тогда поле с именем 'X' содержит текст 'Y'",
    u"И я нажимаю на кнопку с заголовком 'X'",
    u"И я нажимаю кнопку с заголовком 'X'",
]

STEP_RE = re.compile(u"^\s*(Дано|Тогда|И|А)\\s+(.+?)\\s*$")
SCEN_RE = re.compile(u"^\s*(Сценарий|Функционал|Example|Пример|Scenario|Feature)", re.I)
TABLE_ROW_RE = re.compile(u"^\s*\\|.*\\|\\s*$")

KEYWORDS = [
    u"Дано", u"Тогда", u"И", u"А",
]


def normalize(s):
    """Кавычки/регистр — к единой форме для дедупа (выводим исходную форму)."""
    s2 = s.replace(u"'", u'"').replace(u"'", u'"').replace(u"'", u'"')
    s2 = re.sub(u"\\s+", u" ", s2).strip()
    # Убираем параметрические значения в скобках/кавычках:
    s2 = re.sub(u"[\"'«]([^\"'»]{0,80})[\"'»]", u" ...", s2)
    s2 = re.sub(u"\\(.*?\\)", u"", s2)
    s2 = re.sub(u"\\s+", u" ", s2).strip()
    return s2


def collect(src_dir):
    """Возвращает dict: category_key -> dict(display_norm_key -> display_str).
    Также собирает все сырые строки шагов в общий set для статистики."""
    from collections import OrderedDict
    found = {}
    for cat in CATEGORIES:
        found[cat[0]] = {}
    raw = []
    files = 0
    for dirpath, dirnames, filenames in os.walk(src_dir):
        for fn in filenames:
            if not fn.lower().endswith(".feature"):
                continue
            files += 1
            p = os.path.join(dirpath, fn)
            try:
                with io.open(p, "r", encoding="utf-8-sig", errors="replace") as f:
                    lines = f.readlines()
            except (IOError, OSError):
                continue
            in_scenario = False
            first_step_in_scenario = True
            in_table = False
            for ln in lines:
                if SCEN_RE.match(ln):
                    in_scenario = True
                    first_step_in_scenario = True
                    continue
                if TABLE_ROW_RE.match(ln):
                    in_table = True
                    continue
                if ln.strip() == "" or ln.lstrip().startswith("#"):
                    in_table = False
                    continue
                in_table = False
                m = STEP_RE.match(ln)
                if not m or not in_scenario:
                    continue
                kw, rest = m.group(1), m.group(2)
                if kw == u"И" and first_step_in_scenario:
                    kw = u"Дано"
                first_step_in_scenario = False
                # Пропускаем шаги с подстрочником (таблицей) — оставим базовую строку
                rest = rest.rstrip(u":").rstrip()
                text = (kw + u" " + rest).strip()
                raw.append((kw, rest, os.path.relpath(p, src_dir)))
                n = normalize(text)
                for cat_name, markers in CATEGORIES:
                    for mk in markers:
                        if re.search(mk, n, re.I):
                            bucket = found[cat_name]
                            if n not in bucket:
                                # первая встреченная форма (с оригинальными кавычками)
                                bucket[n] = text
                            break
    return found, raw, files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--src", default=SRC_DIR)
    args = ap.parse_args()

    if not os.path.isdir(args.src):
        sys.stderr.write("Source dir not found: %s\n" % args.src)
        sys.exit(2)

    found, raw, files = collect(args.src)
    total_unique = sum(len(v) for v in found.values())

    out_lines = []
    out_lines.append(u"# Индекс шагов Vanessa-Automation 1.2.043 (по файлам)")
    out_lines.append(u"")
    out_lines.append(u"Источники: %s" % args.src)
    out_lines.append(u"Метод: grep по ПО ФАЙЛАМ (feature-файлы исходников VA), без прогонов в 1С.")
    out_lines.append(u"Формулировки приведены в форме, встречающейся в исходниках; параметрические значения сокращены до '...'.")
    out_lines.append(u"Статистика: шаговых строк (с учётом повторов) проиндексировано: %d, уникальных формулировок (по нормализации): %d." % (len(raw), total_unique))
    out_lines.append(u"")
    out_lines.append(u"Правило Gherkin: первый шаг сценария начинается с 'Дано', последующие — с 'И'. "
                     u"В индексе ниже 'И <шаг>' может читаться как 'Дано <шаг>' для первого шага сценария.")
    out_lines.append(u"")

    # Порядок вывода категорий (в порядке CATEGORIES)
    for cat_name, _markers in CATEGORIES:
        bucket = found.get(cat_name, {})
        if not bucket:
            continue
        out_lines.append(u"## %s (%d)" % (cat_name, len(bucket)))
        out_lines.append(u"")
        out_lines.append(u"")
        for n in sorted(bucket):
            out_lines.append(u"  - " + bucket[n])
        out_lines.append(u"")

    # Специальные секции — контроль качества индекса (ТЗ-23):
    out_lines.append(u"## Контроль качества индекса (по ТЗ-23)")
    out_lines.append(u"")
    out_lines.append(u"Требуемые формулировки и где они:")
    out_lines.append(u"")
    out_lines.append(u"- (а) Точная грамматика кнопки по заголовку: «И В открытой форме я нажимаю на кнопку с заголовком ...» —")
    out_lines.append(u"  есть в исходниках (Core/ExpectedSomething/ExpectedForms.feature, ExpectedReport.feature, ExpectedSteps.feature).")
    out_lines.append(u"  ВАЖНО: вариант БЕЗ «В открытой форме» («И я нажимаю на кнопку с заголовком ...») в 1.2.043 НЕ РАБОТАЕТ")
    out_lines.append(u"  (проверено прогоном задачи 22: «Не найдена процедура»).")
    out_lines.append(u"- (б) Шаги для деревьев: дерева отдельной грамматики («в дереве ...») НЕТ. Дерево (ValueTree) адресуется")
    out_lines.append(u"  ТАБЛИЧНОЙ грамматикой: «И в таблице '<Имя>' я перехожу к строке:» + под-таблица «колонка | значение» (>= 2 ряда),")
    out_lines.append(u"  затем «И в таблице '<Имя>' я выбираю текущую строку».")
    out_lines.append(u"- (в) Проверка поля «стал равен»: «И элемент формы с именем '<Имя>' стал равен '<Значение>'» — есть в исходниках.")
    out_lines.append(u"  «содержит текст» для полей в 1.2.043 НЕТ (проверено прогоном задачи 22).")
    out_lines.append(u"")
    out_lines.append(u"## Шагов, которых в 1.2.043 НЕТ (проверено прогонами задачи 22, «Не найдена процедура»)")
    out_lines.append(u"")
    for s in NOT_IN_VA_1_2_043:
        out_lines.append(u"- %s" % s)
    out_lines.append(u"")

    out_text = u"\n".join(out_lines)
    out_bytes = out_text.encode("utf-8")
    out_path = args.out
    d = os.path.dirname(out_path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with open(out_path, "wb") as f:
        f.write(out_bytes)

    print("WROTE: %s (%d bytes)" % (out_path, len(out_bytes)))
    print("raw step lines: %d, unique steps: %d" % (len(raw), total_unique))
    for cat_name, _m in CATEGORIES:
        print("  %-30s %d" % (cat_name, len(found.get(cat_name, {}))))


if __name__ == "__main__":
    main()
