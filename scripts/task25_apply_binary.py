# -*- coding: utf-8 -*-
"""Binary-safe application of task-25 (LLM check button, D-3) to the server module.

The module file uses CRCRLF line endings (native state from the 1C dump).
io.open() text-mode roundtrip corrupts CRCRLF (universal newlines turns
'\\r\\r\\n' into '\\n\\n'), so ALL edits here are done on raw bytes:
  1. insert Функция ПроверитьПодключениеOpenAI (D-3) before СформироватьРезюме anchor;
  2. replace U+2014 EM DASH -> '-' and U+2192 RIGHTWARDS ARROW -> '->'
     (bsl_analyze InvalidCharacterInFile gate);
  3. put explicit code into the empty catch of РазобратьURL (MissingCodeTryCatchEx).
"""
import io
import sys

MODULE = "src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер/Ext/Module.bsl"
EOL = b"\r\r\n"  # native endings of this file
T = b"\t"
TS = "\t"  # tab as str for concatenating with unicode literals

FUNC_LINES = [
    "// Проверяет подключение к OpenAI-совместимому API лёгким запросом (D-3).",
    "// POST /v1/chat/completions с max_tokens=1 - валидирует URL, ключ и модель",
    "// за один вызов. URL/Ключ/Модель приходят параметрами из реквизитов формы",
    "// (проверка ещё-не-сохранённых значений, см. D-1).",
    "//",
    "// Возвращаемое значение:",
    "//   Структура: Успех - Булево; КодСостояния - Число (0 при сетевой ошибке/пустом URL);",
    "//              Сообщение - Строка; ДлительностьМс - Число.",
    "//",
    "Функция ПроверитьПодключениеOpenAI(URL, Ключ, Модель) Экспорт",
    "",
    "\tРезультат = Новый Структура;",
    "\tРезультат.Вставить(\"Успех\", Ложь);",
    "\tРезультат.Вставить(\"КодСостояния\", 0);",
    "\tРезультат.Вставить(\"Сообщение\", \"\");",
    "\tРезультат.Вставить(\"ДлительностьМс\", 0);",
    "",
    "\tЕсли ПустаяСтрока(URL) Тогда",
    "\t\tРезультат.Сообщение = \"URL OpenAI API не задан\";",
    "\t\tЛог(Результат.Сообщение, \"WARNING\");",
    "\t\tВозврат Результат;",
    "\tКонецЕсли;",
    "",
    "\tНачалоЗамера = ТекущаяУниверсальнаяДатаВМиллисекундах();",
    "",
    "\tПопытка",
    "",
    "\t\tСообщения = Новый Массив;",
    "\t\tСистемное = Новый Структура;",
    "\t\tСистемное.Вставить(\"role\", \"system\");",
    "\t\tСистемное.Вставить(\"content\", \"Проверка подключения.\");",
    "\t\tСообщения.Добавить(Системное);",
    "",
    "\t\tТело = Новый Структура;",
    "\t\tТело.Вставить(\"model\", Модель);",
    "\t\tТело.Вставить(\"messages\", Сообщения);",
    "\t\tТело.Вставить(\"max_tokens\", 1);",
    "",
    "\t\tЗаписьJSON = Новый ЗаписьJSON;",
    "\t\tЗаписьJSON.УстановитьСтроку();",
    "\t\tЗаписатьJSON(ЗаписьJSON, Тело);",
    "\t\tСтрокаJSON = ЗаписьJSON.Закрыть();",
    "",
    "\t\tУРЛ = РазобратьURL(URL);",
    "\t\t// Timeout 15 с (D-3): пользователь ждёт у кнопки, не 120.",
    "\t\tHTTP = Новый HTTPСоединение(УРЛ.Host, УРЛ.Port, \"\", \"\", , 15, УРЛ.Secure);",
    "\t\tHTTPЗапрос = Новый HTTPЗапрос(\"/v1/chat/completions\");",
    "\t\tHTTPЗапрос.Заголовки.Вставить(\"Content-Type\", \"application/json\");",
    "\t\tHTTPЗапрос.Заголовки.Вставить(\"Accept\", \"application/json\");",
    "\t\tЕсли Не ПустаяСтрока(Ключ) Тогда",
    "\t\t\tHTTPЗапрос.Заголовки.Вставить(\"Authorization\", \"Bearer \" + Ключ);",
    "\t\tКонецЕсли;",
    "\t\tHTTPЗапрос.УстановитьТелоИзСтроки(СтрокаJSON);",
    "",
    "\t\tHTTPОтвет = HTTP.ВызватьHTTPМетод(\"POST\", HTTPЗапрос);",
    "\t\tРезультат.КодСостояния = HTTPОтвет.КодСостояния;",
    "",
    "\t\tЕсли HTTPОтвет.КодСостояния = 200 Тогда",
    "\t\t\tРезультат.Успех = Истина;",
    "\t\t\tРезультат.Сообщение = \"Подключение установлено (модель \" + Модель + \")\";",
    "\t\t\tЛог(Результат.Сообщение);",
    "\t\tИначеЕсли HTTPОтвет.КодСостояния = 401 Или HTTPОтвет.КодСостояния = 403 Тогда",
    "\t\t\tРезультат.Сообщение = \"Ключ отклонён сервером (HTTP \" + HTTPОтвет.КодСостояния + \")\";",
    "\t\t\tЛог(Результат.Сообщение, \"ERROR\");",
    "\t\tИначеЕсли HTTPОтвет.КодСостояния = 404 Тогда",
    "\t\t\tРезультат.Сообщение = \"Сервер отвечает, но путь /v1/chat/completions не найден\";",
    "\t\t\tЛог(Результат.Сообщение, \"ERROR\");",
    "\t\tИначе",
    "\t\t\tРезультат.Сообщение = \"Ошибка OpenAI API: HTTP \" + HTTPОтвет.КодСостояния;",
    "\t\t\tЛог(Результат.Сообщение + \" - \" + HTTPОтвет.ПолучитьТелоКакСтроку(), \"ERROR\");",
    "\t\tКонецЕсли;",
    "",
    "\tИсключение",
    "\t\tПодробно = ОбработкаОшибок.ПодробноеПредставлениеОшибки(ИнформацияОбОшибке());",
    "\t\tПодробно = СтрЗаменить(Подробно, Символы.ПС, \" \");",
    "\t\tРезультат.Сообщение = \"Не удалось подключиться: \" + Подробно;",
    "\t\tЛог(Результат.Сообщение, \"ERROR\");",
    "\tКонецПопытки;",
    "",
    "\tРезультат.ДлительностьМс = ТекущаяУниверсальнаяДатаВМиллисекундах() - НачалоЗамера;",
    "",
    "\tВозврат Результат;",
    "",
    "КонецФункции",
    "",
]
FUNC_BLOCK = EOL.join(l.encode("utf-8") for l in FUNC_LINES) + EOL + EOL

