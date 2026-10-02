# -*- coding: utf-8 -*-
# Task 26: build ops.json for apply_bsl_edits.py with byte-wise find verification.
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORM_XML = 'src/cfe/neurodoc-summary/CommonForms/НейроРезюмеНастройки/Ext/Form.xml'
MODULE_BSL = 'src/cfe/neurodoc-summary/CommonForms/НейроРезюмеНастройки/Ext/Form/Module.bsl'

T = '\t'

find1 = (
    T * 8 + '<InputField name="OpenAIModelInput" id="18">\n'
    + T * 9 + '<DataPath>OpenAIModel</DataPath>\n'
    + T * 9 + '<Title>\n'
    + T * 10 + '<v8:item>\n'
    + T * 11 + '<v8:lang>ru</v8:lang>\n'
    + T * 11 + '<v8:content>Модель OpenAI</v8:content>\n'
    + T * 10 + '</v8:item>\n'
    + T * 9 + '</Title>\n'
    + T * 9 + '<Width>30</Width>\n'
    + T * 9 + '<AutoMaxWidth>false</AutoMaxWidth>\n'
    + T * 9 + '<ContextMenu name="OpenAIModelInputContextMenu" id="19"/>\n'
    + T * 9 + '<ExtendedTooltip name="OpenAIModelInputExtendedTooltip" id="20"/>\n'
    + T * 8 + '</InputField>'
)

replace1 = (
    T * 8 + '<UsualGroup name="GroupOpenAICheck" id="28">\n'
    + T * 9 + '<Group>Horizontal</Group>\n'
    + T * 9 + '<Representation>None</Representation>\n'
    + T * 9 + '<ShowTitle>false</ShowTitle>\n'
    + T * 9 + '<ExtendedTooltip name="GroupOpenAICheckExtendedTooltip" id="31"/>\n'
    + T * 9 + '<ChildItems>\n'
    + T * 10 + '<InputField name="OpenAIModelInput" id="18">\n'
    + T * 11 + '<DataPath>OpenAIModel</DataPath>\n'
    + T * 11 + '<Title>\n'
    + T * 12 + '<v8:item>\n'
    + T * 13 + '<v8:lang>ru</v8:lang>\n'
    + T * 13 + '<v8:content>Модель OpenAI</v8:content>\n'
    + T * 12 + '</v8:item>\n'
    + T * 11 + '</Title>\n'
    + T * 11 + '<Width>30</Width>\n'
    + T * 11 + '<AutoMaxWidth>false</AutoMaxWidth>\n'
    + T * 11 + '<ContextMenu name="OpenAIModelInputContextMenu" id="19"/>\n'
    + T * 11 + '<ExtendedTooltip name="OpenAIModelInputExtendedTooltip" id="20"/>\n'
    + T * 10 + '</InputField>\n'
    + T * 10 + '<Button name="CheckConnectionButton" id="29">\n'
    + T * 11 + '<Type>UsualButton</Type>\n'
    + T * 11 + '<CommandName>Form.Command.ПроверитьПодключение</CommandName>\n'
    + T * 11 + '<Title>\n'
    + T * 12 + '<v8:item>\n'
    + T * 13 + '<v8:lang>ru</v8:lang>\n'
    + T * 13 + '<v8:content>Проверить подключение</v8:content>\n'
    + T * 12 + '</v8:item>\n'
    + T * 11 + '</Title>\n'
    + T * 11 + '<ExtendedTooltip name="CheckConnectionButtonExtendedTooltip" id="32"/>\n'
    + T * 10 + '</Button>\n'
    + T * 9 + '</ChildItems>\n'
    + T * 8 + '</UsualGroup>\n'
    + T * 8 + '<Decoration name="ConnectionIndicator" id="30">\n'
    + T * 9 + '<Type>Decoration</Type>\n'
    + T * 9 + '<Kind>Label</Kind>\n'
    + T * 9 + '<Title>\n'
    + T * 10 + '<v8:item>\n'
    + T * 11 + '<v8:lang>ru</v8:lang>\n'
    + T * 11 + '<v8:content></v8:content>\n'
    + T * 10 + '</v8:item>\n'
    + T * 9 + '</Title>\n'
    + T * 9 + '<ExtendedTooltip name="ConnectionIndicatorExtendedTooltip" id="33"/>\n'
    + T * 8 + '</Decoration>'
)

