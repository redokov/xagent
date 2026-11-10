# -*- coding: utf-8 -*-
import hashlib, io, re
MOD = 'src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер/Ext/Module.bsl'
DI = 'src/cfe/neurodoc-summary/ConfigDumpInfo.xml'
sha = hashlib.sha1(open(MOD, 'rb').read()).hexdigest()
text = io.open(DI, 'r', encoding='utf-8').read()
pat = r'(Metadata name="CommonModule\.НейроРезюмеСервер\.Module"[^/]*?configVersion=")[0-9a-f]{40}'
new = re.sub(pat, lambda m: m.group(1) + sha, text, count=1)
assert new != text or sha in text
io.open(DI, 'w', encoding='utf-8').write(new)
print('DUMPINFO_PATCHED', sha)
