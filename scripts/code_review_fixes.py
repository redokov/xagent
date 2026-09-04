# -*- coding: utf-8 -*-
# Утилита для применения фиксов из docs/code-review.md.
# Запускается из bash: python scripts/code_review_fixes.py

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'src', 'cfe', 'neurodoc-summary')

# ---- helpers ----------------------------------------------------------

def read_text(path):
    with io.open(path, 'r', encoding='utf-8') as f:
        return f.read()


def write_text(path, content):
    with io.open(path, 'w', encoding='utf-8') as f:
        f.write(content)


def must_exist(path):
    if not os.path.exists(path):
        raise SystemExit('Not found: ' + path)


# ---- T1: Configuration.xml — add Constant НейроРезюмеNeuronirURL ----

def t1_configuration():
    p = os.path.join(BASE, 'Configuration.xml')
    must_exist(p)
    text = read_text(p)
    needle = '\t\t\t<Constant>НейроРезюмеOpenAIURL</Constant>'
    if needle not in text:
        raise SystemExit('T1: anchor not found')
    if 'НейроРезюмеNeuronirURL' in text:
        print('T1 already applied')
        return
    text = text.replace(
        needle,
        '\t\t\t<Constant>НейроРезюмеNeuronirURL</Constant>\n\t\t\t<Constant>НейроРезюмеOpenAIURL</Constant>',
        1,
    )
    write_text(p, text)
    print('T1 ok')


# ---- T2: EventSubscriptions — Source = BusinessProcess.Согласование ---

def t2_event_source():
    import glob
    files = glob.glob(os.path.join(BASE, 'EventSubscriptions', '*.xml'))
    if not files:
        raise SystemExit('T2: no EventSubscriptions xml')
    p = files[0]
    text = read_text(p)
    needle = '\t\t\t<Source>\n\t\t\t</Source>'
    if needle not in text:
        print('T2 already applied or format differs')
        return
    repl = (
        '\t\t\t<Source>\n'
        '\t\t\t\t<v8:Type>cfg:BusinessProcess.Согласование</v8:Type>\n'
        '\t\t\t</Source>'
    )
    text = text.replace(needle, repl, 1)
    write_text(p, text)
    print('T2 ok')


# ---- T10: ScheduledJobs Ext/Schedule.xml -------------------------------

def t10_schedule():
    import glob
    sj = glob.glob(os.path.join(BASE, 'ScheduledJobs', '*.xml'))
    if not sj:
        raise SystemExit('T10: no ScheduledJobs xml')
    name = os.path.basename(sj[0]).replace('.xml', '')
    ext_dir = os.path.join(BASE, 'ScheduledJobs', name, 'Ext')
    os.makedirs(ext_dir, exist_ok=True)
    p = os.path.join(ext_dir, 'Schedule.xml')
    if os.path.exists(p):
        print('T10 already exists')
        return
    schedule_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<JobSchedule xmlns="http://v8.1c.ru/8.3/xcf/extrnprops" '
        'xmlns:ent="http://v8.1c.ru/8.1/data/enterprise" '
        'xmlns:xs="http://www.w3.org/2001/XMLSchema" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" version="2.22">\n'
        '\t<Schedule BeginDate="0001-01-01" EndDate="0001-01-01" BeginTime="00:00:00" '
        'EndTime="23:59:59" CompletionTime="00:00:00" CompletionInterval="0" '
        'RepeatPeriodInDay="1800" RepeatPause="0" WeekDayInMonth="0" DayInMonth="0" '
        'WeeksPeriod="1" DaysRepeatPeriod="1">\n'
        '\t\t<ent:WeekDays>1 2 3 4 5 6 7</ent:WeekDays>\n'
        '\t\t<ent:Months>1 2 3 4 5 6 7 8 9 10 11 12</ent:Months>\n'
        '\t</Schedule>\n'
        '</JobSchedule>\n'
    )
    write_text(p, schedule_xml)
    print('T10 ok')


# ---- T7: InformationRegisters — add Resource Ошибка -------------------

