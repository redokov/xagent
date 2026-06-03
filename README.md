# xAgent (Agent Forge)

Гибридный агент для генерации артефактов (MD, PlantUML, Gherkin, Python, 1С) через локальные (Qwen3-8B) и облачные (Bothub, OpenRouter) LLM.

## Возможности
- Локальный инференс на llama.cpp (Qwen3-8B Q5_K_M)
- Облачные модели: Bothub (gpt-4.1-mini, gpt-4.1, claude-sonnet-4), OpenRouter (gemini-2.5-flash-lite)
- Маршрутизация по типу артефакта и сложности
- Retry, circuit breaker, бюджет (в разработке)

## 🔧 Валидаторы артефактов

Агент автоматически проверяет сгенерированный код с помощью внешних инструментов.  
Для работы валидации необходимо установить:

- **Python** – `pip install ruff` (должен быть в PATH)
- **PlantUML** – `default-jre-headless` + `plantuml.jar` (путь в `config.yaml`)
- **Gherkin** – `npm install -g gherkin-lint`

Все пути и команды настраиваются в секции `tools` конфигурационного файла `config.yaml`.  
Если инструмент отсутствует, валидация пропускается с предупреждением.

## 🧠 Агентность и автоисправление

xAgent не просто генерирует код — он автоматически проверяет его и исправляет ошибки.  
Для артефактов Python, PlantUML и Gherkin запускаются соответствующие линтеры/валидаторы.  
Если проверка не проходит, агент отправляет модели сообщение с описанием ошибки и просит исправить.  
Процесс повторяется до успешной валидации или до исчерпания попыток.  
При необходимости (если локальная модель исчерпала лимит попыток) агент эскалирует задачу в облачную модель.

**Настройка инструментов** — все пути и параметры задаются в `config.yaml` (секция `tools`).

## 🧭 Маршрутизация и управление моделями

Все решения о выборе модели принимаются на основе конфигурации `config.yaml`.  
В коде **нет жёстко заданных названий моделей или провайдеров**.

- **Автоматическая маршрутизация:** тип артефакта (`artifact_type`) и сложность запроса определяют роль (например, `local.general`, `cloud.cheap`, `cloud.code`). Роли настраиваются в секции `roles` и связываются с конкретными моделями в секции `models`.
- **Принудительное облако (`force_cloud`):** если в запросе передан флаг `force_cloud: true`, агент использует модель, указанную для роли `cloud.cheap` (по умолчанию). Это поведение можно изменить через параметр `force_cloud_role` в `config.yaml` (секция `routing`).
- **Эскалация:** при исчерпании локальных попыток агент автоматически переключается на роль `cloud.cheap`. Логика целиком управляется значениями в `routing.max_local_repair_attempts` и настройками ролей.

Таким образом, чтобы перейти на другую облачную модель, достаточно изменить одну строку в `config.yaml`, не трогая исходный код.

## Установка на сервер (Debian 12)
```bash
cd /srv
git clone git@github.com:redokov/xagent.git agent
cd agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # заполните ключи API
sudo cp deploy/systemd/*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now llama-server agent-server
```

Использование
Отправка задачи с клиента (ноутбук):

```bash
curl -X POST http://<IP десктопа>:8000/task \
  -H "Content-Type: application/json" \
  -d '{"artifact_type":"1c", "prompt":"Выгрузка справочника Номенклатура"}'
```
Типы артефактов: md, puml, feature, py, 1c.

Архитектура
См. docs/architecture.md

Деплой
Для обновления кода на сервере:

```bash
cd /srv/agent
git pull
sudo systemctl restart agent-server
```

