# Verification — November 30, 2026

- Python 3.13.18; PySide6 Essentials 6.12.0; PyInstaller 6.22.3; macOS arm64.
- Offscreen checks passed: leap-day selection, month navigation, closing hides, reopening, pin persistence, saved size restoration, recovery from offscreen coordinates, Today and tray icon rendering.
- Native macOS checks passed: system tray available, activation callbacks hide/show, closing leaves tray visible, pin/reopen and date refresh. These checks invoke callbacks programmatically; physical mouse interactions remain for user acceptance.
- Native light-theme window rendering inspected. Dark-mode styling is implemented but not visually checked in the native dark appearance.
- App bundle built successfully. `codesign --verify --deep --strict` passed; `LSUIElement` is true. Local ad-hoc signature, no public notarization.
- App opened with macOS `open`. Startup-at-login was not configured.

Output: `dist/Floating Calendar.app`.

## Week-number update

Enabled Qt ISO week numbers in the left column. Inspected the month rendering at the existing compact window size; January 2027 labels correctly transition from week 53 to week 1. Rebuilt the app, verified its signature and reopened it.

## Top-row Today button

Added Today between previous/next month buttons. Per user clarification, retained the bottom control as Go to date… with a date picker. Verified accepting February 29, 2028 jumps to that date/month; cancelling preserves the selection; top Today returns to the current date. Inspected the compact layout with both controls.

## Clickable month and year

Added a month-selection menu and a year picker with direct entry and step arrows. Checked month selection, changing the year while preserving the month, cancellation, and heading synchronization after Today. Inspected the compact layout using September 2032.

## In-window pickers and font scaling

Replaced the month menu and year dialog with in-window 12-month and 12-year grids. Year view includes validated direct year entry; navigation arrows change years/ranges depending on view. Verified selection transitions, typed-year validation, 100/9999 boundaries, Escape and Today. Checked proportional font/control scaling at 334×332 and 668×664 and shrink restoration.

Native macOS normal/double-size picker layouts were also inspected. Footer controls remain separate; the app was rebuilt, its signature verified, and reopened.

## Year-range arrows

Added dedicated previous/next arrows beside the year-range label. Verified 2021–2032 → 2009–2020 → 2021–2032 → 2033–2044, selecting a year after paging, and disabled controls at minimum/maximum supported ranges. Inspected compact layout.

## Visible picker exit

Added ← Back to calendar below the heading in both month/year pickers. Verified it appears only in picker views and returns to dates without changing the displayed month/year. Inspected the compact year-picker layout.

## Original-size reset

Added Reset window size to the menu-bar context menu and Command-0 shortcut. Verified restoration from 668×664 to 334×332, including font scaling, in all three views without changing the current view.

## Zoom shortcuts, menu and About

Verified native Qt shortcut dispatch for Command-equals, Command-Shift-plus, Command-minus and Command-zero. The initial plus test exposed a shifted-key mismatch; explicit shifted bindings corrected it. Menu zoom/reset/Today actions passed. Separately verified and inspected the macOS modeless About dialog and menu rendering. Zoom-out respects minimum window dimensions.

## Support and repository preparation

Reused the creator’s established PayPal support link from aquarium-plant-skimmer in the menu/About, README and GitHub funding configuration. Four automated interaction checks passed, including a mocked browser-open check of the support action. No donation transaction or real browser launch was performed during testing.

## Version 0.2.0: preferences, installer, license and screenshots

Added calendar-window right-click, persisted Light/Dark/System appearance, opt-in native ServiceManagement launch registration, automatic 12-hour/startup and manual stable-release checks. Eight automated checks passed, including release filtering, invalid responses/timeouts, theme persistence and mocked login registration. Native theme switching and a context-menu event from the date grid passed; the live GitHub API was reached. Login registration was not enabled during tests, and an actual logout/login cycle has not been tested.

Packaged a standalone Apple Silicon DMG and verified its image checksum, Applications shortcut, app version/metadata and ad-hoc signature. No Developer ID certificate is installed, so the build is not notarized and may need explicit first-launch approval in macOS. Added the user-selected GPL-3.0-only license, upstream notices and README screenshots (the supplied image plus clean native captures). Public-repository status was verified after the user changed it; update checks now try anonymous GitHub access first.

## Portable-runtime correction (0.2.1)

A final Mach-O check caught that the Homebrew Python framework in the initial 0.2.0 installer targeted macOS 27, despite the app advertising macOS 14. The release was withdrawn to draft before final handoff. Release builds now use uv-managed Python 3.11.12 (runtime target macOS 11) in an isolated environment, set LSMinimumSystemVersion=14.0, and reject any bundled Mach-O slice requiring a newer OS. The target is validated by binary metadata; an actual macOS 14 machine has not been tested. Eight interaction checks also passed under the portable Python runtime.

The final 0.2.1 release uses PySide6/Shiboken 6.8.3. All 40 bundled Mach-O files passed the deployment-target gate (highest target macOS 12); app metadata deliberately requires macOS 14+. Eight checks and native theme/context-menu/startup checks passed with managed Python 3.11.12. Qt 6.8 CPU detection must run outside the Codex sandbox because its hw.optional.neon sysctl is blocked there; this was an environment restriction, not an unsupported CPU.

## Alfred/Finder reopen correction (0.2.2, December 1, 2026)

Reproduced a native macOS `aevt/rapp` reopen event leaving the existing hidden window hidden. The single-instance socket only handled a second process, whereas LaunchServices normally reuses the running process. Added a retained native reopen handler, registered on the first event-loop turn after Qt completes its startup registration, to unhide/activate the application and show the existing window.

`checks/native_reopen_check.py` sends real Apple events and verifies hidden-window restoration and repeated reopening while visible, using temporary settings. Both cases passed, along with the eight existing smoke checks under the release runtime. Physical interaction with Alfred has not been automated. The macOS tool window does not support minimization, so no native minimization result is claimed.

Rebuilt the app and DMG with managed Python. All 44 bundled Mach-O files passed the deployment-target gate (highest target macOS 12), the image checksum verification passed, and the app passed strict deep signature verification. Reopened the packaged app successfully; its metadata reports 0.2.2.
