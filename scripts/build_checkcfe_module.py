# -*- coding: utf-8 -*-
"""Build Form Module.bsl for the CheckCFE EPF (W2b).

Model: scripts/build_form_module.py - Cyrillic literals are typed inline
(the write tool is reliable, verified via byte checks). The 5 constant
names are NEVER typed: they are inserted programmatically from
build_cyrillic.build_constants() (which self-verifies each name).

Byte-verify references (independent of the inline literals):
  (a) code-point-derived strings for the critical unique fragments
      (&НаКлиенте, ЗавершитьРаботуСистемы(Ложь), Символы.ПС, КонецПроцедуры)
  (b) the known-good W2a module bytes (build/epf/CheckConstants/**/Module.bsl)
      for every fragment the old module already contains.

R6 (main rule): the module MUST end with ЗавершитьРаботуСистемы(Ложь);
inside ПриОткрытии - exactly 1 occurrence, last line before КонецПроцедуры.
The external run_epf timeout is only a safety net.

Usage (from the project root):
    python3 scripts/build_checkcfe_src.py      # first: create src/epf/CheckCFE/
    python3 scripts/build_checkcfe_module.py
"""

import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from build_cyrillic import build_constants  # noqa: E402

TARGET = glob.glob(
    os.path.join("src", "epf", "CheckCFE", "**", "Module.bsl"), recursive=True
)
assert TARGET, "src/epf/CheckCFE/**/Module.bsl not found - run build_checkcfe_src.py first"
TARGET = TARGET[0]

REF_OLD = glob.glob(
    os.path.join("build", "epf", "CheckConstants", "**", "Module.bsl"), recursive=True
)
assert REF_OLD, "W2a reference module not found: build/epf/CheckConstants/**/Module.bsl"
old_bytes = open(REF_OLD[0], "rb").read()

# --- Inline Cyrillic fragments (verified below against independent refs) ---

NACLIENTE = "&НаКлиенте"
PROC_LINE = "Процедура ПриОткрытии(Отказ)"
KONEC_PROC = "КонецПроцедуры"
KONEC_TSIRKLA = "КонецЦикла;"
KONEC_POPYTOKI = "КонецПопытки;"
POPYTKA = "Попытка"
ISKLYUCHENIE = "Исключение"
DLYA_KAJDOGO = "Для каждого"
NOVY_MASSIV = "Новый Массив"
IMYENA_DOBAVIT = "Имена.Добавить("
REZULTAT = "Результат"
SIMVOLS_PS = "Символы.ПС"
ZAPIS_TEKSTA = "ЗаписьТекста"
ZAPISAT_STROKA = "ЗаписатьСтроку("
KONSTANTY_POL = "Константы[Имя].Получить()"
TEKUSHCHAYA_DATA = "ТекущаяУниверсальнаяДатаВМиллисекундах"
RASHPROSHENIE_KONF = "РасширенияКонфигурации.Получить()"
KRATKOE_PREDST = "КраткоеПредставлениеОшибки(ИнформацияОбОшибке())"
RASH_IMYA = "Расш.Имя"
RASH_VERSIYA = "Расш.Версия"
SEMVERZIYA = ";версия="
ZAPR = "ЗавершитьРаботуСистемы(Ложь)"  # R6 self-close call

# --- (a) Code-point-derived independent references (ASCII-only math) -------
# Cyrillic block is contiguous: 0x410-0x42F uppercase, 0x430-0x44F lowercase.

def cps(*codes):
    return "".join(chr(c) for c in codes)


NACLIENTE_REF = cps(0x26, 0x41D, 0x430, 0x41A, 0x43B, 0x438, 0x435, 0x43D, 0x442, 0x435)
ZAPR_REF = cps(
    0x417, 0x430, 0x432, 0x435, 0x440, 0x448, 0x438, 0x442, 0x44C,  # Завершить
    0x420, 0x430, 0x431, 0x43E, 0x442, 0x443,  # Работу
    0x421, 0x438, 0x441, 0x442, 0x435, 0x43C, 0x44B,  # Системы
    0x28, 0x41B, 0x43E, 0x436, 0x44C, 0x29,  # (Ложь)
)
SIMVOLS_PS_REF = cps(0x421, 0x438, 0x43C, 0x432, 0x43E, 0x43B, 0x44B, 0x2E, 0x41F, 0x421)
KONEC_PROC_REF = cps(
    0x41A, 0x43E, 0x43D, 0x435, 0x446,  # Конец
    0x41F, 0x440, 0x43E, 0x446, 0x435, 0x434, 0x443, 0x440, 0x44B,  # Процедура
)

for name, value, ref in (
    ("NACLIENTE", NACLIENTE, NACLIENTE_REF),
    ("ZAPR", ZAPR, ZAPR_REF),
    ("SIMVOLS_PS", SIMVOLS_PS, SIMVOLS_PS_REF),
    ("KONEC_PROC", KONEC_PROC, KONEC_PROC_REF),
):
    assert value == ref, (
        "mangled literal %s: inline=%r ref=%r"
        % (name, [hex(ord(c)) for c in value], [hex(ord(c)) for c in ref])
    )

