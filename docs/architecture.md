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

### Правила маршрутизации

- `classify()` определяет `ArtifactType` и `Complexity`.
- `resolve_model()` сопоставляет их с ролью через `routing.rules` и `routing.always_cloud_for`.
- Роль преобразуется в конкретную модель через `roles.<категория>.<уровень>`.
- При `force_cloud: true` используется роль `cloud.cheap` (переопределяется через `routing.force_cloud_role`).

Все идентификаторы моделей и провайдеров хранятся только в `config.yaml`. Код не содержит строк вроде `"bothub/gpt-4.1-mini"`.

## Конфигурация

- config.yaml – провайдеры, модели, роли, правила, retry, circuit breaker.
- .env – ключи API.
