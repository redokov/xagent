# Задача 02: Реализация — CommonForm «НейроРезюмеНастройки»

## Что сделать
Создать общую форму настроек со всеми 5 константами, тремя вкладками,
чтением при открытии и записью по команде «Сохранить»; внести её в метаданные.

## Вкладки
1. «Сервис нейронир»: НейроРезюмеNeuronirURL
2. «Суммаризация OpenAI»: НейроРезюмеOpenAIURL, НейроРезюмеOpenAIKey, НейроРезюмеOpenAIModel
3. «Промпт»: НейроРезюмеPromptTemplate (многострочное поле)

## Файлы
- Создать: `src/cfe/neurodoc-summary/CommonForms/НейроРезюмеНастройки/Form.xml`
- Создать: `src/cfe/neurodoc-summary/CommonForms/НейроРезюмеНастройки/Ext/Form/Module.bsl`
- Править: `Configuration.xml` (CommonForms в ChildObjects)
- Править: `ConfigDumpInfo.xml` (записи формы)
- Править: `Subsystems/НейроРезюмеСогласования.xml` (Content)
- Править: `Roles/НейроРезюмеСогласования_ОсновнаяРоль/Ext/Rights.xml`

## Правила
- Модуль формы — ТОЛЬКО через `scripts/build_form_module.py` / `scripts/build_cyrillic.py`.
  Inline-кириллица в bash/PowerShell запрещена.
- Form.xml по шаблону скила form-compile / docs/1c-meta-rules.md.

## Гейты (по порядку)
1. `python scripts/pre_load_validate.py`
2. MCP `bsl-ls` → `bsl_analyze` по каталогу формы (0 файлов = НЕ выполнено)
3. form-validate

## Что вернуть
- список созданных/изменённых файлов
- результат каждого гейта одной строкой
