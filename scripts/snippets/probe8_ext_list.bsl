// probe8: list applied configuration extensions (iterate, no Count())
Найдено = 0;
Для Каждого Расш Из РасширенияКонфигурации Цикл
	Сообщить("PROBE8-EXT: [" + Расш.Имя + "] активно=" + Расш.Активно);
	Найдено = Найдено + 1;
КонецЦикла;
Сообщить("PROBE8-EXT-ITERATED: " + Найдено);
Если Найдено = 0 Тогда
	Сообщить("PROBE8-NO-EXTENSIONS");
КонецЕсли;
