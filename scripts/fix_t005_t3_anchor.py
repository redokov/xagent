# -*- coding: utf-8 -*-
# T3 repair: rebuild scripts/t005_t3_anchor.json (was corrupt: header line + lost opening quote).
import io, json

MOD = 'src/cfe/neurodoc-summary/CommonModules/ОбзорЗадач/Ext/Module.bsl'
ANCHF = 'scripts/t005_t3_anchor.json'
B = 'scripts/build_task005_t3_ops.py'

raw = open(MOD, 'rb').read()
print('MOD bytes', len(raw), 'CRLF', raw.count(b'\r\n'), 'LF', raw.count(b'\n') - raw.count(b'\r\n'))
rawB = open(B, 'rb').read()
print('B bytes', len(rawB), 'CRLF', rawB.count(b'\r\n'), 'LF', rawB.count(b'\n') - rawB.count(b'\r\n'))

text = io.open(MOD, 'r', encoding='utf-8').read()
i = text.rfind('\nФункция ')
anchor = text[i + 1:] if i >= 0 else text[-300:]
assert text.endswith(anchor), 'not suffix'
assert text.count(anchor) == 1, 'not unique: %d' % text.count(anchor)
json.dump(anchor, io.open(ANCHF, 'w', encoding='utf-8'), ensure_ascii=False)
print('ANCHOR_REBUILT len', len(anchor))
print('anchor head:', ascii(anchor[:40]))
print('anchor tail:', ascii(anchor[-40:]))
print('tail repr:', ascii(text[-60:]))