ANCHOR = "// Отправляет очищенные тексты в OpenAI-совместимый API для формирования резюме".encode("utf-8")

CATCH_OLD = EOL.join([
    (TS * 2 + "Попытка").encode("utf-8"),
    (TS * 3 + "Результат.Port = Число(СтрокаПорта);").encode("utf-8"),
    (TS * 2 + "Исключение").encode("utf-8"),
    (TS * 3 + "// невалидный порт - оставляем 80/443").encode("utf-8"),
    (TS * 2 + "КонецПопытки;").encode("utf-8"),
])
CATCH_NEW = EOL.join([
    (TS * 2 + "Попытка").encode("utf-8"),
    (TS * 3 + "Результат.Port = Число(СтрокаПорта);").encode("utf-8"),
    (TS * 2 + "Исключение").encode("utf-8"),
    (TS * 3 + "// T4: невалидный порт в URL - явно оставляем порт по умолчанию (80/443).").encode("utf-8"),
    (TS * 3 + "Результат.Port = ?(Результат.Secure, 443, 80);").encode("utf-8"),
    (TS * 2 + "КонецПопытки;").encode("utf-8"),
])


def main():
    data = io.open(MODULE, "rb").read()
    ok = []

    # 1. insert function before anchor
    if "Функция ПроверитьПодключениеOpenAI(".encode("utf-8") in data:
        ok.append("insert already-applied")
    elif ANCHOR in data:
        pos = data.index(ANCHOR)
        data = data[:pos] + FUNC_BLOCK + data[pos:]
        ok.append("insert OK")
    else:
        ok.append("ANCHOR_MISSING")
        print("; ".join(ok)); sys.exit(2)

    # 2. dash/arrow replacements (byte-level, endings untouched)
    n_dash = data.count(b"\xe2\x80\x94")
    n_arrow = data.count(b"\xe2\x86\x92")
    data = data.replace(b"\xe2\x80\x94", b"-").replace(b"\xe2\x86\x92", b"->")
    ok.append("dashes %d, arrows %d" % (n_dash, n_arrow))

    # 3. empty catch fix (em dash inside comment already replaced above)
    if CATCH_OLD in data:
        data = data.replace(CATCH_OLD, CATCH_NEW, 1)
        ok.append("catch OK")
    elif "Результат.Port = ?(Результат.Secure, 443, 80);".encode("utf-8") in data:
        ok.append("catch already-applied")
    else:
        ok.append("CATCH_ANCHOR_MISSING")

    io.open(MODULE, "wb").write(data)
    print("; ".join(ok))
    # final integrity: no CRCRLF corruption, BOM intact
    d = io.open(MODULE, "rb").read()
    assert d[:3] == b"\xef\xbb\xbf", "BOM lost"
    assert d.count(b"\r\r\n") == d.count(b"\n"), "line endings mixed"
    print("lines:", d.count(b"\n"))


if __name__ == "__main__":
    main()
