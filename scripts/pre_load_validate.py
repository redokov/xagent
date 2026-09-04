# -*- coding: utf-8 -*-
# Pre-load validation of CFE XML sources before loading into DB.
#
# Usage: python3 scripts/pre_load_validate.py
#
# Checks all XML under src/cfe/neurodoc-summary/:
#   1. <v8:NumberQualifiers> contains <v8:Digits>, not <v8:Precision>
#   2. <EventSubscription><Source> non-empty when event is object-type
#   3. <Configuration><ChildObjects> contains constants referenced in Module.bsl
#   4. Every <Resource>/<Attribute>/<Dimension> has <Name> in <Properties>
#
# IMPORTANT: namespace handling — root tag is in the MDClasses namespace, so
# `find('Configuration')` returns None. Use MD + element for all finds.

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


def check(path):
    tree = ET.parse(path)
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
        source = props.find(MD + 'Source')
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
        consts = [c.text for c in child.findall(MD + 'Constant')]
        module_path = os.path.join(BASE, 'CommonModules')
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


def main():
    if not os.path.isdir(BASE):
        print('CFE base dir not found: %s' % BASE)
        sys.exit(1)
    for d in os.listdir(BASE):
        full = os.path.join(BASE, d)
        if os.path.isfile(full) and d.endswith('.xml'):
            check(full)
        elif os.path.isdir(full):
            for sub in os.listdir(full):
                sf = os.path.join(full, sub)
                if os.path.isfile(sf) and sf.endswith('.xml'):
                    check(sf)
                elif os.path.isdir(sf):
                    for sub2 in os.listdir(sf):
                        sf2 = os.path.join(sf, sub2)
                        if os.path.isfile(sf2) and sf2.endswith('.xml'):
                            check(sf2)
    if errors:
        for e in errors:
            print('ERROR: %s' % e)
        sys.exit(1)
    print('All CFE XML validated OK')
    sys.exit(0)


if __name__ == '__main__':
    main()