def t7_register_error_field():
    import glob
    files = glob.glob(os.path.join(BASE, 'InformationRegisters', '*.xml'))
    if not files:
        raise SystemExit('T7: no register xml')
    p = files[0]
    text = read_text(p)
    if '<Name>Ошибка</Name>' in text:
        print('T7 already applied')
        return
    needle = '\t\t</ChildObjects>\n\t</InformationRegister>'
    if needle not in text:
        raise SystemExit('T7: anchor not found')
    block = (
        '\t\t\t<Resource uuid="c3b9f1b1-2d5b-4d11-9b3c-9f3a4f8a2a01">\n'
        '\t\t\t\t<Properties>\n'
        '\t\t\t\t\t<Name>Ошибка</Name>\n'
        '\t\t\t\t\t<Synonym>\n'
        '\t\t\t\t\t\t<v8:item>\n'
        '\t\t\t\t\t\t\t<v8:lang>ru</v8:lang>\n'
        '\t\t\t\t\t\t\t<v8:content>Текст ошибки</v8:content>\n'
        '\t\t\t\t\t\t</v8:item>\n'
        '\t\t\t\t\t</Synonym>\n'
        '\t\t\t\t\t<Comment/>\n'
        '\t\t\t\t\t<Type>\n'
        '\t\t\t\t\t\t<v8:Type>xs:string</v8:Type>\n'
        '\t\t\t\t\t\t<v8:StringQualifiers>\n'
        '\t\t\t\t\t\t\t<v8:Length>0</v8:Length>\n'
        '\t\t\t\t\t\t\t<v8:AllowedLength>Variable</v8:AllowedLength>\n'
        '\t\t\t\t\t\t</v8:StringQualifiers>\n'
        '\t\t\t\t\t</Type>\n'
        '\t\t\t\t\t<PasswordMode>false</PasswordMode>\n'
        '\t\t\t\t\t<Format/>\n'
        '\t\t\t\t\t<EditFormat/>\n'
        '\t\t\t\t\t<ToolTip/>\n'
        '\t\t\t\t\t<MarkNegatives>false</MarkNegatives>\n'
        '\t\t\t\t\t<Mask/>\n'
        '\t\t\t\t\t<MultiLine>true</MultiLine>\n'
        '\t\t\t\t\t<ExtendedEdit>false</ExtendedEdit>\n'
        '\t\t\t\t\t<MinValue xsi:nil="true"/>\n'
        '\t\t\t\t\t<MaxValue xsi:nil="true"/>\n'
        '\t\t\t\t\t<FillFromFillingValue>false</FillFromFillingValue>\n'
        '\t\t\t\t\t<FillValue xsi:type="xs:string"/>\n'
        '\t\t\t\t\t<FillChecking>DontCheck</FillChecking>\n'
        '\t\t\t\t\t<ChoiceFoldersAndItems>Items</ChoiceFoldersAndItems>\n'
        '\t\t\t\t\t<ChoiceParameterLinks/>\n'
        '\t\t\t\t\t<ChoiceParameters/>\n'
        '\t\t\t\t\t<QuickChoice>Auto</QuickChoice>\n'
        '\t\t\t\t\t<CreateOnInput>Auto</CreateOnInput>\n'
        '\t\t\t\t\t<ChoiceForm/>\n'
        '\t\t\t\t\t<LinkByType/>\n'
        '\t\t\t\t\t<ChoiceHistoryOnInput>Auto</ChoiceHistoryOnInput>\n'
        '\t\t\t\t\t<Indexing>DontIndex</Indexing>\n'
        '\t\t\t\t\t<FullTextSearch>Use</FullTextSearch>\n'
        '\t\t\t\t\t<DataHistory>Use</DataHistory>\n'
        '\t\t\t\t</Properties>\n'
        '\t\t\t</Resource>\n'
        + needle
    )
    text = text.replace(needle, block, 1)
    write_text(p, text)
    print('T7 ok')


# ---- Module.bsl — T3, T4, T5, T6, T8, T11 ------------------------------

