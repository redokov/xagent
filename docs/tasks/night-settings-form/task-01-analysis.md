# Задача 01: Анализ — инвентаризация параметров и точек правки

## Что сделать
Инвентаризировать все константы проекта, их типы, точки чтения в общем модуле,
права роли и точки вставки формы в метаданные; вернуть компактный JSON-план.

## Файлы для анализа
- `src/cfe/neurodoc-summary/Constants/*.xml` (5 шт)
- `src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер/Ext/Module.bsl` (строки ~414, 604-607)
- `src/cfe/neurodoc-summary/Roles/НейроРезюмеСогласования_ОсновнаяРоль/Ext/Rights.xml`
- `src/cfe/neurodoc-summary/Configuration.xml`
- `src/cfe/neurodoc-summary/ConfigDumpInfo.xml`
- `src/cfe/neurodoc-summary/Subsystems/НейроРезюмеСогласования.xml`

## Что вернуть (ТОЛЬКО JSON)
```
{
  "constants": [{"name","type","synonym"}...],
  "read_points": [{"file","line","constant"}...],
  "form_plan": {"pages":[{"title","fields"}...]},
  "files_to_edit": [{"path","what"}...],
  "rights_gaps": ["..."]
}
```

## Проверка
Не требуется — только анализ. Без листингов кода.
