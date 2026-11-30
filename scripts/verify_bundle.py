# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 justrajdeep
"""Reject bundled Mach-O binaries that need a newer macOS than advertised."""

import sys
from pathlib import Path

from macholib.MachO import MachO
from macholib.mach_o import LC_BUILD_VERSION, LC_VERSION_MIN_MACOSX


def verify_bundle(app):
    magic = {bytes.fromhex(value) for value in (
        'feedface', 'cefaedfe', 'feedfacf', 'cffaedfe',
        'cafebabe', 'bebafeca', 'cafebabf', 'bfbafeca')}
    seen = set()
    checked = 0
    highest = (0, 0, 0)
    failures = []
    for path in Path(app).rglob('*'):
        if not path.is_file() or path.resolve() in seen:
            continue
        seen.add(path.resolve())
        with path.open('rb') as stream:
            if stream.read(4) not in magic:
                continue
        checked += 1
        for header in MachO(str(path)).headers:
            for command, info, _data in header.commands:
                if command.cmd == LC_BUILD_VERSION:
                    encoded = info.minos
                elif command.cmd == LC_VERSION_MIN_MACOSX:
                    encoded = info.version
                else:
                    continue
                version = (encoded >> 16, (encoded >> 8) & 255, encoded & 255)
                highest = max(highest, version)
                if version > (14, 0, 0):
                    failures.append(f'{path}: requires macOS {version}')
    if not checked:
        raise RuntimeError('No bundled Mach-O binaries were found')
    if failures:
        raise RuntimeError('\n'.join(failures))
    print(f'PASS: {checked} Mach-O files checked; highest deployment target {highest}.')


if __name__ == '__main__':
    verify_bundle(sys.argv[1])
