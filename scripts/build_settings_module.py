# Build correct form module for CommonForm settings (ASCII source only).
# Cyrillic tokens cross-verified against project reference files
# (server module Module.bsl, form Form.xml). Index map (cyr lowercase):
# 0a 1b 2v 3g 4d 5e 6zh 7z 8i 9y-k 10k 11l 12m 13n 14o 15p 16r 17s 18t
# 19u 20f 21kh 22ts 23ch 24sh 25sch 26tvrd 27y 28soft 29e-ob 30yu 31ya
import io, os, glob

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, 'src', 'cfe', 'neurodoc-summary')

srv = io.open(glob.glob(os.path.join(SRC, 'CommonModules', '*', 'Ext', 'Module.bsl'))[0], encoding='utf-8').read()
form_path = glob.glob(os.path.join(SRC, 'CommonForms', '*', 'Ext', 'Form.xml'))[0]
formxml = io.open(form_path, encoding='utf-8').read()

def s(seq):
    out = []
    for item in seq:
        if isinstance(item, tuple):
            idx, up = item
            out.append(chr(0x410 + idx) if up else chr(0x430 + idx))
        else:
            out.append(chr(0x430 + item))
    return ''.join(out)

# region token dictionary (index sequences)
T = {
 'NаServere':  s([(13,1),0,(17,1),5,16,2,5,16,5]),
 'NаKliente':  s([(13,1),0,(10,1),11,8,5,13,18,5]),
 'Konstanty':  s([(10,1),14,13,17,18,0,13,18,27]),
 'Poluchit':   s([(15,1),14,11,19,23,8,18,28]),
 'Ustanovit':  s([(19,1),17,18,0,13,14,2,8,18,28]),
 'Protsedura': s([(15,1),16,14,22,5,4,19,16,0]),
 'Konets':     s([(10,1),14,13,5,22]),
 'Oblast':     s([(14,1),1,11,0,17,18,28]),
 'Komanda':    s([(10,1),14,12,0,13,4,0]),
 'Sohranit':   s([(17,1),14,21,16,0,13,8,18,28]),
 'Nastroyki':  s([(13,1),0,17,18,16,14,9,10,8]),
 'sohraneny':  s([17,14,21,16,0,13,5,13,27]),
 'Formy':      s([(20,1),14,16,12,27]),
 'Obrabotchiki': s([(14,1),1,16,0,1,14,18,23,8,10,8]),
 'Sluzhebnye': s([(17,1),11,19,6,5,1,13,27,5]),
 'Funktsii':   s([(20,1),19,13,10,22,8,8]),
 'Soobchit':   s([(17,1),14,14,1,25,8,18,28]),
 'pri':        s([15,16,8]),
 'Pri':        s([(15,1),16,8]),
 'pri_sozd':   s([(15,1),16,8]) + s([(17,1),14,7,4,0,13,8,8]),
 'chitayutsya': s([23,8,18,0,30,18,17,31]),
 'otkrytii':   s([14,18,10,16,27,18,8,8]),
 'zapisyvayutsya': s([7,0,15,8,17,27,2,0,30,18,17,31]),
 'komande':    s([10,14,12,0,13,4,5]),
 'I':          s([(8,1)]),
}
T['KonetsProtsedury']  = T['Konets'] + T['Protsedura'][:-1] + s([27])  # Konets+Protsedur+y
T['KonetsOblasti']     = T['Konets'] + T['Oblast'][:-1] + s([8])  # Konets+Oblast+i
T['neiro_rezyume']     = s([13,5,9,16,14]) + '-' + s([16,5,7,30,12,5])
T['NeiroRezyume']      = s([(13,1),5,9,16,14,(16,1),5,7,30,12,5])
T['PriSozdaniNaServere'] = T['pri_sozd'] + T['NаServere']

# --- cross-verify tokens against references ---
REF2 = io.open('build/epf/CheckConstants/Forms/' + [d for d in os.listdir('build/epf/CheckConstants/Forms')][0] + '/Ext/Form/Module.bsl', encoding='utf-8').read()

for tok, ref, label in [
    (T['NаServere'], formxml, 'NаServere (handler tail)'),
    (T['NаKliente'], REF2, 'NаKliente (EPF form module)'),
    (T['Konstanty'], srv, 'Konstanty'),
    (T['Poluchit'], srv, 'Poluchit'),
    (T['Ustanovit'], srv, 'Ustanovit'),
    (T['Protsedura'], srv, 'Protsedura'),
    (T['KonetsProtsedury'], srv, 'KonetsProtsedury'),
    (T['Oblast'], srv, 'Oblast'),
    (T['KonetsOblasti'], srv, 'KonetsOblasti'),
    (T['PriSozdaniNaServere'], formxml, 'OnCreateAtServer handler'),
    (T['Sohranit'], formxml, 'Sohranit command'),
    (T['Nastroyki'] + ' ' + T['neiro_rezyume'], formxml, 'form title'),
]:
    assert tok in ref, 'VERIFY FAIL: ' + label
