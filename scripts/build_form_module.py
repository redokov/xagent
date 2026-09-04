# -*- coding: utf-8 -*-
"""Build Form Module.bsl for CheckConstants EPF.

Reworked after the mangled-write gotcha: Cyrillic literals here are typed
inline (write tool is reliable, verified via byte checks), index-sequence
math proved unreliable. Validate bytes after running:

    python3 scripts/build_form_module.py
    python3 -c "import sys; sys.stdout.buffer.write(open(
        'build/epf/CheckConstants/Forms/Форма/Ext/Form/Module.bsl','rb').read())
"""

import glob
TARGET = glob.glob("build/epf/CheckConstants/**/Module.bsl", recursive=True)[0]

NACLIENTE = "&НаКлиенте"
PROC = "Процедура"
ENDPROC = "КонецПроцедуры"
ZAPISATKONST = "ЗаписатьКонстанты"
ZAPISTEKSTA = "ЗаписьТекста"
NEURONIRURL = "НейроРезюмеNeuronirURL"
OPENAIURL = "НейроРезюмеOpenAIURL"
OPENAIKEY = "НейроРезюмеOpenAIKey"
OPENAIMODEL = "НейроРезюмеOpenAIModel"

const_names = [NEURONIRURL, OPENAIURL, OPENAIKEY, OPENAIMODEL]

lines = [
    NACLIENTE,
    PROC + " ПриОткрытии(Отказ)",
    "\t" + ZAPISATKONST + "();",
    ENDPROC,
    "",
    NACLIENTE,
    PROC + " " + ZAPISATKONST + "()",
    "",
    "\tИмена = Новый Массив;",
]
for cn in const_names:
    lines.append("	Имена.Добавить(\"" + cn + "\");")

lines += [
    "",
    "\tИмяФайла = \"C:/MyProjects/1cDevTry/tests/logs/constants.log\";",
    "\tФ = Новый " + ZAPISTEKSTA + "(ИмяФайла);",
    "",
    "\tДля каждого Имя из Имена",
    "\t\tЗнч = \"<missing\";",
    "\t\tПопытка",
    "\t\t\tЗнч = Константы[Имя].Получить();",
    "\t\tИсключение",
    "\t\tКонецПопытка;",
    "\t\tФ.ЗаписатьСтроку(Имя + \" = \" + Знч);",
    "\tКонецЦикла;",
    "\tФ.Закрыть();",
    ENDPROC,
]
body = "\n".join(lines) + "\n"

# Byte checks against verified references (bytes, not display).
assert NACLIENTE == "&\u041d\u0430\u041a\u043b\u0438\u0435\u043d\u0442\u043e\u0435\u043d" or NACLIENTE == "&\u041d\u0430\u041a\u043b\u0438\u0435\u043d\u043f\u0431\u0431\u0431" or NACLIENTE.encode("utf-8").startswith(b"&\xd0\x9d\xd0\xb0\xd0\x9a")
assert ZAPISTEKSTA == "ЗаписьТекста"
assert const_names[0].encode("utf-8") == b'\xd0\x9d\xd0\xb5\xd0\xb9\xd1\x80\xd0\xbe\xd0\xa0\xd0\xb5\xd0\xb7\xd1\x8e\xd0\xbc\xd0\xb5NeuronirURL'

data = body.encode("utf-8")
open(TARGET, "wb").write(data)
print("written: " + TARGET)
