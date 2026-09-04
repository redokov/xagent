# Промпт для запуска полного цикла доработки расширения neurodoc-summary

Скопируй содержимое **секции «ТЕКСТ ПРОМПТА»** в новый сеанс pi (можно вместе с текущей историей, если нужно сохранить контекст).

---

## Контекст до запуска

Проект: `C:/MyProjects/1cDevTry/` — расширение 1С:Документооборот `neurodoc-summary` (AI-резюме изменений в уведомлениях о согласовании). База: `dev_neirodoc_x` (localhost, Администратор, пустой пароль).

Артефакты для чтения в начале:
- `docs/agent-efficiency.md` — анализ прошлой сессии и причины низкой эффективности
- `docs/agent-execution-plan.md` — детальный план фаз и шагов
- `docs/code-review.md` — таблица замечаний C-1..C-6, W-1..W-12
- `docs/1c-meta-rules.md` — шпаргалка по XML метаданным 1С
- `docs/1c-known-modules.md` — имена БСП/ДОО модулей с сигнатурами
- `docs/standards/*.pdf` — скачанные стандарты v8std №498/499/748
- `scripts/apply_bsl_edits.py` — утилита безопасных UTF-8 правок
- `scripts/pre_load_validate.py` — XML-валидация перед загрузкой в БД

Ключевые правила (повторять в каждом ТЗ для агента):
1. Никогда не править BSL/XML через `edit`/`write` с кириллицей — только через `python3 - <<EOF` heredoc или `apply_bsl_edits.py`.
2. Прежде чем угадывать имя метода БСП — посмотри `1c-known-modules.md`.
3. Прежде чем писать XML метаданные — посмотри `1c-meta-rules.md` (там `Digits`, не `Precision`; `BusinessProcessObject`, не `BusinessProcess`).
4. Перед каждой загрузкой расширения — `python3 scripts/pre_load_validate.py`.
5. Не цитировать большие блоки кода в ответах; давать diff или grep-результат.
6. Не перечитывать уже прочитанные файлы; использовать `grep -n` вместо `cat`.

---

## ТЕКСТ ПРОМПТА

