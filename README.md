# Floating Calendar

A Python macOS calendar that stays open wherever you place it. Offline and dates only: no accounts, event access, calendar permissions, or sync.

## Use

Open `dist/Floating Calendar.app`. Closing the window or pressing Escape hides it. Click the menu-bar calendar icon to show/hide it; right-click the icon for Quit. The window remains open when switching applications. Pin on top is optional. Window position, size and pin preference are saved locally.

ISO week numbers appear down the left edge of the calendar. Use the top-row ‹ Today › controls to browse months or return to the current date. Command-T also returns to today. Select dates with the mouse or arrow keys. Quit explicitly with the menu-bar context menu or Command-Q while the window is focused.

Click the month heading to replace the date grid with all 12 months. Click the year heading for a grid of 12 years and a small year-entry box (Enter or Go to select). Arrows beside the displayed year range browse backward/forward by 12 years. The top arrows also browse years in the month picker and 12-year ranges in the year picker. Selecting a month or year returns to the date grid. A visible ← Back to calendar button returns from either picker without changing the displayed month. Escape does the same before hiding the window.

Text and navigation controls scale proportionally as the window is resized. To restore the original 334×332 size, press Command-0 while the calendar is focused, or right-click its menu-bar icon and choose Reset window size. The current date/view and pin setting are preserved.

The bottom Go to date… button opens a date picker for jumping to any date; the top Today button always returns to today.

The app is built locally with an ad-hoc signature; it is not notarized for public distribution. Login startup is not enabled automatically.

## Develop

Requires `uv` and Python 3.11–3.13.

```sh
uv sync --python 3.13 --group build
uv run calendar_app.py
uv run --group build pyinstaller 'Floating Calendar.spec' --noconfirm
```

Run the interaction checks with `uv run python checks/smoke_check.py`. These checks use a temporary preferences file and mock browser opening for the support link.

PySide6 Essentials provides the Qt widgets and menu-bar integration. PyInstaller bundles the interpreter and dependencies so the resulting app can be opened without a terminal or separate Python installation. The implementation uses no calendar APIs and makes no application network requests.

## Zoom and menu options

Command-plus (or Command-equals) enlarges the window and its text by 10%; Command-minus shrinks it. Command-0 restores the original size. Right-click the menu-bar icon for Show/Hide, Today, Go to date…, Zoom in/out, Reset window size, Pin on top, About Floating Calendar and Quit. About includes the version and shortcut reference.

## Support

If you find Floating Calendar useful, you can [buy me a coffee via PayPal](https://paypal.me/justrajdeep84). Thank you!

The menu-bar right-click menu and About window include the same support link. It opens in your browser only when clicked; the app does not collect payments or contact the service in the background.
