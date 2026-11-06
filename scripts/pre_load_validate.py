# -*- coding: utf-8 -*-
# Pre-load validation of CFE XML sources before loading into DB.
#
# Usage: python3 scripts/pre_load_validate.py [--root DIR]
#
#   --root DIR  validate XML under DIR instead of the default
#               src/cfe/neurodoc-summary (backwards compatible: no args =
#               the default CFE root).
#
# Checks all XML under the root:
#   1. <v8:NumberQualifiers> contains <v8:Digits>, not <v8:Precision>
#   2. <EventSubscription><Source> non-empty when event is object-type
#   3. <Configuration><ChildObjects> contains constants referenced in Module.bsl
#   4. Every <Resource>/<Attribute>/<Dimension> has <Name> in <Properties>
#
# IMPORTANT: namespace handling — root tag is in the MDClasses namespace, so
# `find('Configuration')` returns None. Use MD + element for all finds.
#
# R4.4 / finding #26: broken or partial XML must produce a controlled list of
# ERROR lines (including ET.ParseError), never a traceback; missing nodes
# (find() returns None) are reported per object and that block is skipped.

import io
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'src', 'cfe', 'neurodoc-summary')

MD = '{http://v8.1c.ru/8.3/MDClasses}'
V8 = '{http://v8.1c.ru/8.1/data/core}'

errors = []


def check(path, base):
    try:
        tree = ET.parse(path)
    except ET.ParseError as err:
        # R4.4: controlled error, not a traceback; keep checking other files.
        errors.append('%s: XML parse error: %s' % (path, err))
        return
    except (OSError, IOError) as err:
        errors.append('%s: cannot read file: %s' % (path, err))
        return
    root = tree.getroot()

    # 1. NumberQualifiers
    for q in root.iter(V8 + 'NumberQualifiers'):
        children = [c.tag for c in q]
        if V8 + 'Digits' not in children:
            errors.append('%s: NumberQualifiers without v8:Digits' % path)
        if V8 + 'Precision' in children:
            errors.append('%s: NumberQualifiers uses v8:Precision' % path)

    # 2. EventSubscription Source
    es = root.find(MD + 'EventSubscription')
    if es is not None:
        props = es.find(MD + 'Properties')
        if props is None:
            # finding #26: None-safe - report and skip this block.
            errors.append('%s: EventSubscription without Properties' % path)
        else:
            source = props.find(MD + 'Source')
            if source is None:
                errors.append('%s: EventSubscription without Source' % path)
            else:
                types = [t.text for t in source.iter(V8 + 'Type') if t.text]
                event = props.find(MD + 'Event')
                event_text = event.text if event is not None and event.text else ''
                object_type_events = ('BeforeWrite', 'AfterWrite', 'OnWrite', 'BeforeDelete')
                if event_text in object_type_events and not types:
                    errors.append('%s: object-type event without Source types' % path)

    # 3. Constants referenced in Module.bsl present in Configuration.xml
    config = root.find(MD + 'Configuration')
    if config is not None:
        child = config.find(MD + 'ChildObjects')
        if child is None:
            # finding #26: None-safe - report and skip this block.
            errors.append('%s: Configuration without ChildObjects' % path)
        else:
            consts = [c.text for c in child.findall(MD + 'Constant')]
            module_path = os.path.join(base, 'CommonModules')
            if os.path.isdir(module_path):
                for d in os.listdir(module_path):
                    bsl = os.path.join(module_path, d, 'Ext', 'Module.bsl')
                    if os.path.exists(bsl):
                        text = io.open(bsl, 'r', encoding='utf-8').read()
                        for m in re.findall(r'Константы\.[А-яёЁА-ЯA-Za-z]+', text):
                            name = m.split('.')[1]
                            if not any(name in c for c in consts):
                                errors.append('%s: constant %s referenced in Module.bsl but missing in Configuration.xml' % (path, name))

    # 4. Resource/Attribute/Dimension have Name
    for kind in ('Resource', 'Attribute', 'Dimension'):
        for obj in root.iter(MD + kind):
            props = obj.find(MD + 'Properties')
            if props is None:
                errors.append('%s: %s without Properties' % (path, kind))
                continue
            name = props.find(MD + 'Name')
            if name is None or not name.text:
                errors.append('%s: %s without Name' % (path, kind))


def iter_xml_files(base):
    """Yield every *.xml under base at any depth (replaces the old fixed
    3-level walk: Form.xml lives at CommonForms/<Имя>/Ext/Form.xml)."""
    for dirpath, _dirnames, filenames in os.walk(base):
        for fn in sorted(filenames):
            if fn.endswith('.xml'):
                yield os.path.join(dirpath, fn)


def parse_args(argv):
    """Minimal arg parsing: optional --root DIR (or bare DIR). No args =
    default CFE root (backwards compatible)."""
    args = list(argv[1:])
    base = BASE
    while args:
        a = args.pop(0)
        if a == '--root':
            if not args:
                print('ERROR: --root requires a directory argument')
                sys.exit(2)
            base = os.path.abspath(args.pop(0))
        elif a in ('-h', '--help'):
            print('Usage: python3 scripts/pre_load_validate.py [--root DIR]')
            sys.exit(0)
        else:
            base = os.path.abspath(a)
    return base


def main():
    base = parse_args(sys.argv)
    if not os.path.isdir(base):
        print('CFE base dir not found: %s' % base)
        sys.exit(1)
    for full in iter_xml_files(base):
        check(full, base)
    if errors:
        for e in errors:
            print('ERROR: %s' % e)
        sys.exit(1)
    print('All CFE XML validated OK')
    sys.exit(0)


if __name__ == '__main__':
    main()
