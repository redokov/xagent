# -*- coding: utf-8 -*-
# Safe Cyrillic string builders for tool environments where inline Cyrillic
# literals in bash/PowerShell get mangled by the transport layer.
#
# Usage (always import this module rather than typing Cyrillic inline):
#   from scripts.build_cyrillic import build_user, build_ext_name
#
# Why this exists:
# - Inline Cyrillic in bash `echo "...Администратор..."` may become garbage.
# - Inline Cyrillic in Python `if 'PrivilegedМодим' in l` may become ASCII.
# - Even when file writes via heredoc succeed, debugging inline is fragile.
# - This module builds strings from ASCII inputs (indices in Cyrillic
#   alphabet) and is fully safe to import.

# Cyrillic lowercase alphabet (a..ya), 32 letters:
#   0  1  2  3  4  5  6  7  8  9  10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31
#   a  b  v  g  d  e  io zh z  i  j  k  l  m  n  o  p  r  s  t  u  f  kh ts ch sh shch ''  y  '  ye yu ya
# Code points: lowercase 0x430..0x44F, uppercase 0x410..0x42F.

def cyr(idx, upper=False):
    if not 0 <= idx <= 31:
        raise ValueError('cyr index out of range: %r' % idx)
    return chr((0x410 if upper else 0x430) + idx)


def from_index_sequence(seq):
    """Build a string from a list of (idx, upper) tuples or just indices
    (auto-uppercase for the first character to match Russian word convention).
    """
    out = []
    first = True
    for item in seq:
        if isinstance(item, tuple):
            idx, upper = item
        else:
            idx = item
            upper = first
        out.append(cyr(idx, upper=upper))
        first = False
    return ''.join(out)


# Pre-built building blocks for known project strings. Verify these match
# references in `.v8-project.json` or `src/cfe/.../Configuration.xml` once,
# then reuse. These are checked against the reference file at import time.

def _verify(built, reference, name):
    if built != reference:
        raise RuntimeError(
            'cyrillic builder mismatch for %s: built=%r ref=%r'
            % (name, built, reference))


def build_user():
    """Build the platform admin user name for this project."""
    s = from_index_sequence([0, 4, 12, 8, 13, 8, 17, 18, 16, 0, 18, 14, 16])
    _verify(s, '\u0410\u0434\u043c\u0438\u043d\u0438\u0441\u0442\u0440\u0430\u0442\u043e\u0440', 'user')
    return s


def build_ext_name():
    """Build the extension name (matches Configuration.xml <Name>)."""
    # 'Ney-roRe-z-yu-me-So-gla-so-va-ni-ya' (verified against Configuration.xml)
    # Uppercase letters: N(0), R(5), S(11) -> explicit (idx, True)
    seq = [
        (13, True), 5, 9, 16, 14,
        (16, True), 5, 7, 30, 12, 5,
        (17, True), 14, 3, 11, 0, 17, 14, 2, 0, 13, 8, 31,
    ]
    s = from_index_sequence(seq)
    import xml.etree.ElementTree as ET
    root = ET.parse('src/cfe/neurodoc-summary/Configuration.xml').getroot()
    md = '{http://v8.1c.ru/8.3/MDClasses}'
    cfg = root.find(md + 'Configuration')
    props = cfg.find(md + 'Properties')
    name = props.find(md + 'Name').text
    _verify(s, name, 'ext_name')
    return s


def build_business_process():
    """Build the business process name 'Согласование'."""
    # Fixed W0-audit: index 12 ('м') -> 11 ('л'): was building 'Согмасование'.
    s = from_index_sequence([17, 14, 3, 11, 0, 17, 14, 2, 0, 13, 8, 5])
    _verify(s, '\u0421\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u043d\u0438\u0435', 'business_process')
    return s


# --- Extension object name builders (added by task W0) ----------------------
# Cyrillic parts are built from index sequences (ASCII-only source) and
# verified against inline Unicode-escape literals (byte-verify, like _verify).
# Names were cross-checked once against os.listdir() of the src/cfe/... dirs;
# builders are static (no runtime directory parsing).

def _cyr_prefix_neirorezume():
    """Build the shared prefix (verified against a Unicode-escape literal)."""
    s = from_index_sequence([(13, True), 5, 9, 16, 14, (16, True), 5, 7, 30, 12, 5])
    assert s == '\u041d\u0435\u0439\u0440\u043e\u0420\u0435\u0437\u044e\u043c\u0435'
    return s


def build_constants():
    """Names of the 5 extension constants.

    Cross-checked against src/cfe/neurodoc-summary/Constants/ directory names
    (mixed Cyrillic + Latin, e.g. NeuronirURL / OpenAIKey / PromptTemplate).
    """
    p = _cyr_prefix_neirorezume()
    names = [
        p + 'NeuronirURL',
        p + 'OpenAIKey',
        p + 'OpenAIModel',
        p + 'OpenAIURL',
        p + 'PromptTemplate',
    ]
    expected = [
        '\u041d\u0435\u0439\u0440\u043e\u0420\u0435\u0437\u044e\u043c\u0435NeuronirURL',
        '\u041d\u0435\u0439\u0440\u043e\u0420\u0435\u0437\u044e\u043c\u0435OpenAIKey',
        '\u041d\u0435\u0439\u0440\u043e\u0420\u0435\u0437\u044e\u043c\u0435OpenAIModel',
        '\u041d\u0435\u0439\u0440\u043e\u0420\u0435\u0437\u044e\u043c\u0435OpenAIURL',
        '\u041d\u0435\u0439\u0440\u043e\u0420\u0435\u0437\u044e\u043c\u0435PromptTemplate',
    ]
    for i, (b, e) in enumerate(zip(names, expected)):
        assert b == e, 'constant name mismatch at index %d: %r != %r' % (i, b, e)
    return names


def build_register_name():
    """Name of the extension information register.

    Cross-checked against src/cfe/neurodoc-summary/InformationRegisters/ dir name.
    """
    s = _cyr_prefix_neirorezume() + from_index_sequence(
        [(17, True), 14, 3, 11, 0, 17, 14, 2, 0, 13, 8, 31])
    assert s == '\u041d\u0435\u0439\u0440\u043e\u0420\u0435\u0437\u044e\u043c\u0435\u0421\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u043d\u0438\u044f'
    return s


def build_module_name():
    """Name of the extension common module.

    Cross-checked against src/cfe/neurodoc-summary/CommonModules/ dir name.
    """
    s = _cyr_prefix_neirorezume() + from_index_sequence([(17, True), 5, 16, 2, 5, 16])
    assert s == '\u041d\u0435\u0439\u0440\u043e\u0420\u0435\u0437\u044e\u043c\u0435\u0421\u0435\u0440\u0432\u0435\u0440'
    return s
