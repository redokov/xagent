# Задача 9: Первый E2E feature-файл Vanessa

## Что сделать
Написать `tests/features/01-basic-docx.feature` — программный ( серверный) Vanessa-сценарий «согласование с .docx → резюме → уведомление» (test-plan.md §4.1, E2E-01).

## PRE-FLIGHT (ОБЯЗАТЕЛЬНО В НАЧАЛЕ)

```bash
powershell.exe -NoProfile -File scripts/check_headless.ps1
```

Если exit 0 (INTERACTIVE) → proceed. Если exit 1 (HEADLESS) → СТОП, переключись на xUnitFor1C / spec-only (см. `1c-headless-capability`).

## Файл
`tests/features/01-basic-docx.feature` ( создать; при необходимости `tests/features/01-basic-docx_steps.bsl`)

## Точные правки
- Прочитать skill `vanessa-automation` целиком.
- Гибридный подход (рекомендация из skill):
  1. Программная подготовка: создать БП.Согласование + исполнители программно через `Когда я выполняю код встроенного языка на сервере` (каждая строка `|...|`).
  2. Прикрепить файл `tests/data/contract_v1.docx` через API Мультипредметность + `Работа�СФайлами.ДобавитьФайл` (НЕ через `СтрПредмет.ИмяПредмета = "..."`).
  3. Проверка результата: запрос к регистр `Нейро�Резюме�Согласования` — статус `COMPLETED`, `Резюме�Изменений` содержит осмысленный текст.
- Сценарий: согласование → постановка в очередь (`QUEUED`) → COMPLETED → резюме в уведомлении.
- Форма VAParams.json и runner — см. skill §VAParams.json и §Hybrid approach.
- **Cyrillic: писать inline в `.feature` (write tool надёжен), но verify bytes через `python3 scripts/diagnose.py` если что-то выглядит не так.**

## Проверка
```bash
python3 scripts/diagnose.py tests/features/01-basic-docx.feature
```

Должно быть: 0 replacement chars, непустой size.

## Что вернуть
- список созданных файлов
- количество сценарий ( позитив/ негатив)
- команда запуска через `tests/run_vanessa.cmd`
