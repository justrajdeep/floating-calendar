# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 justrajdeep
"""Core interaction checks; no real browser launches or calendar access."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QDate, QSettings
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication

from calendar_app import CalendarApp, CalendarWindow, SUPPORT_URL
from app_metadata import APP_VERSION, GITHUB_REPO
from app_services import LoginService, UpdateChecker, release_result


class InteractionChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.settings = QSettings(str(Path(self.temp.name) / "prefs.ini"), QSettings.Format.IniFormat)
        self.window = CalendarWindow(self.settings)
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.app.styleHints().unsetColorScheme()
        self.window.hide()
        self.window.deleteLater()
        self.app.processEvents()
        self.temp.cleanup()

    def test_close_hides_and_preserves_pin(self):
        self.window.pin.setChecked(True)
        self.window.close()
        self.assertFalse(self.window.isVisible())
        self.assertFalse(self.app.quitOnLastWindowClosed())
        restored = CalendarWindow(self.settings)
        self.assertTrue(restored.pin.isChecked())
        restored.deleteLater()

    def test_picker_navigation_back_and_direct_year(self):
        w = self.window
        w.grid.setCurrentPage(2026, 11)
        w.month_button.click()
        self.assertTrue(w.back_button.isVisible())
        w.month_choices[1].click()
        self.assertEqual((w.grid.yearShown(), w.grid.monthShown()), (2026, 2))
        w.year_button.click()
        w.year_range_next.click()
        self.assertEqual(w.year_range_label.text(), "2033–2044")
        w.year_input.setText("2032")
        w.year_go.click()
        self.assertEqual((w.grid.yearShown(), w.grid.monthShown()), (2032, 2))
        self.assertEqual(w.pages.currentIndex(), 0)
        w.year_button.click()
        w.year_input.setText("")
        self.assertFalse(w.year_go.isEnabled())
        w.back_button.click()
        self.assertEqual(w.grid.yearShown(), 2032)
        w.today_button.click()
        self.assertEqual(w.grid.selectedDate(), QDate.currentDate())

    def test_resize_zoom_and_reset(self):
        w = self.window
        w.reset_size()
        w.resize(668, 664)
        self.app.processEvents()
        self.assertAlmostEqual(w.grid.ui_scale, 2.0, delta=0.05)
        w.reset_size()
        self.app.processEvents()
        self.assertEqual((w.width(), w.height()), (334, 332))
        self.assertAlmostEqual(w.grid.ui_scale, 1.0, delta=0.05)
        w.zoom_window(1.1)
        self.assertGreater(w.width(), 334)

    def test_support_menu_uses_established_url_without_opening_browser(self):
        with patch("calendar_app.QSystemTrayIcon.show"):
            controller = CalendarApp(self.app, self.settings)
        try:
            action = next(a for a in controller.menu.actions() if a.text() == "Buy me a coffee…")
            with patch.object(QDesktopServices, "openUrl", return_value=True) as open_url:
                action.trigger()
                self.assertEqual(open_url.call_count, 1)
                self.assertEqual(open_url.call_args.args[0].toString(), SUPPORT_URL)
                self.assertEqual(SUPPORT_URL, "https://paypal.me/justrajdeep84")
        finally:
            controller.timer.stop()
            controller.update_timer.stop()
            controller.startup_update_timer.stop()
            controller.updater.shutdown()
            controller.updater.deleteLater()
            controller.tray.hide()
            controller.window.hide()
            controller.window.deleteLater()
            controller.tray.deleteLater()

    def test_appearance_modes_persist(self):
        for mode, dark in (("dark", True), ("light", False)):
            self.window.set_appearance(mode)
            self.assertEqual(self.settings.value("appearance"), mode)
            self.assertEqual(self.window.grid.dark, dark)
        self.window.set_appearance("system")
        self.assertEqual(self.settings.value("appearance"), "system")

    def test_release_checks_ignore_drafts_prereleases_and_untrusted_links(self):
        def release(tag, **extra):
            return {"tag_name": tag, "html_url": f"https://github.com/{GITHUB_REPO}/releases/tag/{tag}", **extra}
        self.assertEqual(release_result([])[0], "unpublished")
        self.assertEqual(release_result([release('v' + APP_VERSION)])[0], "current")
        result = release_result([release('v99.0.0', draft=True), release('v98.0.0', prerelease=True),
                                 release('v97.0.0', html_url='https://example.com/download'), release('v0.3.0')])
        self.assertEqual(result[0], "available")
        self.assertTrue(result[2].endswith('/v0.3.0'))
        with self.assertRaises(ValueError):
            release_result({"message": "unauthorized"})

    def test_update_errors_and_timeout_recover_without_ui(self):
        checker = UpdateChecker()
        results = []
        checker.completed.connect(lambda *args: results.append(args))
        checker.busy = True
        checker._parse(b'not json')
        self.assertEqual(results[-1][0], 'error')
        self.assertFalse(checker.busy)
        checker.busy = True
        checker._timed_out()
        self.assertIn('timed out', results[-1][1])
        checker.shutdown()
        checker.deleteLater()

    def test_native_login_registration_is_only_changed_on_explicit_action(self):
        service = LoginService()
        native = MagicMock()
        native.status.return_value = 1
        native.registerAndReturnError_.return_value = (True, None)
        native.unregisterAndReturnError_.return_value = (True, None)
        with patch.object(service, '_service', return_value=native), patch('app_services.sys.frozen', True, create=True):
            self.assertEqual(service.status(), 1)
            native.registerAndReturnError_.assert_not_called()
            self.assertEqual(service.set_enabled(True), 1)
            native.registerAndReturnError_.assert_called_once_with(None)
            service.set_enabled(False)
            native.unregisterAndReturnError_.assert_called_once_with(None)


if __name__ == "__main__":
    unittest.main()
