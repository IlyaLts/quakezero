#!/usr/bin/env python3
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHAPES = {
    'normal': r'\d+\.\d+\.\d+',
    'hotfix': r'\d+\.\d+\.\d+',
    'silent': r'\d+\.\d+\.\d+',
    'experimental': r'\d+\.\d+\.\d+-preview-\d+',
    'beta': r'\d+\.\d+\.\d+-beta-\d+',
}


def key(version):
    m = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)(?:-(beta|preview)-(\d+))?', version)
    stage = {'beta': 0, 'preview': 1, None: 2}[m.group(4)]
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), stage, int(m.group(5) or 0)


def read_patch(path):
    with open(path, encoding='utf-8') as f:
        lines = [l.strip() for l in f if l.strip()]
    if not all(' = ' in l for l in lines):
        sys.exit('patch.txt: every line must be "key = value"')
    patch = dict(l.split(' = ', 1) for l in lines)
    if len(patch) != len(lines) or set(patch) - {'version', 'kind', 'name', 'minimum'}:
        sys.exit('patch.txt: repeated or unknown key')
    return patch


def read_code(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        text = f.read()
    version = re.search(r'^#define PRODUCT_VERSION "([^"]+)"', text, re.M).group(1)
    shown = re.search(r'^#define PRODUCT_VERSION_SHOWN (?:"([^"]+)"|PRODUCT_VERSION)\s*$', text, re.M).group(1)
    return version, shown or version


def problem(patch, version, shown):
    kind, name, minimum = patch.get('kind'), patch.get('name', ''), patch.get('minimum', '')
    if patch.get('version') != version:
        return f'patch.txt is for {patch.get("version")}, but PRODUCT_VERSION is {version}'
    if kind not in SHAPES:
        return f'unknown kind {kind}'
    if not re.fullmatch(SHAPES[kind], version):
        return f'{version} is not a {kind} version'
    if name and not re.fullmatch(r'[A-Za-z0-9. -]{1,31}', name):
        return 'the name allows letters, digits, dots, dashes and spaces, up to 31'
    if minimum and (not re.fullmatch(SHAPES['normal'], minimum) or key(minimum) > key(version)):
        return f'minimum {minimum} is not valid for {version}'
    if kind in ('hotfix', 'silent'):
        if minimum != version:
            return f'a {kind} patch is mandatory: minimum must be {version}'
        if shown == version or not name.startswith(shown):
            return f'a {kind} patch keeps the visible version: name must start with {shown}, and {shown} cannot be {version}'
    elif name or shown != version:
        return f'a {kind} version shows its own number: remove the name and set PRODUCT_VERSION_SHOWN to {version}'
    return None


def main():
    patch = read_patch(os.path.join(HERE, 'patch.txt'))
    version, shown = read_code(os.path.join(HERE, '..', 'qcommon', 'q_shared.h'))
    wrong = problem(patch, version, shown)
    if wrong:
        sys.exit(f'::error::{wrong}')
    if sys.argv[1:] == ['title']:
        print(patch.get('name') or version)
        return
    for field in ('minimum', 'name'):
        if patch.get(field):
            print(f'#{field} {patch[field]}')


if __name__ == '__main__':
    main()
