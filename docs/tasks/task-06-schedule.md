
# Задача 6: Schedule.xml для РЗ

## Что сделать
Проверить `src/cfe/neurodoc-summary/ScheduledJobs/Нейро�Резюме�ОбработкаОчереди/Ext/Schedule.xml` — существует,
`RepeatPeriodInDay="1800"` (30 мин).

## Точные правки
Правка W-12/T10 уже применена. Если отсутствует — шаблон из `docs/1c-meta-rules.md#schedule-xml`.

## Чем делать
`python3 scripts/apply_bsl_edits.py`. НЕ править через edit/write tool.

## Проверка
`python3 -c "import xml.etree.ElementTree as ET; ET.parse('.../Ext/Schedule.xml')"` — parses OK

## Что вернуть
- список изменённых файлов
- результат проверки
