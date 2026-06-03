# Архитектура Agent Forge

## Общая схема
Ноутбук (Windows) <--HTTP--> Десктоп (Debian 12):
- FastAPI Agent Server (:8000)
  - Роутер (правила маршрутизации)
  - Executor (httpx / LiteLLM)
- llama-server (:8080) – локальный инференс (опционально)
- Облачные провайдеры: Bothub, OpenRouter

## Компоненты
- `app/main.py` – точка входа, обработчик /task, healthcheck.
- `app/router.py` – классификация запроса и выбор модели.
- `app/executor.py` – вызов LLM через httpx (локально) или LiteLLM (облако).

## Маршрутизация
- Тип артефакта + сложность → роль (local.general, cloud.cheap, cloud.code и т.д.).
- Принудительное облако через always_cloud_for: [1c, vanessa].
- Автоэскалация при ошибках (в разработке).

## Конфигурация
- config.yaml – провайдеры, модели, роли, правила, retry, circuit breaker.
- .env – ключи API.