```
Ты работаешь в проекте C:/MyProjects/1cDevTry/ — расширение 1С:Документооборот `neurodoc-summary`.
База: dev_neirodoc_x на localhost, пользователь Администратор, пароль пустой.
Платформа 1С: 8.5.4.1683, бинарник в C:\Program Files\1cv8\8.5.4.1683\bin\ibcmd.exe и 1cv8.exe.

Сначала прочитай ОДИН РАЗ эти файлы (в этом порядке):
1. docs/agent-execution-plan.md  — последовательность шагов
2. docs/agent-efficiency.md      — что НЕ делать (уроки прошлой сессии)
3. docs/code-review.md           — карта замечаний C-1..C-6, W-1..W-12
4. docs/1c-meta-rules.md         — точные шаблоны XML 1С
5. docs/1c-known-modules.md      — имена БСП/ДОО модулей с сигнатурами
6. scripts/apply_bsl_edits.py    — как делать UTF-8 правки BSL
7. scripts/pre_load_validate.py  — как валидировать XML перед загрузкой

КЛЮЧЕВЫЕ ПРАВИЛА (нарушение = перезапуск шага):
- Никогда не используй инструмент `edit` или `write` для файлов с кириллическими путями или кириллическим содержимым. Только `python3 - <<EOF` heredoc или `python3 scripts/apply_bsl_edits.py`.
- Не угадывай имена методов БСП/ДОО — бери из `1c-known-modules.md`. Не угадывай формат XML — бери из `1c-meta-rules.md`.
- Не перечитывай файлы целиком повторно. Используй `grep -n` или `awk '/pattern/,/end/'`.
- Перед каждой загрузкой расширения в БД запускай `python3 scripts/pre_load_validate.py` на всех XML.
- Стандарты ИТС уже скачаны в `docs/standards/` — НЕ ходи в chrome на its.1c.ru за ними.

ТВОЯ ЗАДАЧА: выполнить Фазы 0, 1, 2 из `docs/agent-execution-plan.md` последовательно.
Фазы 3 (тесты) и 4 (commit) пока НЕ делать.

ФАЗА 0 — Подготовка артефактов:
- 0.1 docs/standards/ — файлы №498/499/748 уже могут быть там; если их нет, скачай через rlm-tools-bsl или оставь пометку «скачать позже».
- 0.2 docs/1c-meta-rules.md — если не существует, создай по содержимому из `agent-execution-plan.md` секции «Шаблон ТЗ». Ключевые пункты:
  * <Attribute> для числа: `<v8:Digits>10</v8:Digits>`, не `<v8:Precision>`.
  * <EventSubscription><Source>: `<v8:Type>cfg:BusinessProcessObject.Имя</v8:Type>` (для событий объектов).
  * <ScheduledJob> расписание хранится в соседнем `Ext/Schedule.xml`, не встроено.
  * <Resource> и <Attribute> — оба допустимы для регистра сведений; <Dimension> для измерений.
- 0.3 docs/1c-known-modules.md — если не существует, создай. Минимум:
  * ОбработкаОшибок.ПодробноеПредставлениеОшибки(ИнформацияОбОшибке)
  * ОбработкаОшибок.КраткоеПредставлениеОшибки(ИнформацияОбОшибке)
  * ОбщегоНазначения.ЗначенияРеквизитовОбъекта(Ссылка, "Поле1,Поле2")
  * РаботаСФайламиВызовСервера.ПолучитьДвоичныеДанныеФайла(ФайлСсылка)
  * HTTPСоединение(Server, Port, User, Password, Таймаут, ТаймаутДляОбработки, Secure)
- 0.4 scripts/apply_bsl_edits.py — если не существует, создай по мотивам scripts/code_review_fixes.py: принимает JSON-список операций {file, find, replace} и применяет UTF-8 замены.
- 0.5 scripts/pre_load_validate.py — если не существует, создай: парсит все XML в src/cfe/neurodoc-summary/, проверяет:
  * В <NumberQualifiers> есть <Digits>, не <Precision>.
  * <EventSubscription><Source> не пустой, если событие объектное.
  * <Configuration><ChildObjects> содержит все константы, на которые есть ссылки в Module.bsl.
  * Каждый <Resource>/<Attribute>/<Dimension> имеет <Name>.
- 0.6 docs/tasks/ — создай файлы task-01..task-08.md по образцу из agent-execution-plan.md секции «Конкретное содержание каждого ТЗ». По одному файлу на агента.

ФАЗА 1 — Правки (запускай через `Agent` tool, subagent_type=general-purpose, последовательно):
- Прочитай каждый docs/tasks/task-NN.md и передай агенту КАК ЕСТЬ (дословно) + ссылку на agent-execution-plan.md + ссылку на 1c-meta-rules.md и 1c-known-modules.md.
- Каждому агенту в промпте укажи:
  * Что НЕЛЬЗЯ править через edit/write с кириллицей.
  * Что нужно использовать scripts/apply_bsl_edits.py или python3 heredoc.
  * Что нужно вернуть только список изменённых файлов + результат проверки.

После КАЖДОГО агента Фазы 1:
- Запусти `python3 scripts/pre_load_validate.py` на всём src/cfe/neurodoc-summary/.
- Если exit != 0 — откати шаг через `git checkout -- <файл>` и перезапусти агента с указанием ошибки.

ФАЗА 2 — Валидация + загрузка:
- 2.1 Запусти cfe-validate (через skill `cfe-validate`) и bsl-linter если доступен.
- 2.2 Загрузи расширение:
  powershell.exe -NoProfile -File "C:/Users/r.edokov/.pi/agent/skills/db-load-xml/scripts/db-load-xml.ps1" -V8Path "C:\Program Files\1cv8\8.5.4.1683\bin" -InfoBaseServer "localhost" -InfoBaseRef "dev_neirodoc_x" -UserName "Администратор" -Password "" -ConfigDir "C:\MyProjects\1cDevTry\src\cfe\neurodoc-summary" -Mode Full -Extension "НейроРезюмеСогласования" -UpdateDB
- Если ошибка XDTO `Precision` — НЕ ЧИНИ. Верни полный лог ведущему агенту и остановись (это баг в шаблоне 1c-meta-rules.md).

ОСТАНОВИСЬ после Фазы 2. Фазы 3 (тесты) и 4 (commit) делать в следующей сессии — там нужен другой контекст.

ЧТО ВЕРНУТЬ В КОНЦЕ:
- Краткий отчёт: какие файлы изменены, результат pre_load_validate.py, результат db-load-xml (успех или полный лог ошибки).
- Список ТЗ, по которым агенты провалились (если есть).
- Список gotchas, с которыми столкнулся (например: «apply_bsl_edits.py не сработал на таком-то паттерне — нужно вот так»).
- НЕ пересказывай содержимое изменённых файлов — только diff через `git diff --stat`.
```

