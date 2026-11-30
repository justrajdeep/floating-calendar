# Third-party components

Floating Calendar source is licensed under GPL-3.0-only. Its macOS bundle includes third-party components under their respective upstream licenses:

- CPython: Python Software Foundation license and included component notices — https://www.python.org/downloads/source/
- Qt for Python / PySide6 Essentials and Shiboken6: upstream LGPL/GPL/commercial licensing options and exceptions — https://www.qt.io/qt-for-python
- Qt frameworks: upstream Qt module licensing — https://www.qt.io/licensing/
- PyObjC Core, Cocoa and ServiceManagement: upstream MIT license — https://github.com/ronaldoussoren/pyobjc
- PyInstaller bootloader: GPL with its distribution exception — https://pyinstaller.org/en/stable/license.html

The build spec collects available installed component license files into the app’s `Contents/Resources/ThirdPartyLicenses` directory. It also includes the application license and this notice. This preserves the upstream text without changing the licenses of those components.

Application source and build instructions: https://github.com/justrajdeep/floating-calendar
