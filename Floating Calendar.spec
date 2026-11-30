# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 justrajdeep
# Build with: uv run --group build pyinstaller 'Floating Calendar.spec'
import sys
from pathlib import Path
from importlib.metadata import distribution
sys.path.insert(0, SPECPATH)
from app_metadata import APP_VERSION
notices = Path(SPECPATH) / 'build' / 'ThirdPartyLicenses'
notices.mkdir(parents=True, exist_ok=True)
for package in ('PySide6-Essentials', 'shiboken6', 'pyobjc-core',
                'pyobjc-framework-Cocoa', 'pyobjc-framework-ServiceManagement', 'pyinstaller'):
    dist = distribution(package)
    folder = notices / package
    folder.mkdir(exist_ok=True)
    (folder / 'METADATA.txt').write_text(dist.read_text('METADATA') or '')
    for item in dist.files or []:
        if any(word in str(item).lower() for word in ('license', 'copying', 'copyright')):
            source = Path(dist.locate_file(item))
            if source.is_file():
                (folder / source.name).write_bytes(source.read_bytes())
data_files = [('LICENSE', '.'), ('THIRD_PARTY_NOTICES.md', '.'),
              ('THIRD_PARTY_LICENSES', 'ThirdPartyLicenses'),
              (str(notices), 'ThirdPartyLicenses')]
a = Analysis(['calendar_app.py'], pathex=[], binaries=[], datas=data_files,
             hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[],
             excludes=['tkinter'], noarchive=False, optimize=0)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='Floating Calendar',
          debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
          console=False, argv_emulation=False, target_arch=None,
          codesign_identity=None, entitlements_file=None)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='Floating Calendar')
app = BUNDLE(coll, name='Floating Calendar.app', icon=None,
             bundle_identifier='local.rmondal.floating-calendar',
             info_plist={'LSUIElement': True, 'NSHighResolutionCapable': True,
                         'LSMinimumSystemVersion': '14.0',
                         'CFBundleShortVersionString': APP_VERSION,
                         'NSHumanReadableCopyright': 'Personal calendar utility'})