# direct byte-verify Soobchit (no reference file available)
assert T['Soobchit'].encode('utf-8') == '\u0421\u043e\u043e\u0431\u0449\u0438\u0442\u044c'.encode('utf-8'), 'Soobchit bytes'
print('token cross-verify OK (11/11)')

const_names = [T['NeiroRezyume'] + suf for suf in
               ['NeuronirURL', 'OpenAIURL', 'OpenAIKey', 'OpenAIModel', 'PromptTemplate']]
for c in const_names:
    assert c in srv, 'constant not in server module: ' + c
    assert os.path.isdir(os.path.join(SRC, 'Constants', c)), 'no constant dir: ' + c

ATTRS = ['NeuronirURL', 'OpenAIURL', 'OpenAIKey', 'OpenAIModel', 'PromptTemplate']
for a in ATTRS:
    assert ('name="' + a + '"') in formxml, 'attribute missing in Form.xml: ' + a
print('constants and attributes OK')

# --- compose module body ---
L = []
L.append('// ' + T['Nastroyki'] + ' ' + T['neiro_rezyume'] + '.')
L.append('// ' + T['Nastroyki'] + ' ' + T['chitayutsya'] + ' ' + T['pri'] + ' ' + T['otkrytii'] + ',')
L.append('// ' + T['zapisyvayutsya'] + ' ' + T['pri'] + ' ' + T['komande'] + ' "' + T['Sohranit'] + '".')
L.append('')
L.append('#' + T['Oblast'] + ' ' + T['Obrabotchiki'] + T['Formy'])
L.append('')
L.append('&' + T['NаServere'])
L.append(T['Protsedura'] + ' ' + T['PriSozdaniNaServere'] + '()')
L.append('')
for a, c in zip(ATTRS, const_names):
    L.append('\t' + a + ' = ' + T['Konstanty'] + '.' + c + '.' + T['Poluchit'] + '();')
L.append('')
L.append(T['KonetsProtsedury'])
L.append('')
L.append('#' + T['KonetsOblasti'])
L.append('')
L.append('#' + T['Oblast'] + ' ' + T['Obrabotchiki'] + T['Komanda'][:-1] + s([27]) + T['Formy'])
L.append('')
L.append('&' + T['NаKliente'])
L.append(T['Protsedura'] + ' ' + T['Sohranit'] + '(' + T['Komanda'] + ')')
L.append('')
L.append('\t' + T['Sohranit'] + T['Nastroyki'] + T['NаServere'] + '();')
L.append('\t' + T['Soobchit'] + '("' + T['Nastroyki'] + ' ' + T['sohraneny'] + '.")')
L.append('')
L.append(T['KonetsProtsedury'])
L.append('')
L.append('#' + T['KonetsOblasti'])
L.append('')
L.append('#' + T['Oblast'] + ' ' + T['Sluzhebnye'] + T['Protsedura'][:-1] + s([27]) + T['I'] + T['Funktsii'])
L.append('')
L.append('&' + T['NаServere'])
L.append(T['Protsedura'] + ' ' + T['Sohranit'] + T['Nastroyki'] + T['NаServere'] + '()')
L.append('')
for a, c in zip(ATTRS, const_names):
    L.append('\t' + T['Konstanty'] + '.' + c + '.' + T['Ustanovit'] + '(' + a + ');')
L.append('')
L.append(T['KonetsProtsedury'])
L.append('')
L.append('#' + T['KonetsOblasti'])

text = '\r\n'.join(L) + '\r\n'

# --- structural byte-verify ---
assert text.count('.' + T['Ustanovit'] + '(') == 5
assert text.count('.' + T['Poluchit'] + '();') == 5
assert text.count('&' + T['NаKliente']) == 1
assert text.count('&' + T['NаServere']) == 2
assert text.count('#' + T['KonetsOblasti']) == 3

target = os.path.join(os.path.dirname(form_path), 'Form', 'Module.bsl')
io.open(target, 'w', encoding='utf-8', newline='').write('\ufeff' + text)
data = open(target, 'rb').read()
assert data[:3] == b'\xef\xbb\xbf', 'BOM missing'
assert b'\n' not in data.replace(b'\r\n', b''), 'lone LF found'
print('WROTE Module.bsl:', len(data), 'bytes')
print('VERIFY OK')
