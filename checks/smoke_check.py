"""Core interaction checks; no real browser launches or calendar access."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QDate, QSettings
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication

from calendar_app import CalendarApp, CalendarWindow, SUPPORT_URL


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
            controller.tray.hide()
            controller.window.hide()
            controller.window.deleteLater()
            controller.tray.deleteLater()


if __name__ == "__main__":
    unittest.main()
