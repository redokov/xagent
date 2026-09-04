
# Задача 2: EventSubscription — Source заполнен

## Что сделать
Проверить `<Source>` подписки: `cfg:BusinessProcessObject.Согласование`.

## Файл
`src/cfe/neurodoc-summary/EventSubscriptions/Нейро�Резюме�ПередЗаписьюСогласования.xml`

## Точные правки
Правка C-2 уже применена. Если `<Source>` пустой — шаблон в `docs/1c-meta-rules.md` (EventSubscription Source).

## Чем делать
`python3 scripts/apply_bsl_edits.py`. НЕ править через edit/write tool.

## Проверка
`grep "BusinessProcessObject" <file>` + `python3 scripts/pre_load_validate.py`

## Что вернуть
- список изменённых файлов
- результат проверки
