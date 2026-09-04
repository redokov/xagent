
# Задача 3: Регист сведений — Resource Ошибка

## Что сделать
Проверить, что `<Resource>Ошибка</Resource>` и `<Attribute>ПопытокОбработки</Attribute>` существуют в
`src/cfe/neurodoc-summary/InformationRegisters/Нейро�Резюме�Согласования.xml`.

## Точные правки
Правка C-7/T7 уже применена. Если отсутствует — шаблон `<Resource>` из `docs/1c-meta-rules.md#resource-string`,
`<Type>` — string (StringQualifiers: Length 0, AllowedLength Variable).

## Чем делать
`python3 scripts/apply_bsl_edits.py`. НЕ править через edit/write tool.

## Проверка
`python3 scripts/pre_load_validate.py` — exit 0

## Что вернуть
- список изменённых файлов
- результат проверки
