# Agent Forge

Гибридная агентская система для генерации артефактов (MD-документы, PlantUML, Gherkin, Python, 1С) через локальные и облачные LLM.

## Быстрый старт
1. Скопируйте `.env.example` в `.env` и заполните ключи API.
2. Установите зависимости: `pip install -r requirements.txt`.
3. Настройте systemd-сервисы (см. `systemd/`).
4. Отправьте запрос: `curl -X POST http://localhost:8000/task -H "Content-Type: application/json" -d '{"artifact_type":"1c","prompt":"..."}'`

## Архитектура
См. `docs/architecture.md`.
