
# Задача 1: Configuration.xml — константы в составе

## Что сделать
Проверить, что все 5 константы включены в `<ChildObjects>` состава расширения.

## Файл
`src/cfe/neurodoc-summary/Configuration.xml`

## Точные правки
Правка C-1 уже применена (Нейро�РезюмеNeuronirURL, OpenAIURL, OpenAIModel, OpenAIKey, PromptTemplate).
Если какая-то отсутствует — вставить `<Constant>Имя</Constant>` перед `<Constant>Нейро�РезюмеOpenAIURL</Constant>`.

## Чем делать
`python3 scripts/apply_bsl_edits.py` (UTF-8). НЕ править через edit/write tool.

## Проверка
`python3 scripts/pre_load_validate.py` — exit 0

## Что вернуть
- список изменённых файлов
- результат проверки
