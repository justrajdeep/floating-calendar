#!/bin/zsh
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 justrajdeep
# Run from anywhere; build a self-contained app and read-only drag-to-install DMG.
set -euo pipefail
cd "${0:A:h:h}"

# Managed Python is portable; a Homebrew bottle may target only the builder's OS.
UV_PROJECT_ENVIRONMENT=.venv-release UV_PYTHON_PREFERENCE=only-managed \
    uv sync --python 3.11 --group build
.venv-release/bin/pyinstaller 'Floating Calendar.spec' --noconfirm --clean
.venv-release/bin/python scripts/verify_bundle.py 'dist/Floating Calendar.app'
app_version=$(.venv-release/bin/python -c 'from app_metadata import APP_VERSION; print(APP_VERSION)')
app_arch=$(uname -m)
installer_path="$PWD/dist/Floating-Calendar-${app_version}-${app_arch}.dmg"
staging_path=$(mktemp -d "${TMPDIR:-/tmp}/floating-calendar-installer.XXXXXX")
trap 'rm -rf "$staging_path"' EXIT

ditto 'dist/Floating Calendar.app' "$staging_path/Floating Calendar.app"
cp LICENSE "$staging_path/LICENSE.txt"
ln -s /Applications "$staging_path/Applications"
cat > "$staging_path/Read Me.txt" <<'EOF'
Floating Calendar

INSTALL
Drag Floating Calendar.app onto Applications, then open it from Applications.
The app and its runtime are included. You do not need Python or any setup tools.

USE
Click the menu-bar calendar icon to show or hide the window.
Closing the window hides it. Right-click the calendar or menu-bar icon for
appearance, launch at login, update checks and Quit.

REQUIREMENTS
This build is for Apple Silicon Macs (M1 or later), with macOS 14 or later.

DISTRIBUTION STATUS
This build is locally signed and has not been notarized by Apple. macOS may
block its first launch. Only open it if you trust its source; macOS provides
an Open Anyway option in System Settings > Privacy & Security when applicable.

UPDATES
Checks published GitHub releases. No GitHub sign-in or developer tools required.
The calendar itself needs no accounts and works without an internet connection.

LICENSE AND SOURCE
GNU General Public License version 3 only (GPL-3.0-only).
See LICENSE.txt. Source: https://github.com/justrajdeep/floating-calendar

SUPPORT
https://paypal.me/justrajdeep84
EOF

codesign --verify --deep --strict 'dist/Floating Calendar.app'
hdiutil create -volname 'Floating Calendar' -srcfolder "$staging_path" \
    -format UDZO -ov "$installer_path"
hdiutil verify "$installer_path"
(
    cd "${installer_path:h}"
    shasum -a 256 "${installer_path:t}" > "${installer_path:t}.sha256"
)
print -r -- "Installer: $installer_path"