# --- (b) Known-good W2a reference: shared fragments must match on disk ------

# NOTE: KONEC_POPYTOKI is intentionally NOT in this list - the W2a probe
# module contains the typo 'КонецПопытка;' (verified on-disk: the official
# keyword is 'КонецПопытки;', 21917 occurrences across 36727 BSL files on
# this machine vs 1 typo in the W2a probe). The new module uses the correct form.
SHARED_WITH_W2A = [
    NACLIENTE,
    PROC_LINE,
    KONEC_PROC,
    KONEC_TSIRKLA,
    POPYTKA,
    ISKLYUCHENIE,
    DLYA_KAJDOGO,
    NOVY_MASSIV,
    IMYENA_DOBAVIT,
    ZAPIS_TEKSTA,
    ZAPISAT_STROKA,
]
for frag in SHARED_WITH_W2A:
    b = frag.encode("utf-8")
    assert b in old_bytes, "W2a reference lost fragment: " + frag

# --- Constant names (programmatic, never typed) ------------------------------

const_names = build_constants()
assert len(const_names) == 5

# --- Build the module text ----------------------------------------------------

RESULT_PATH = "C:/MyProjects/1cDevTry/tests/logs/epf_result.txt"

lines = [
    NACLIENTE,
    PROC_LINE,
    "\t" + REZULTAT + ' = "";',
    "\t" + REZULTAT + ' = ' + REZULTAT + ' + "TS=" + Строка(' + TEKUSHCHAYA_DATA + '()) + ' + SIMVOLS_PS + ";",
    "\t" + POPYTKA,
    "\t\t" + DLYA_KAJDOGO + " Расш Из " + RASHPROSHENIE_KONF + " " + "Цикл",
    "\t\t\t" + REZULTAT + " = " + REZULTAT + " + \"EXT=\" + " + RASH_IMYA + " + \"" + SEMVERZIYA + "\" + " + RASH_VERSIYA + " + " + SIMVOLS_PS + ";",
    "\t\t" + KONEC_TSIRKLA,
    "\t" + ISKLYUCHENIE,
    "\t\t" + REZULTAT + ' = ' + REZULTAT + ' + "EXT_ERROR=" + ' + KRATKOE_PREDST + " + " + SIMVOLS_PS + ";",
    "\t" + KONEC_POPYTOKI,
    "\t" + "Имена = " + NOVY_MASSIV + ";",
]
for cn in const_names:
    lines.append("\t" + IMYENA_DOBAVIT + '"' + cn + '");')
lines += [
    "\t" + DLYA_KAJDOGO + " Имя Из Имена " + "Цикл",
    "\t\t" + POPYTKA,
    "\t\t\t" + REZULTAT + ' = ' + REZULTAT + ' + "CONST=" + Имя + "=" + Строка(' + KONSTANTY_POL + ") + " + SIMVOLS_PS + ";",
    "\t\t" + ISKLYUCHENIE,
    "\t\t\t" + REZULTAT + " = " + REZULTAT + " + \"CONST=\" + Имя + \"=<missing>\" + " + SIMVOLS_PS + ";",
    "\t\t" + KONEC_POPYTOKI,
    "\t" + "КонецЦикла;",
    "\t" + REZULTAT + ' = ' + REZULTAT + ' + "DONE=1" + ' + SIMVOLS_PS + ";",
    "\t" + ZAPIS_TEKSTA + " = Новый " + ZAPIS_TEKSTA + '("' + RESULT_PATH + '");',
    "\t" + ZAPIS_TEKSTA + "." + ZAPISAT_STROKA + REZULTAT + ");",
    "\t" + ZAPIS_TEKSTA + "." + "Закрыть();",
    "\t" + ZAPR + ";",
    KONEC_PROC,
]

body = "\n".join(lines) + "\n"
data = body.encode("utf-8")

# --- Structural checks (R6) ----------------------------------------------------

assert not data.startswith(b"\xef\xbb\xbf"), "BOM present"
assert data.count(ZAPR.encode("utf-8")) == 1, "R6: self-close call must appear exactly once"
assert lines[-1] == KONEC_PROC, "last line must be КонецПроцедуры"
assert lines[-2] == "\t" + ZAPR + ";", (
    "R6: line before КонецПроцедуры must be tab+ЗавершитьРаботуСистемы(Ложь); got %r"
    % lines[-2]
)

# Byte-level: the ";версия=" BSL literal must be fully quoted in the output
seg = b' + "' + SEMVERZIYA.encode("utf-8") + b'" + '
assert data.count(seg) == 1, "EXT-line quoting broken around ;версия="

# Every constant name must land in the text (utf-8, byte-level).
for cn in const_names:
    assert cn.encode("utf-8") in data, "constant name missing: " + repr(cn)

# Write and verify the bytes on disk.
with open(TARGET, "wb") as f:
    f.write(data)
on_disk = open(TARGET, "rb").read()
assert on_disk == data
assert on_disk.count(ZAPR.encode("utf-8")) == 1
print("written: " + TARGET + " (%d bytes)" % len(data))
