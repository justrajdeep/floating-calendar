# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 justrajdeep
"""macOS-only regression check for launcher reopen events; temporary settings."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Foundation import NSAppleEventDescriptor
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication
from calendar_app import CalendarApp
from app_services import install_reopen_handler


def main():
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    temp = tempfile.TemporaryDirectory()
    controller = CalendarApp(app, QSettings(str(Path(temp.name) / 'prefs.ini'), QSettings.Format.IniFormat))
    controller.auto_updates_action.setChecked(False)
    controller.reopen_handler = install_reopen_handler(controller.show)
    controller.show()

    def send_reopen():
        target = NSAppleEventDescriptor.descriptorWithProcessIdentifier_(os.getpid())
        event = NSAppleEventDescriptor.appleEventWithEventClass_eventID_targetDescriptor_returnID_transactionID_(
            int.from_bytes(b'aevt', 'big'), int.from_bytes(b'rapp', 'big'), target, -1, 0)
        _reply, error = event.sendEventWithOptions_timeout_error_(1, 3, None)
        if error is not None:
            raise RuntimeError(str(error))

    def hidden_case():
        controller.window.hide()
        send_reopen()
        QTimer.singleShot(400, check_hidden)

    def check_hidden():
        assert controller.window.isVisible(), 'Hidden calendar did not reopen'
        print('PASS: native reopen restores a hidden calendar.', flush=True)
        QTimer.singleShot(200, visible_case)

    def visible_case():
        send_reopen()
        QTimer.singleShot(400, check_visible)

    def check_visible():
        assert controller.window.isVisible(), 'Visible calendar disappeared after reopen'
        print('PASS: native reopen keeps an existing calendar visible.', flush=True)
        controller.updater.shutdown()
        controller.tray.hide()
        controller.window.hide()
        app.quit()

    QTimer.singleShot(500, hidden_case)
    QTimer.singleShot(6000, lambda: app.exit(2))
    result = app.exec()
    temp.cleanup()
    return result


if __name__ == '__main__':
    raise SystemExit(main())
