# xAgent (Agent Forge)

Гибридный агент для генерации артефактов (MD-документы, PlantUML-диаграммы, Gherkin-сценарии, Python-код, 1С-обработки) с автоматической валидацией и исправлением ошибок.  
Использует локальные (Qwen3-8B) и облачные (Bothub, OpenRouter) LLM.

## 📦 Возможности

- **Генерация артефактов** по текстовому описанию на естественном языке
- **Автоматическая валидация** через внешние инструменты:
  - Python → `ast` + `ruff`
  - PlantUML → `plantuml.jar`
  - Gherkin → `gherkin-lint`
  - Markdown → проверка на пустоту
- **Автоисправление** – при ошибке валидации агент отправляет модели запрос на исправление (до 3 попыток)
- **Эскалация** – при исчерпании попыток локальной модели происходит переключение на облачную
- **Поддержка нотации eEPC** – для схем процессов в PlantUML используется загружаемый системный промпт
- **Асинхронный режим** – запуск долгих задач в фоне с получением результата по ID
- **Гибкая маршрутизация** – выбор модели по типу артефакта и сложности запроса, полностью управляется через `config.yaml` (без хардкода в коде)
- **Интеграция с VS Code** – готовые задачи (`tasks.json`) для запуска генерации из редактора

## 🚀 Быстрый старт

### 1. Клонирование и установка (на сервере Debian)

```bash
cd /srv
git clone git@github.com:redokov/xagent.git agent
cd agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # заполните ключи API
```
2. Установка валидаторов (опционально, но рекомендуется)
```bash
# Python (ruff)
pip install ruff

# PlantUML (требуется Java)
sudo apt install default-jre-headless
mkdir -p tools
wget -O tools/plantuml.jar https://github.com/plantuml/plantuml/releases/download/v1.2024.8/plantuml-1.2024.8.jar

# Gherkin-lint (требуется Node.js)
sudo apt install nodejs npm
sudo npm install -g gherkin-lint
```
3. Настройка и запуск сервисов
```bash
sudo cp deploy/systemd/*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now llama-server agent-server
```
Проверьте работу: curl http://localhost:8000/health

📡 Использование
Отправка задачи (синхронно)
```bash
curl -X POST http://<IP сервера>:8000/task \
  -H "Content-Type: application/json" \
  -d '{"artifact_type":"py", "prompt":"Функция сортировки списка"}'
```
Асинхронный режим
```bash
# Запуск
curl -X POST http://<IP>:8000/task/async \
  -H "Content-Type: application/json" \
  -d '{"artifact_type":"puml","prompt":"Диаграмма классов"}'

# Получить результат (task_id из ответа)
curl http://<IP>:8000/task/<task_id>
```
Нотация eEPC (схемы процессов)
```bash
curl -X POST http://<IP>:8000/task \
  -H "Content-Type: application/json" \
  -d '{"artifact_type":"puml", "prompt":"Процесс согласования договора", "context":{"style":"eepc"}}'
```
Готовые задачи для VS Code — скопируйте .vscode/tasks.json в свой проект и вызывайте по Ctrl+Shift+B.

⚙️ Конфигурация
Вся логика работы агента задаётся в config.yaml:

providers – локальные и облачные провайдеры

models – параметры моделей

roles – логические роли (local.general, cloud.cheap, cloud.code)

routing – правила выбора роли по типу артефакта и сложности; список типов, всегда идущих в облако; лимиты попыток автоисправления

tools – пути к валидаторам и таймауты

retry, circuit_breaker, budget – отказоустойчивость (частично реализовано)

API-ключи задаются в .env (не попадает в Git).

🧠 Агентный цикл автоисправления
Классификация запроса (тип, сложность)

Маршрутизация на локальную или облачную модель

Вызов LLM и получение ответа

Извлечение чистого кода из markdown-блоков

Валидация с помощью соответствующего инструмента

При ошибке – повторный запрос к модели с описанием ошибки (до max_local_repair_attempts)

При неудаче локальной модели – эскалация в облако

📚 Документация
Архитектура

Roadmap

🤝 Участие в разработке
Проект открыт для доработок. Предложения и pull requests приветствуются.

## 🖥️ Клиент для Windows (VS Code)

Готовые скрипты и задачи для генерации диаграмм из Markdown-описаний находятся в [`client/windows`](client/windows/).  
См. [инструкцию по настройке](client/windows/README.md).
