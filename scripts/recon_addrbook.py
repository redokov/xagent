#!/usr/bin/env python3
"""Headless recon of dev_neirodoc_x via V83 COMConnector.

Reads catalog data needed to author the UI E2E feature:
- Справочник.АдреснаяКнига rows (ПредставлениеОбъекта, ТипДанныхОбъекта, Объект)
- Справочник.Пользователи / Справочник.Сотрудники presentations

Output: UTF-8 text file given as argv[1] (default tests/logs/_recon_addrbook.txt).
"""
import sys

import pythoncom
import win32com.client

OUT = sys.argv[1] if len(sys.argv) > 1 else "tests/logs/_recon_addrbook.txt"

CONN = 'Srvr="localhost";Ref="dev_neirodoc_x";Usr="Администратор";Pwd=""'

QUERIES = [
    (
        "Пользователи",
        ["Ссылка"],
        "ВЫБРАТЬ ПЕРВЫЕ 5 Пользователи.Ссылка КАК Ссылка ИЗ Справочник.Пользователи КАК Пользователи "
        "ГДЕ НЕ Пользователи.ПометкаУдаления",
    ),
    (
        "Сотрудники",
        ["Ссылка"],
        "ВЫБРАТЬ ПЕРВЫЕ 5 Сотрудники.Ссылка КАК Ссылка ИЗ Справочник.Сотрудники КАК Сотрудники "
        "ГДЕ НЕ Сотрудники.ПометкаУдаления",
    ),
    (
        "АдреснаяКнига-Сотрудники-поиск",
        ["ПредставлениеОбъекта", "ТипДанныхОбъекта", "Объект"],
        "ВЫБРАТЬ "
        "АдреснаяКнига.ПредставлениеОбъекта КАК ПредставлениеОбъекта, "
        "АдреснаяКнига.ТипДанныхОбъекта КАК ТипДанныхОбъекта, "
        "АдреснаяКнига.Объект КАК Объект "
        "ИЗ Справочник.АдреснаяКнига КАК АдреснаяКнига "
        "ГДЕ НЕ АдреснаяКнига.ПометкаУдаления "
        "И (АдреснаяКнига.ПредставлениеОбъекта ПОДОБНО \"Яковлев%\" "
        "   ИЛИ АдреснаяКнига.ПредставлениеОбъекта ПОДОБНО \"Федоров%\" "
        "   ИЛИ АдреснаяКнига.ПредставлениеОбъекта ПОДОБНО \"%Яковлев%\" "
        "   ИЛИ АдреснаяКнига.ПредставлениеОбъекта ПОДОБНО \"%Федоров%\") ",
    ),
]


def to_str(conn, v):
    s = str(v)
    if s.startswith("<COMObject"):
        try:
            return str(conn.String(v))
        except Exception:
            return s
    return s


def main():
    pythoncom.CoInitialize()
    conn = win32com.client.Dispatch("V85.COMConnector").Connect(CONN)
    lines = []
    for title, cols, qtext in QUERIES:
        lines.append(f"=== {title} ===")
        try:
            q = conn.NewObject("Запрос")
            q.Text = qtext
            sel = q.Execute().Choose()
            while sel.Next():
                row = [to_str(conn, getattr(sel, c)) for c in cols]
                lines.append(" | ".join(row))
        except Exception as e:
            lines.append(f"ERROR in {title}: {e!r}")
        lines.append("")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("RECON_OK ->", OUT)


if __name__ == "__main__":
    main()
