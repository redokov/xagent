# Тестовые данные для neurodoc-summary

## Структура

```
tests/
├── data/                   # Тестовые документы
│   ├── contract_v1.md      # Договор v1 (.md) — с PII
│   ├── contract_v2.md      # Договор v2 (.md) — с изменениями + PII
│   ├── contract_v1.docx    # Договор v1 (.docx)
│   ├── contract_v2.docx    # Договор v2 (.docx)
│   ├── simple_v1.md        # Простой документ v1 (.md) — email, телефон
│   ├── simple_v2.md        # Простой документ v2 (.md) — изменения + PII
│   ├── no_pii.md           # Документ без PII
│   ├── no_pii.docx         # Документ без PII (.docx)
│   ├── empty.md            # Пустой документ
│   ├── large_v1.docx       # Большой документ v1 (~50 разделов)
│   └── large_v2.docx       # Большой документ v2
├── gen_docx.py             # Генератор .docx файлов
└── README.md               # Этот файл
```

## Генерация .docx

```bash
# Использует python-docx из venv neuronir
/c/MyProjects/neurodoc/.venv/Scripts/python tests/gen_docx.py
```

## Быстрая проверка neuronir на тестовых данных

```bash
# Очистка .md
curl -X POST -F "file=@tests/data/contract_v1.md" http://127.0.0.1:8004/api/v1/documents/

# Очистка .docx
curl -X POST -F "file=@tests/data/contract_v1.docx" http://127.0.0.1:8004/api/v1/documents/
```
