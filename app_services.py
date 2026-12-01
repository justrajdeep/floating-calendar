# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 justrajdeep
"""Optional macOS login integration and asynchronous GitHub release checks."""

import json
import re
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest

from app_metadata import APP_VERSION, GITHUB_REPO

_reopen_handler_class = None


def install_reopen_handler(callback):
    """Handle LaunchServices reopen events without replacing Qt's app delegate."""
    if sys.platform != 'darwin':
        return None
    import objc
    from AppKit import NSApplication
    from Foundation import NSAppleEventManager, NSObject

    global _reopen_handler_class
    if _reopen_handler_class is None:
        class FloatingCalendarReopenHandler(NSObject):
            @objc.signature(b'v@:@@')
            def handleReopen_withReplyEvent_(self, event, reply):
                native_app = NSApplication.sharedApplication()
                native_app.unhide_(None)
                native_app.activateIgnoringOtherApps_(True)
                QTimer.singleShot(0, self.callback)

        _reopen_handler_class = FloatingCalendarReopenHandler
    handler = _reopen_handler_class.alloc().init()
    handler.callback = callback
    # Qt registers its own Apple-event handlers while finishing startup. Install
    # ours on the first event-loop turn so that registration cannot replace it.
    def register():
        NSAppleEventManager.sharedAppleEventManager().setEventHandler_andSelector_forEventClass_andEventID_(
            handler, b'handleReopen:withReplyEvent:', int.from_bytes(b'aevt', 'big'), int.from_bytes(b'rapp', 'big'))
    QTimer.singleShot(0, register)
    return handler


def stable_version(value):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(value))
    return tuple(map(int, match.groups())) if match else None


def release_result(payload):
    if not isinstance(payload, list):
        raise ValueError("Invalid release list")
    releases = []
    for release in payload:
        if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
            continue
        version = stable_version(release.get("tag_name"))
        url = release.get("html_url", "")
        if version and isinstance(url, str) and url.startswith(f"https://github.com/{GITHUB_REPO}/releases/tag/"):
            releases.append((version, release["tag_name"], url))
    if not releases:
        return "unpublished", "No published stable releases are available yet.", ""
    version, tag, url = max(releases)
    if version > stable_version(APP_VERSION):
        return "available", f"Floating Calendar {tag} is available. You have {APP_VERSION}.", url
    return "current", f"You’re up to date — Floating Calendar {APP_VERSION}.", ""


class LoginService:
    """Read actual OS registration; changing the setting requires a user click."""

    def _service(self):
        if sys.platform != "darwin":
            raise RuntimeError("Launch at login is available on macOS.")
        from ServiceManagement import SMAppService
        return SMAppService.mainAppService()

    def status(self):
        return int(self._service().status())

    def set_enabled(self, enabled):
        if not getattr(sys, "frozen", False):
            raise RuntimeError("Open the built Floating Calendar.app to change Launch at login.")
        service = self._service()
        try:
            ok, error = (service.registerAndReturnError_(None) if enabled else
                         service.unregisterAndReturnError_(None))
        except Exception as error:
            raise RuntimeError("macOS could not change Launch at login. Try moving the app to Applications and reopening it.") from error
        if not ok:
            description = str(error.localizedDescription()) if error else "macOS could not change this setting."
            raise RuntimeError(description)
        return int(service.status())


class UpdateChecker(QObject):
    completed = Signal(str, str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.busy = False
        self.manual = False
        self.process = None
        self.reply = None
        self.network = QNetworkAccessManager(self)
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self._timed_out)

    def check(self, manual=False):
        self.manual = self.manual or manual
        if self.busy:
            return
        self.busy = True
        self.timeout.start(20_000)
        endpoint = f"repos/{GITHUB_REPO}/releases?per_page=100"
        request = QNetworkRequest(QUrl(f"https://api.github.com/{endpoint}"))
        request.setRawHeader(b"Accept", b"application/vnd.github+json")
        request.setRawHeader(b"User-Agent", f"FloatingCalendar/{APP_VERSION}".encode())
        self.reply = self.network.get(request)
        self.reply.finished.connect(self._http_finished)

    def _authenticated_fallback(self):
        gh = shutil.which("gh")
        if not gh:
            gh = next((str(p) for p in (Path('/opt/homebrew/bin/gh'), Path('/usr/local/bin/gh')) if p.is_file()), None)
        if gh:
            self.process = QProcess(self)
            environment = QProcessEnvironment.systemEnvironment()
            environment.insert("GH_PROMPT_DISABLED", "1")
            self.process.setProcessEnvironment(environment)
            self.process.finished.connect(self._process_finished)
            self.process.errorOccurred.connect(self._process_error)
            self.process.start(gh, ["api", "--hostname", "github.com", f"repos/{GITHUB_REPO}/releases?per_page=100"])
            return True
        return False

    def _process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self._finish("error", "Could not start GitHub CLI. Try again after checking your installation.")

    def _process_finished(self, code, _status):
        process = self.sender()
        if process is not self.process:
            return
        data = bytes(process.readAllStandardOutput())
        self.process = None
        process.deleteLater()
        if not self.busy:
            return
        if code:
            self._finish("error", "Could not check GitHub releases. Check your connection and GitHub CLI sign-in for this private repository.")
        else:
            self._parse(data)

    def _http_finished(self):
        reply = self.sender()
        if reply is not self.reply:
            return
        data = bytes(reply.readAll())
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        self.reply = None
        reply.deleteLater()
        if not self.busy:
            return
        if status in (401, 403, 404) and self._authenticated_fallback():
            return
        if status != 200:
            self._finish("error", "Could not access GitHub releases. Check your connection and try again later.")
        else:
            self._parse(data)

    def _parse(self, data):
        try:
            if len(data) > 2_000_000:
                raise ValueError("Response too large")
            result = release_result(json.loads(data))
        except (ValueError, TypeError, KeyError):
            self._finish("error", "GitHub returned an unreadable release list. Please try again later.")
            return
        self._finish(*result)

    def _finish(self, status, message, url=""):
        if not self.busy:
            return
        self.busy = False
        self.timeout.stop()
        self.completed.emit(status, message, url)

    def _timed_out(self):
        self._finish("error", "The update check timed out. Please try again later.")
        if self.process:
            self.process.kill()
        if self.reply:
            self.reply.abort()

    def shutdown(self):
        self.busy = False
        self.timeout.stop()
        if self.reply:
            self.reply.abort()
        if self.process:
            self.process.kill()
            self.process.waitForFinished(1000)
