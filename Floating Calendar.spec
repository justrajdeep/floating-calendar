# Build with: uv run --group build pyinstaller 'Floating Calendar.spec'
a = Analysis(['calendar_app.py'], pathex=[], binaries=[], datas=[],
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
                         'CFBundleShortVersionString': '0.1.0',
                         'NSHumanReadableCopyright': 'Personal calendar utility'})
