# Task 27 — Мок: режим MOCK_LLM_REQUIRE_AUTH (D-6)

Фаза 3 плана. Дизайн — читать ТОЛЬКО D-6.

## Файл

`tests/mock_llm_server.py` (ASCII + utf-8 строки, править обычным edit — Python, не BSL).

## Правки

1. После строки `FAIL_MODE = os.environ.get("MOCK_LLM_FAIL", "") == "1"` добавить:

```python
# MOCK_LLM_REQUIRE_AUTH=1 — требовать заголовок "Authorization: Bearer ..." на POST:
# без него отвечать HTTP 401 (тест неверного/пустого ключа).
REQUIRE_AUTH = os.environ.get("MOCK_LLM_REQUIRE_AUTH", "") == "1"
```

2. В `do_POST` — В САМОМ НАЧАЛЕ (до чтения length/тела) вставить:

```python
        if REQUIRE_AUTH and not self.headers.get("Authorization", "").startswith("Bearer "):
            body = json.dumps(
                {"error": {"message": "mock LLM: missing/invalid bearer token",
                           "type": "invalid_request_error"}}
            ).encode("utf-8")
            self.send_response(401)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True
            return
```

3. Обновить docstring-комментарий у PORT (упомянуть `MOCK_LLM_REQUIRE_AUTH=1`).

Существующие режимы (без переменной, MOCK_LLM_FAIL) НЕ менять — feature-файлы 05/06/07 не должны сломаться.

## Проверка

1. `python -c "import ast; ast.parse(open('tests/mock_llm_server.py', encoding='utf-8').read())"` — exit 0.
2. `grep -n "REQUIRE_AUTH" tests/mock_llm_server.py` — 3+ вхождения.
3. Живой smoke (порт 11498, не 11499/11434): поднять `MOCK_LLM_PORT=11498 MOCK_LLM_REQUIRE_AUTH=1 python tests/mock_llm_server.py` в фоне, затем:
   - `curl -s -o /dev/null -w "%{http_code}" -X POST http://127.0.0.1:11498/v1/chat/completions -d '{}'` → `401`;
   - `curl -s -o /dev/null -w "%{http_code}" -X POST http://127.0.0.1:11498/v1/chat/completions -H "Authorization: Bearer x" -d '{}'` → `200`.
   Убить фоновый процесс после проверки.

## Результат агенту

Exit-коды проверок, оба HTTP-кода из curl, строку grep. Не пересказывать.
