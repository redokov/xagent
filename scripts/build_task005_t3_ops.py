# -*- coding: utf-8 -*-
# T3 (спека 005): перехватчик D1 в заимствованном модуле ОбзорЗадач.
import io, json

MODULE = 'src/cfe/neurodoc-summary/CommonModules/ОбзорЗадач/Ext/Module.bsl'
OPS = 'scripts/task005_t3_ops.json'

ANCHOR = json.load(io.open('scripts/t005_t3_anchor.json', encoding='utf-8'))

REGION = '''#Область НейроРезюме_Доработки

// НейроРезюме (спека 005, D1): дополнение обзора предмета задачи резюме изменений.
//
// Параметры:
//  ПредметДокумент - ЛюбаяСсылка - предмет задачи.
//  КешДанных - Структура - Неопределено
//  КодЯзыка - Строка - Неопределено
// 
// Возвращаемое значение:
//  Строка - HTML обзора предмета задачи с блоком резюме изменений.
//
&Вместо("ПолучитьОбзорПредметаЗадачи")
Функция НейроРезюме_ПолучитьОбзорПредметаЗадачи(ПредметДокумент, КешДанных = Неопределено, КодЯзыка = Неопределено)
	
	Результат = ПродолжитьВызов(ПредметДокумент, КешДанных, КодЯзыка);
	
	Резюме = НейроРезюмеСервер.РезюмеДляОбзораПредмета(ПредметДокумент);
	
	Если Не ПустаяСтрока(Резюме) Тогда
		
		Результат = Результат
			+ "<br><p><b>Резюме изменений:</b> " + Резюме + "</p>";
		
	КонецЕсли;
	
	Возврат Результат;
	
КонецФункции

#КонецОбласти'''

assert REGION.count('\t') >= 10, 'TABs lost in transport'
assert REGION.count('&Вместо') == 1 and 'ПродолжитьВызов' in REGION
text = io.open(MODULE, 'r', encoding='utf-8').read()
assert 'НейроРезюме_Доработки' not in text, 'already applied'
assert text.count(ANCHOR) == 1 and text.endswith(ANCHOR), 'anchor broken'
ops = [{'file': MODULE, 'find': ANCHOR, 'replace': ANCHOR + '\n\n' + REGION}]
json.dump(ops, io.open(OPS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OPS_WRITTEN', OPS)