def t_module():
    import glob
    files = glob.glob(os.path.join(BASE, 'CommonModules', '*', 'Ext', 'Module.bsl'))
    if not files:
        raise SystemExit('Module: not found')
    p = files[0]
    text = read_text(p)
    orig = text

    # T8: Лог — truncate comment to 10 Kb
    if 'Лев(Строка(Текст)' not in text:
        text = text.replace(
            '\tЗаписьЖурналаРегистрации(\n\t\t"НейроРезюме.Сервер",\n\t\tУровень,\n\t\tСтрока(Текст));',
            '\tЗаписьЖурналаРегистрации(\n\t\t"НейроРезюме.Сервер",\n\t\tУровень,\n\t\tЛев(Строка(Текст), 10000));',
        )

    # T3+T11: BeforeWrite — wrap heavy ПолучитьОбъект in Попытка
    if '// Тяжёлое чтение старого объекта (обёрнуто в Попытка' not in text:
        text = text.replace(
            '\t\t// Получаем старые данные из БД\n\t\tСтарыйОбъект = Источник.Ссылка.ПолучитьОбъект();\n',
            '\t\t// Получаем старые данные из БД (обёрнуто в Попытка, см. T11)\n'
            '\t\tПопытка\n'
            '\t\t\tСтарыйОбъект = Источник.Ссылка.ПолучитьОбъект();\n'
            '\t\tИсключение\n'
            '\t\t\tЛог("Не удалось получить старый объект процесса: " + ОбработкаОшибок.ПодробноеПредставлениеОшибки(ИнформацияОбОшибке()), "WARNING");\n'
            '\t\t\tВозврат;\n'
            '\t\tКонецПопытки;\n',
        )

    # T5: ПоставитьВОчередь — Прочитать() before Количество()
    if 'НаборЗаписей.Прочитать(); // T5' not in text:
        text = text.replace(
            '\tНаборЗаписей.Отбор.ЗадачаСогласования.Установить(ЗадачаСсылка);\n\n\tЕсли НаборЗаписей.Количество() = 0 Тогда',
            '\tНаборЗаписей.Отбор.ЗадачаСогласования.Установить(ЗадачаСсылка);\n'
            '\tНаборЗаписей.Прочитать(); // T5: обязательно перед Количество()\n\n'
            '\tЕсли НаборЗаписей.Количество() = 0 Тогда',
        )

    # T6: ОписаниеОшибки() -> ПодробноеПредставлениеОшибки(ИнформацияОбОшибке())
    text = text.replace(
        'ОписаниеОшибки()',
        'ОбработкаОшибок.ПодробноеПредставлениеОшибки(ИнформацияОбОшибке())',
    )

    # T4: function РазобратьURL and HTTPСоединение with host/port
    if '// === РазобратьURL (T4)' not in text:
        helper = (
            '\n// === РазобратьURL (T4) ===\n'
            '// Парсит полный URL в host, port, secure.\n'
            '// Используется для HTTPСоединение(Server, Port, ..., Secure).\n'
            'Функция РазобратьURL(URL)\n\n'
            '\tРезультат = Новый Структура;\n'
            '\tРезультат.Вставить("Host", "");\n'
            '\tРезультат.Вставить("Port", 80);\n'
            '\tРезультат.Вставить("Secure", Ложь);\n\n'
            '\tЕсли ПустаяСтрока(URL) Тогда\n'
            '\t\tВозврат Результат;\n'
            '\tКонецЕсли;\n\n'
            '\tРабочийURL = СокрЛП(URL);\n'
            '\tНижнийURL = НРег(РабочийURL);\n'
            '\tЕсли СтрНачинаетсяС(НижнийURL, "https://") Тогда\n'
            '\t\tРезультат.Secure = Истина;\n'
            '\t\tРезультат.Port = 443;\n'
            '\t\tРабочийURL = Сред(РабочийURL, 9);\n'
            '\tИначеЕсли СтрНачинаетсяС(НижнийURL, "http://") Тогда\n'
            '\t\tРабочийURL = Сред(РабочийURL, 8);\n'
            '\tКонецЕсли;\n\n'
            '\t// Отрезаем путь/запрос: host[:port][/path]\n'
            '\tПозСлэша = Найти(РабочийURL, "/");\n'
            '\tЕсли ПозСлэша > 0 Тогда\n'
            '\t\tХостПорт = Лев(РабочийURL, ПозСлэша - 1);\n'
            '\tИначе\n'
            '\t\tХостПорт = РабочийURL;\n'
            '\tКонецЕсли;\n\n'
            '\tПозДвоеточия = Найти(ХостПорт, ":");\n'
            '\tЕсли ПозДвоеточия > 0 Тогда\n'
            '\t\tРезультат.Host = Лев(ХостПорт, ПозДвоеточия - 1);\n'
            '\t\tСтрокаПорта = Сред(ХостПорт, ПозДвоеточия + 1);\n'
            '\t\tПопытка\n'
            '\t\t\tРезультат.Port = Число(СтрокаПорта);\n'
            '\t\tИсключение\n'
            '\t\t\t// невалидный порт — оставляем 80/443\n'
            '\t\tКонецПопытки;\n'
            '\tИначе\n'
            '\t\tРезультат.Host = ХостПорт;\n'
            '\tКонецЕсли;\n\n'
            '\tВозврат Результат;\n\n'
            'КонецФункции\n'
        )
        text = text + helper

    # T4: replace HTTPСоеединение(NeuronirURL) (3 times) with parsed host/port
    if 'HTTPСоединение(РазобратьURL(' not in text:
        text = text.replace(
            '\t\tHTTP = Новый HTTPСоединение(NeuronirURL);',
            '\t\tУРЛ = РазобратьURL(NeuronirURL);\n'
            '\t\tHTTP = Новый HTTPСоединение(УРЛ.Host, УРЛ.Port, "", "", 60, 120, УРЛ.Secure);',
        )
        text = text.replace(
            '\t\t\tСтатусHTTP = Новый HTTPСоединение(NeuronirURL);',
            '\t\t\tСтатусURL = РазобратьURL(NeuronirURL);\n'
            '\t\t\tСтатусHTTP = Новый HTTPСоединение(СтатусURL.Host, СтатусURL.Port, "", "", 60, 120, СтатусURL.Secure);',
        )
        text = text.replace(
            '\t\tСкачатьHTTP = Новый HTTPСоединение(NeuronirURL);',
            '\t\tСкачатьURL = РазобратьURL(NeuronirURL);\n'
            '\t\tСкачатьHTTP = Новый HTTPСоединение(СкачатьURL.Host, СкачатьURL.Port, "", "", 60, 120, СкачатьURL.Secure);',
        )
        # OpenAI URL
        text = text.replace(
            '\t\tHTTP = Новый HTTPСоединение(URL);',
            '\t\tУРЛ = РазобратьURL(URL);\n'
            '\t\tHTTP = Новый HTTPСоединение(УРЛ.Host, УРЛ.Port, "", "", 60, 120, УРЛ.Secure);',
        )

    # T3: remove Пауза() call, remove procedure
    if 'Пауза(1000); // T3' not in text:
        text = text.replace(
            '\t\t\tПауза(1000); // 1 секунда\n',
            '\t\t\t// T3: убрали Пауза() — полагаемся на сетевую задержку HTTP-запросов.\n',
        )
        text = re.sub(
            r'// Выполняет паузу на указанное количество миллисекунд\nПроцедура Пауза\(Миллисекунды\).*?КонецПроцедуры\n',
            '// Процедура Пауза удалена (T3): Таймер недоступен в серверном контексте.\n',
            text,
            flags=re.DOTALL,
        )

    # T7: ОбновитьСтатус — write error into Ошибка field (not РезюмеИзменений)
    if '// T7: пишем Ошибка в отдельный реквизит' not in text:
        text = text.replace(
            '\tЗапись.СтатусОбработки = Статус;\n\tЕсли Не ПустаяСтрока(Ошибка) Тогда\n\t\tЗапись.РезюмеИзменений = "ERROR: " + Ошибка;\n\tКонецЕсли;\n\n\tНаборЗаписей.Записать();',
            '\tЗапись.СтатусОбработки = Статус;\n'
            '\t// T7: пишем Ошибка в отдельный реквизит (не засоряем РезюмеИзменений).\n'
            '\tЗапись.Ошибка = Ошибка;\n\n\tНаборЗаписей.Записать();',
        )

    # T7: ПолучитьРезюмеДляЗадачи — для ERROR возвращать текст из поля Ошибка
    if '// T7: для ERROR возвращаем текст из реквизита Ошибка' not in text:
        text = text.replace(
            '\t\tИначеЕсли ТекущийСтатус = "ERROR" Тогда\n\t\t\tРезультат.Текст = Запись.РезюмеИзменений;\n\t\t\tРезультат.Статус = "FAILED";',
            '\t\tИначеЕсли ТекущийСтатус = "ERROR" Тогда\n'
            '\t\t\t// T7: для ERROR возвращаем текст из реквизита Ошибка\n'
            '\t\t\tРезультат.Текст = Запись.Ошибка;\n'
            '\t\t\tРезультат.Статус = "FAILED";',
        )

    if text == orig:
        print('Module: no changes')
    else:
        write_text(p, text)
        print('Module ok')


