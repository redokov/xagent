# -*- coding: utf-8 -*-
"""T005 rework (ORD-11): правильное заимствование ОбзорЗадач через cfe-borrow.

1. Удаляет артефакты T1/T3 (uuid-копия + байтовая копия модуля) — модель
   'uuid как в источнике + полный текст модуля' платформой 8.5.4 отвергается
   («Конфликт внутренних идентификаторов / Уже существует объект»).
2. Чистит записи CommonModule.ОбзорЗадач из ConfigDumpInfo.xml (старый uuid).
3. Запускает cfe-borrow.ps1: объектная оболочка ObjectBelonging=Adopted,
   новый uuid, ExtendedConfigurationObject=c8817a95-…, пустой модуль.
4. Запускает cfe-patch-method.ps1: перехватчик &Вместо ПолучитьОбзорПредметаЗадачи.
"""
import io
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = os.path.join(ROOT, 'src/cfe/neurodoc-summary')
CFG = os.path.join(ROOT, 'src/cf')
BORROW = r'C:/MyProjects/PiPack/skills/1c/cfe-borrow/scripts/cfe-borrow.ps1'
PATCH = r'C:/MyProjects/PiPack/skills/1c/cfe-patch-method/scripts/cfe-patch-method.ps1'

NAME = u'ОбзорЗадач'
METHOD = u'ПолучитьОбзорПредметаЗадачи'

xml = os.path.join(EXT, 'CommonModules', NAME + '.xml')
mod = os.path.join(EXT, 'CommonModules', NAME, 'Ext', 'Module.bsl')

for p in (xml, mod):
    if os.path.exists(p):
        os.remove(p)
        print('removed:', p.encode('unicode_escape').decode('ascii'))
    else:
        print('absent already:', p.encode('unicode_escape').decode('ascii'))

di = os.path.join(EXT, 'ConfigDumpInfo.xml')
t = io.open(di, encoding='utf-8').read()
t2 = re.sub(u'\t*<Metadata name="CommonModule\\.' + NAME + u'[^/]*/>\r?\n', '', t)
io.open(di, 'w', encoding='utf-8', newline='').write(t2)
print('dumpinfo cleaned bytes:', len(t) - len(t2))

def run_ps(script, extra):
    argv = ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
            '-File', script] + extra
    r = subprocess.run(argv, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=600, cwd=ROOT)
    print('--- rc', r.returncode)
    print(r.stdout[-1800:])
    if r.stderr.strip():
        print('STDERR:', r.stderr[-600:])
    return r

r1 = run_ps(BORROW, ['-ExtensionPath', EXT, '-ConfigPath', CFG,
                     '-Object', u'CommonModule.' + NAME])
if r1.returncode != 0:
    raise SystemExit('BORROW FAILED')

r2 = run_ps(PATCH, ['-ExtensionPath', EXT, '-ConfigPath', CFG,
                    '-ModulePath', u'CommonModule.' + NAME,
                    '-MethodName', METHOD, '-InterceptorType', 'Instead'])
if r2.returncode != 0:
    raise SystemExit('PATCH FAILED')

print('=== resulting module ===')
mt = io.open(mod, encoding='utf-8').read()
print(repr(mt[:2000]))
print('=== resulting xml head ===')
xt = io.open(xml, encoding='utf-8').read()
print(xt[:1200])
