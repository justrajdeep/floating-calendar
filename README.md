# Floating Calendar

A macOS calendar that stays open wherever you place it. Dates only: no calendar accounts, event access, calendar permissions, or sync. Optional release checks keep you informed about new versions.

![Floating Calendar with week numbers and a resizable window](docs/screenshots/calendar.png)

## Screenshots

| Dark appearance | Choose a month |
|---|---|
| ![Dark calendar](docs/screenshots/dark-mode.png) | ![All 12 months in the calendar window](docs/screenshots/month-picker.png) |

| Choose a year or type one | Right-click controls and preferences |
|---|---|
| ![Year grid with range arrows and direct entry](docs/screenshots/year-picker.png) | ![Right-click menu with appearance, login and update settings](docs/screenshots/right-click-menu.png) |

## Install

Open the DMG, drag **Floating Calendar.app** onto **Applications**, then open it from Applications. Python and all app dependencies are bundled; end users do not need Python, uv, or a terminal.

Download the DMG and checksum from [GitHub Releases](https://github.com/justrajdeep/floating-calendar/releases/latest).

The current installer is for **Apple Silicon (M1 or later), macOS 14+**. It is locally signed but not notarized by Apple, so macOS may block its first launch. Only open builds you trust; macOS offers an Open Anyway control in System Settings → Privacy & Security when applicable. No Developer ID distribution certificate was available for this build.

## Use

Open Floating Calendar from Applications (or `dist/Floating Calendar.app` when developing). Closing the window or pressing Escape hides it. Click the menu-bar calendar icon to show/hide it; right-click the icon or the calendar window for preferences and Quit. The window remains open when switching applications. Pin on top is optional. Window position, size and pin preference are saved locally.

Launching the app again from Alfred or Finder brings the existing calendar window forward, including when it is hidden. It does not add another menu-bar icon.

ISO week numbers appear down the left edge of the calendar. Use the top-row ‹ Today › controls to browse months or return to the current date. Command-T also returns to today. Select dates with the mouse or arrow keys. Quit explicitly with the menu-bar context menu or Command-Q while the window is focused.

Click the month heading to replace the date grid with all 12 months. Click the year heading for a grid of 12 years and a small year-entry box (Enter or Go to select). Arrows beside the displayed year range browse backward/forward by 12 years. The top arrows also browse years in the month picker and 12-year ranges in the year picker. Selecting a month or year returns to the date grid. A visible ← Back to calendar button returns from either picker without changing the displayed month. Escape does the same before hiding the window.

Text and navigation controls scale proportionally as the window is resized. To restore the original 334×332 size, press Command-0 while the calendar is focused, or right-click its menu-bar icon and choose Reset window size. The current date/view and pin setting are preserved.

The bottom Go to date… button opens a date picker for jumping to any date; the top Today button always returns to today.

## Preferences and updates

- **Appearance → System / Light / Dark**: choose the app appearance; System follows macOS. The choice is saved.
- **Launch at login**: opt in through the right-click menu. Uses macOS ServiceManagement for the built app and reads actual OS registration status. If macOS requests approval, allow it in System Settings → General → Login Items & Extensions. It is off until explicitly enabled. Prefer keeping the app in Applications before enabling it.
- **Automatically check for updates**: enabled by default; checks five seconds after launch and every 12 hours. Turn it off to stop automatic checks. **Check for updates…** works on demand.
- Checks use published stable releases at `justrajdeep/floating-calendar`. Drafts and prereleases are ignored. A newer release produces a notification/menu link; downloading and installation remain explicit actions.
- The repository is public, so update checks need no GitHub sign-in or setup tools. Requests use GitHub’s public API. An existing GitHub CLI sign-in can be used as a fallback for API rate limits or restricted access; no credentials are stored or bundled. Missing releases and connection failures are reported on manual checks; background failures stay quiet.

The calendar works offline. Optional update checks contact GitHub; clicking support opens the PayPal page in your browser.

## Develop

Requires `uv` and Python 3.11–3.13.

```sh
uv sync --python 3.13 --group build
uv run calendar_app.py
uv run --group build pyinstaller 'Floating Calendar.spec' --noconfirm
zsh scripts/build_installer.sh
```

Run the interaction checks with `uv run python checks/smoke_check.py`. These checks use a temporary preferences file and mock browser opening for the support link.

PySide6 Essentials provides the Qt widgets and menu-bar integration. PyObjC ServiceManagement provides native login registration. PyInstaller bundles the interpreter and dependencies. The installer script uses a separate `.venv-release` with uv-managed Python 3.11 (not Homebrew Python), verifies every bundled Mach-O deployment target against macOS 14, and creates a read-only DMG plus portable SHA-256 checksum in `dist/`. No calendar APIs are used.

## Zoom and menu options

Command-plus (or Command-equals) enlarges the window and its text by 10%; Command-minus shrinks it. Command-0 restores the original size. Right-click the menu-bar icon for Show/Hide, Today, Go to date…, Zoom in/out, Reset window size, Pin on top, About Floating Calendar and Quit. About includes the version and shortcut reference.

## Support

If you find Floating Calendar useful, you can [buy me a coffee via PayPal](https://paypal.me/justrajdeep84). Thank you!

The menu-bar right-click menu and About window include the same support link. It opens in your browser only when clicked; the app does not collect payments or contact the service in the background.

## License

Copyright © 2026 justrajdeep. Floating Calendar is licensed under the **GNU General Public License version 3 only (GPL-3.0-only)**. See [LICENSE](LICENSE). Source is available at [justrajdeep/floating-calendar](https://github.com/justrajdeep/floating-calendar). Bundled third-party components retain their own licenses; see the notices included in the app.