# ---- ObjectModule.bsl — T9 --------------------------------------------

def t_object_module():
    import glob
    files = glob.glob(os.path.join(BASE, 'BusinessProcesses', '*', 'Ext', 'ObjectModule.bsl'))
    if not files:
        raise SystemExit('ObjectModule: not found')
    p = files[0]
    text = read_text(p)
    if '// T9: снимаем привилегированный режим' in text:
        print('T9 already applied')
        return
    text = text.replace(
        '\t\tЕсли ДанныеРезюме.Статус = "READY" И Не ПустаяСтрока(ДанныеРезюме.Текст) Тогда\n',
        '\t\tЕсли ДанныеРезюме.Статус = "READY" И Не ПустаяСтрока(ДанныеРезюме.Текст) Тогда\n',
    )
    # Добавляем снятие привилегированного режима перед Возврат в конце метода
    text = text.replace(
        '\t\tКонецЕсли;\n\n\tВозврат Результат;\n\nКонецФункции\n\n#КонецОбласти',
        '\t\tКонецЕсли;\n\n\t// T9: снимаем привилегированный режим — не оставляем на весь метод\n\tУстановитьПривилегированныйРежим(Ложь);\n\n\tВозврат Результат;\n\nКонецФункции\n\n#КонецОбласти',
        1,
    )
    write_text(p, text)
    print('T9 ok')


# ---- main -------------------------------------------------------------

def main():
    t1_configuration()
    t2_event_source()
    t7_register_error_field()
    t10_schedule()
    t_module()
    t_object_module()
    print('All tasks done')


if __name__ == '__main__':
    import io
    sys.exit(main())