find2 = '</Commands>'

replace2 = (
    T + '<Command name="ПроверитьПодключение" id="2">\n'
    + T * 2 + '<Title>\n'
    + T * 3 + '<v8:item>\n'
    + T * 4 + '<v8:lang>ru</v8:lang>\n'
    + T * 4 + '<v8:content>Проверить подключение</v8:content>\n'
    + T * 3 + '</v8:item>\n'
    + T * 2 + '</Title>\n'
    + T * 2 + '<Action>ПроверитьПодключение</Action>\n'
    + T + '</Command>\n'
    + '</Commands>'
)

find3 = (
    T + 'СохранитьНастройкиНаСервере();\n'
    + T + 'Сообщить("Настройки сохранены.")\n'
    + '\n'
    + 'КонецПроцедуры'
)

replace3 = find3 + (
    '\n'
    + '\n&НаКлиенте\n'
    + 'Процедура ПроверитьПодключение(Команда)\n'
    + '\n'
    + T * 1 + '// D-5: блокируем повторное нажатие до завершения вызова.\n'
    + T * 1 + 'Элементы.CheckConnectionButton.Доступность = Ложь;\n'
    + T * 1 + 'Элементы.ConnectionIndicator.Заголовок = "Проверка…";\n'
    + T * 1 + 'Результат = ПроверитьПодключениеНаСервере();\n'
    + T * 1 + 'Элементы.CheckConnectionButton.Доступность = Истина;\n'
    + T * 1 + 'Элементы.ConnectionIndicator.Заголовок = Результат.Сообщение;\n'
    + T * 1 + '// Стилевые цвета ХорошоеСостояниеТекст/ПлохоеСостояниеТекст в конфигурации\n'
    + T * 1 + '// отсутствуют (grep src/cf/StyleItems) — fallback на web-цвета (D-5).\n'
    + T * 1 + 'Элементы.ConnectionIndicator.ЦветТекстаЗаголовка =\n'
    + T * 2 + '?(Результат.Успех, WebЦвета.Зелёный, WebЦвета.Красный);\n'
    + '\n'
    + 'КонецПроцедуры\n'
    + '\n'
    + '&НаСервере\n'
    + 'Функция ПроверитьПодключениеНаСервере()\n'
    + '\n'
    + T * 1 + 'Возврат НейроРезюмеСервер.ПроверитьПодключениеOpenAI(OpenAIURL, OpenAIKey, OpenAIModel);\n'
    + '\n'
    + 'КонецФункции'
)

OPS = [
    {'file': FORM_XML, 'find': find1, 'replace': replace1},
    {'file': FORM_XML, 'find': find2, 'replace': replace2},
    {'file': MODULE_BSL, 'find': find3, 'replace': replace3},
]


def main():
    ok = True
    for op in OPS:
        path = os.path.join(ROOT, op['file'])
        raw = io.open(path, 'rb').read()
        text = raw.decode('utf-8')
        # apply_bsl_edits reads text-mode: \r\n -> \n in memory
        text_univ = text.replace('\r\n', '\n')
        found = op['find'] in text_univ
        print('FIND', 'OK' if found else 'MISSING', op['file'],
              'len=%d' % len(op['find']))
        if not found:
            ok = False
            anchor = op['find'][:30]
            i = text_univ.find(anchor)
            print('  anchor at:', i, repr(text_univ[max(0, i - 20):i + 120]))
    out = os.path.join(ROOT, 'ops.json')
    io.open(out, 'w', encoding='utf-8').write(json.dumps(OPS, ensure_ascii=False, indent=1))
    print('WROTE', out)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