---

## Что делать с этим промптом

1. Открой новую сессию pi.
2. Скопируй содержимое секции «ТЕКСТ ПРОМПТА» в первое сообщение агенту.
3. Если хочешь сохранить часть контекста — приложи `docs/code-review.md` к сообщению.
4. Запусти сессию. Агент должен следовать плану из `docs/agent-execution-plan.md`.

## Что НЕ нужно делать

- Не включай полный `agent-execution-plan.md` в промпт — он большой. Агент прочитает его сам.
- Не дублируй содержимое `1c-meta-rules.md` и `1c-known-modules.md` в промпт — они в репозитории.
- Не копируй `docs/code-review.md` целиком — он уже есть в репозитории.

## Ожидаемый результат сессии

Если всё идёт по плану:
1. Файлы артефактов созданы или проверены.
2. 6 файлов агентских ТЗ в `docs/tasks/`.
3. 6 правок в исходниках CFE (каждая проверена `pre_load_validate.py`).
4. Расширение загружено в `dev_neirodoc_x` без ошибок XDTO.

Если что-то пошло не так — агент вернёт список провалившихся шагов и полные логи. Не пытайся починить в той же сессии — лучше обновить `1c-meta-rules.md` или `1c-known-modules.md` на основе отчёта и перезапустить.

## Следующая сессия (после успешной загрузки)

Когда расширение загружено, в новой сессии используй этот же промпт, но замени финальную инструкцию на:

```
ТВОЯ ЗАДАЧА: выполнить Фазы 3 и 4 из `docs/agent-execution-plan.md`.
- Фаза 3.1 — прочитай skill vanessa-author целиком, напиши tests/features/01-basic-docx.feature.
- Фаза 3.2 — подними mock_llm_server.py (он уже есть в tests/), прогони feature через vrunner.
- Фаза 3.3 — тиражируй шаблон на 5 кейсов из docs/test-plan.md.
- Фаза 4 — git commit с осмысленным сообщением.

Перед Фазой 3 прочитай skill `vanessa-automation` (SKILL.md) — там есть готовые шаги и структура.
Используй `Agent` tool с subagent_type=vanessa-author для 3.1 и 3.3.
```

## Если нужна частичная перезагрузка (что-то сломалось)

В новой сессии:

```
В проекте C:/MyProjects/1cDevTry/ расширение CFE загружено, но сломалось вот это:
<описание проблемы или текст ошибки>

Твоя задача:
1. Прочитай docs/agent-execution-plan.md (только секцию про соответствующую фазу).
2. Прочитай docs/1c-meta-rules.md и docs/1c-known-modules.md.
3. Найди нужный файл в src/cfe/neurodoc-summary/.
4. Примени минимальную правку через apply_bsl_edits.py или python3 heredoc.
5. Запусти python3 scripts/pre_load_validate.py.
6. Перезагрузи расширение через db-load-xml.ps1.
7. Верни: diff изменённого файла + результат pre_load_validate + результат загрузки.

Не делай ничего сверх этого.
```
