# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 justrajdeep
"""Standalone date viewer with optional GitHub release checks."""

import os
import sys

os.environ.setdefault("QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM", "1")

from PySide6.QtCore import QDate, QLocale, QRect, QSettings, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QActionGroup, QColor, QDesktopServices, QFont, QIcon, QIntValidator, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QApplication, QCalendarWidget, QDateEdit, QDialog, QDialogButtonBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMenu,
    QMessageBox, QPushButton, QStackedWidget, QSystemTrayIcon, QVBoxLayout, QWidget,
)

SUPPORT_URL = "https://paypal.me/justrajdeep84"

from app_metadata import APP_VERSION
from app_services import LoginService, UpdateChecker, install_reopen_handler


def month_label(month):
    locale = QLocale()
    return f"{locale.monthName(month)} ({locale.toString(month)})"


class MonthGrid(QCalendarWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.today = QDate.currentDate()
        self.dark = False
        self.ui_scale = 1.0
        self.setNavigationBarVisible(False)
        self.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.ISOWeekNumbers)
        self.setHorizontalHeaderFormat(QCalendarWidget.HorizontalHeaderFormat.ShortDayNames)
        self.setGridVisible(False)
        self.setFirstDayOfWeek(Qt.DayOfWeek.Sunday)
        self.setMinimumSize(280, 222)

    def paintCell(self, painter, rect, date):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        current = date.month() == self.monthShown() and date.year() == self.yearShown()
        text = QColor("#f3f4f6" if self.dark else "#242833")
        if not current:
            text = QColor("#666b78" if self.dark else "#acb0b9")
        elif date.dayOfWeek() in (6, 7):
            text = QColor("#f3a49e" if self.dark else "#b55a53")
        diameter = max(12, min(rect.width(), rect.height()) - 6)
        circle = QRect(0, 0, diameter, diameter)
        circle.moveCenter(rect.center())
        if date == self.today:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#e26b53"))
            painter.drawEllipse(circle)
            text = QColor("white")
        elif date == self.selectedDate():
            painter.setBrush(QColor("#353b49" if self.dark else "#e8edf4"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(circle)
        font = painter.font()
        font.setPixelSize(round(13 * self.ui_scale))
        font.setBold(date == self.today)
        painter.setFont(font)
        painter.setPen(text)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(date.day()))
        painter.restore()


class CalendarWindow(QWidget):
    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.appearance = settings.value("appearance", "system")
        if self.appearance not in ("system", "light", "dark"):
            self.appearance = "system"
        self.setWindowTitle("Floating Calendar")
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.WindowTitleHint |
                            Qt.WindowType.WindowCloseButtonHint)
        self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow, True)
        self.setMinimumSize(310, 310)
        self.resize(334, 332)
        self._ready = False
        self.persist_timer = QTimer(self)
        self.persist_timer.setSingleShot(True)
        self.persist_timer.timeout.connect(self.save_state)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        header = QHBoxLayout()
        header.setSpacing(3)
        heading = QHBoxLayout()
        heading.setSpacing(3)
        self.month_button = QPushButton()
        self.month_button.setObjectName("heading")
        self.month_button.setToolTip("Choose month")
        self.month_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.month_button.clicked.connect(self.choose_month)
        self.year_button = QPushButton()
        self.year_button.setObjectName("heading")
        self.year_button.setToolTip("Choose a year or type one")
        self.year_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.year_button.clicked.connect(self.choose_year)
        heading.addWidget(self.month_button)
        heading.addWidget(self.year_button)
        header.addLayout(heading)
        header.addStretch(1)
        self.navigation_buttons = []
        for label, tip, callback in (
            ("‹", "Previous month", lambda: self.navigate(-1)),
            ("Today", "Return to today (⌘T)", self.show_today),
            ("›", "Next month", lambda: self.navigate(1)),
        ):
            button = QPushButton(label)
            if label == "Today":
                button.setFixedHeight(28)
                self.today_button = button
            else:
                button.setObjectName("arrow")
                button.setFixedSize(28, 28)
            button.setToolTip(tip)
            button.clicked.connect(callback)
            self.navigation_buttons.append(button)
            header.addWidget(button)
        layout.addLayout(header)
        self.back_button = QPushButton("← Back to calendar")
        self.back_button.setToolTip("Return to the date grid without changing the displayed month (Esc)")
        self.back_button.clicked.connect(lambda: self.set_page(0))
        self.back_button.hide()
        layout.addWidget(self.back_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.grid = MonthGrid()
        self.pages = QStackedWidget()
        self.pages.addWidget(self.grid)
        self.month_page = QWidget()
        months_layout = QGridLayout(self.month_page)
        months_layout.setContentsMargins(0, 4, 0, 4)
        self.month_choices = []
        for month in range(1, 13):
            button = QPushButton(month_label(month))
            button.setCheckable(True)
            button.setObjectName("choice")
            button.clicked.connect(lambda checked=False, m=month: self.select_month(m))
            months_layout.addWidget(button, (month - 1) // 3, (month - 1) % 3)
            self.month_choices.append(button)
        for row in range(4):
            months_layout.setRowStretch(row, 1)
        for col in range(3):
            months_layout.setColumnStretch(col, 1)
        self.pages.addWidget(self.month_page)
        self.year_page = QWidget()
        years_layout = QVBoxLayout(self.year_page)
        years_layout.setContentsMargins(0, 4, 0, 4)
        year_entry = QHBoxLayout()
        self.year_range_previous = QPushButton("‹")
        self.year_range_previous.setObjectName("arrow")
        self.year_range_previous.setToolTip("Previous 12 years")
        self.year_range_previous.clicked.connect(lambda: self.shift_year_range(-1))
        year_entry.addWidget(self.year_range_previous)
        self.year_range_label = QLabel()
        self.year_range_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        year_entry.addWidget(self.year_range_label)
        self.year_range_next = QPushButton("›")
        self.year_range_next.setObjectName("arrow")
        self.year_range_next.setToolTip("Next 12 years")
        self.year_range_next.clicked.connect(lambda: self.shift_year_range(1))
        year_entry.addWidget(self.year_range_next)
        year_entry.addStretch(1)
        self.year_input = QLineEdit()
        self.year_input.setPlaceholderText("Year")
        self.year_input.setToolTip("Type a year from 100 to 9999, then press Enter")
        self.year_input.setMaxLength(4)
        self.year_input.setValidator(QIntValidator(100, 9999, self))
        self.year_input.returnPressed.connect(self.submit_year)
        year_entry.addWidget(self.year_input)
        self.year_go = QPushButton("Go")
        self.year_go.clicked.connect(self.submit_year)
        self.year_input.textChanged.connect(lambda: self.year_go.setEnabled(self.year_input.hasAcceptableInput()))
        year_entry.addWidget(self.year_go)
        years_layout.addLayout(year_entry)
        year_grid = QGridLayout()
        self.year_choices = []
        for index in range(12):
            button = QPushButton()
            button.setObjectName("choice")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.select_year(self.year_start + i))
            year_grid.addWidget(button, index // 3, index % 3)
            self.year_choices.append(button)
        for row in range(4):
            year_grid.setRowStretch(row, 1)
        for col in range(3):
            year_grid.setColumnStretch(col, 1)
        years_layout.addLayout(year_grid, 1)
        self.pages.addWidget(self.year_page)
        layout.addWidget(self.pages, 1)
        footer = QHBoxLayout()
        self.go_to_date_button = QPushButton("Go to date…")
        self.go_to_date_button.setToolTip("Choose a date to jump to")
        self.go_to_date_button.clicked.connect(self.go_to_date)
        footer.addWidget(self.go_to_date_button)
        footer.addStretch(1)
        self.pin = QPushButton("Pin on top")
        self.pin.setCheckable(True)
        self.pin.setToolTip("Keep above other windows")
        self.pin.toggled.connect(self.set_pinned)
        footer.addWidget(self.pin)
        layout.addLayout(footer)
        self.grid.currentPageChanged.connect(self.update_month)
        self.update_month()
        QShortcut(QKeySequence("Esc"), self, activated=self.escape)
        QShortcut(QKeySequence("Ctrl+T"), self, activated=self.show_today)
        QShortcut(QKeySequence("Ctrl+0"), self, activated=self.reset_size)
        self.zoom_in_shortcut = QShortcut(self)
        self.zoom_in_shortcut.setKeys([QKeySequence(key) for key in
                                      ("Ctrl++", "Ctrl+=", "Ctrl+Shift++", "Ctrl+Shift+=")])
        self.zoom_in_shortcut.activated.connect(lambda: self.zoom_window(1.1))
        QShortcut(QKeySequence("Ctrl+-"), self, activated=lambda: self.zoom_window(1 / 1.1))
        QShortcut(QKeySequence("Ctrl+Q"), self, activated=QApplication.instance().quit)

        self.set_appearance(self.appearance)
        QApplication.instance().styleHints().colorSchemeChanged.connect(lambda _: self.apply_theme())
        geometry = settings.value("geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        else:
            area = QApplication.primaryScreen().availableGeometry()
            self.move(area.center() - self.rect().center())
        self.ensure_on_screen()
        self.pin.setChecked(settings.value("pinned", False, type=bool))
        self._ready = True

    def update_month(self, *_):
        date = QDate(self.grid.yearShown(), self.grid.monthShown(), 1)
        self.month_button.setText(month_label(date.month()))
        self.year_button.setText(str(date.year()))
        for month, button in enumerate(self.month_choices, start=1):
            button.setChecked(month == date.month())

    def choose_month(self):
        self.set_page(0 if self.pages.currentIndex() == 1 else 1)

    def choose_year(self):
        if self.pages.currentIndex() == 2:
            self.set_page(0)
            return
        self.year_start = max(100, min(9988, self.grid.yearShown() - 5))
        self.year_input.setText(str(self.grid.yearShown()))
        self.update_year_choices()
        self.set_page(2)
        self.year_input.setFocus()
        self.year_input.selectAll()

    def set_page(self, index):
        self.pages.setCurrentIndex(index)
        self.back_button.setVisible(index != 0)
        unit = ("month", "year", "12 years")[index]
        self.navigation_buttons[0].setToolTip(f"Previous {unit}")
        self.navigation_buttons[2].setToolTip(f"Next {unit}")

    def update_year_choices(self):
        self.year_range_label.setText(f"{self.year_start}–{self.year_start + 11}")
        self.year_range_previous.setEnabled(self.year_start > 100)
        self.year_range_next.setEnabled(self.year_start < 9988)
        for offset, button in enumerate(self.year_choices):
            year = self.year_start + offset
            button.setText(str(year))
            button.setChecked(year == self.grid.yearShown())

    def shift_year_range(self, direction):
        self.year_start = max(100, min(9988, self.year_start + 12 * direction))
        self.update_year_choices()

    def select_month(self, month):
        self.grid.setCurrentPage(self.grid.yearShown(), month)
        self.set_page(0)

    def select_year(self, year):
        self.grid.setCurrentPage(year, self.grid.monthShown())
        self.set_page(0)

    def submit_year(self):
        if self.year_input.hasAcceptableInput():
            self.select_year(int(self.year_input.text()))

    def navigate(self, direction):
        page = self.pages.currentIndex()
        if page == 0:
            if direction < 0:
                self.grid.showPreviousMonth()
            else:
                self.grid.showNextMonth()
        elif page == 1:
            year = max(100, min(9999, self.grid.yearShown() + direction))
            self.grid.setCurrentPage(year, self.grid.monthShown())
        else:
            self.shift_year_range(direction)

    def escape(self):
        if self.pages.currentIndex():
            self.set_page(0)
        else:
            self.hide()

    def show_today(self):
        today = QDate.currentDate()
        self.grid.setSelectedDate(today)
        self.grid.setCurrentPage(today.year(), today.month())
        self.set_page(0)

    def go_to_date(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Go to date")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Choose a date:"))
        date_edit = QDateEdit(self.grid.selectedDate())
        date_edit.setDisplayFormat("dd MMM yyyy")
        date_edit.setCalendarPopup(True)
        date_edit.setMinimumDate(QDate(100, 1, 1))
        layout.addWidget(date_edit)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                  QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Go to date")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        date_edit.setFocus()
        if dialog.exec() == QDialog.DialogCode.Accepted:
            date = date_edit.date()
            self.grid.setSelectedDate(date)
            self.grid.setCurrentPage(date.year(), date.month())
            self.set_page(0)

    def ensure_on_screen(self):
        # Recover a window after an external monitor is disconnected. Keep the
        # title bar within reach even if part of the old geometry intersects.
        screen = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
        area = screen.availableGeometry()
        self.resize(min(self.width(), area.width()), min(self.height(), area.height()))
        self.move(max(area.left(), min(self.x(), area.right() - self.width() + 1)),
                  max(area.top(), min(self.y(), area.bottom() - self.height() + 1)))

    def reset_size(self):
        self.resize(334, 332)
        self.ensure_on_screen()
        self.save_state()

    def zoom_window(self, factor):
        area = (QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()).availableGeometry()
        frame_extra = self.frameGeometry().size() - self.size()
        max_width = area.width() - frame_extra.width()
        max_height = area.height() - frame_extra.height()
        factor = min(factor, max_width / self.width(), max_height / self.height())
        self.resize(max(self.minimumWidth(), round(self.width() * factor)),
                    max(self.minimumHeight(), round(self.height() * factor)))
        self.ensure_on_screen()
        self.save_state()

    def set_pinned(self, enabled):
        visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, enabled)
        if visible:
            self.show()
        if self._ready:
            self.save_state()

    def apply_theme(self):
        scale = getattr(self, "_ui_scale", 1.0)
        self.grid.ui_scale = scale
        px = lambda value: max(1, round(value * scale))
        for button in self.navigation_buttons:
            button.setFixedHeight(px(28))
            if button is not self.today_button:
                button.setFixedWidth(px(28))
        for button in (self.year_range_previous, self.year_range_next):
            button.setFixedSize(px(24), px(28))
        self.year_input.setFixedWidth(px(65))
        dark = self.appearance == "dark" or (self.appearance == "system" and
                QApplication.instance().styleHints().colorScheme() == Qt.ColorScheme.Dark)
        self.grid.dark = dark
        bg, fg, button, border = (("#20232b", "#f3f4f6", "#2c313c", "#414857") if dark else
                                  ("#fafbfc", "#242833", "#edf0f4", "#dce0e7"))
        self.setStyleSheet(f"""
            QWidget {{ background: {bg}; color: {fg}; font-size: {px(13)}px; }}
            QPushButton {{ background: {button}; border: 1px solid {border};
                border-radius: {px(6)}px; padding: {px(5)}px {px(10)}px; }}
            QPushButton:hover {{ border-color: #e26b53; }}
            QPushButton#heading {{ background: transparent; border: 1px solid transparent;
                font-size: {px(16)}px; font-weight: 600; padding: {px(3)}px {px(1)}px; }}
            QPushButton#heading:hover {{ background: {button}; border-color: {border}; }}
            QPushButton:checked {{ background: #e26b53; color: white; border-color: #e26b53; }}
            QPushButton#arrow {{ font-size: {px(24)}px; padding: 0px; }}
            QPushButton#choice {{ padding: {px(9)}px {px(2)}px; }}
            QLineEdit {{ border: 1px solid {border}; border-radius: {px(5)}px;
                padding: {px(4)}px; selection-background-color: #e26b53; }}
            QCalendarWidget QAbstractItemView {{ background: {bg}; color: {fg};
                selection-background-color: transparent; outline: none; border: none; }}
        """)
        self.grid.updateCells()

    def set_appearance(self, appearance):
        if appearance not in ("system", "light", "dark"):
            return
        self.appearance = appearance
        self.settings.setValue("appearance", appearance)
        self.settings.sync()
        scheme = {"system": Qt.ColorScheme.Unknown, "light": Qt.ColorScheme.Light,
                  "dark": Qt.ColorScheme.Dark}[appearance]
        QApplication.instance().styleHints().setColorScheme(scheme)
        self.apply_theme()

    def save_state(self):
        if not self._ready:
            return
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("pinned", self.pin.isChecked())
        self.settings.sync()

    def moveEvent(self, event):
        super().moveEvent(event)
        if self._ready:
            self.persist_timer.start(300)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        scale = max(0.85, min(4.0, self.width() / 334, self.height() / 332))
        if abs(scale - getattr(self, "_ui_scale", 1.0)) > 0.02:
            self._ui_scale = scale
            self.apply_theme()
        if self._ready:
            self.persist_timer.start(300)

    def closeEvent(self, event):
        self.save_state()
        event.ignore()
        self.hide()


def tray_icon(day):
    pix = QPixmap(48, 48)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("black"), 3))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(5, 9, 38, 34, 5, 5)
    painter.drawLine(5, 18, 43, 18)
    painter.drawLine(15, 5, 15, 12)
    painter.drawLine(33, 5, 33, 12)
    font = QFont()
    font.setPixelSize(23)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(QRect(5, 18, 38, 25), Qt.AlignmentFlag.AlignCenter, str(day))
    painter.end()
    pix.setDevicePixelRatio(2)
    icon = QIcon(pix)
    icon.setIsMask(True)
    return icon


class CalendarApp:
    def __init__(self, app, settings):
        self.app = app
        self.settings = settings
        self.login_service = LoginService()
        self.updater = UpdateChecker(app)
        self.updater.completed.connect(self.update_completed)
        self.release_url = ""
        self.window = CalendarWindow(settings)
        self.tray = QSystemTrayIcon(tray_icon(QDate.currentDate().day()), app)
        self.tray.setToolTip("Floating Calendar — click to show or hide")
        self.menu = QMenu()
        self.visibility_action = self.menu.addAction("Show Calendar", self.toggle_visibility)
        self.menu.addAction("Today", self.go_to_today)
        self.menu.addAction("Go to date…", self.go_to_date)
        self.menu.addSeparator()
        self.menu.addAction("Zoom in (⌘+)", lambda: self.zoom(1.1))
        self.menu.addAction("Zoom out (⌘−)", lambda: self.zoom(1 / 1.1))
        self.menu.addAction("Reset window size (⌘0)", self.reset_window_size)
        self.menu.addSeparator()
        pin_action = QAction("Pin on top", self.menu)
        pin_action.setCheckable(True)
        pin_action.setChecked(self.window.pin.isChecked())
        pin_action.toggled.connect(self.window.pin.setChecked)
        self.window.pin.toggled.connect(pin_action.setChecked)
        self.menu.addAction(pin_action)
        self.menu.addSeparator()
        appearance_menu = self.menu.addMenu("Appearance")
        self.appearance_group = QActionGroup(appearance_menu)
        self.appearance_group.setExclusive(True)
        for label, mode in (("System", "system"), ("Light", "light"), ("Dark", "dark")):
            action = appearance_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(mode == self.window.appearance)
            action.triggered.connect(lambda checked, m=mode: self.window.set_appearance(m) if checked else None)
            self.appearance_group.addAction(action)
        self.launch_action = self.menu.addAction("Launch at login")
        self.launch_action.setCheckable(True)
        self.launch_action.toggled.connect(self.set_launch_at_login)
        self.refresh_login_status()
        self.menu.addSeparator()
        self.check_updates_action = self.menu.addAction("Check for updates…", lambda: self.check_updates(True))
        self.auto_updates_action = self.menu.addAction("Automatically check for updates")
        self.auto_updates_action.setCheckable(True)
        self.auto_updates_action.setChecked(settings.value("auto_updates", True, type=bool))
        self.auto_updates_action.toggled.connect(self.set_auto_updates)
        self.release_action = self.menu.addAction("View available update…", self.open_release)
        self.release_action.setVisible(False)
        self.menu.addSeparator()
        self.menu.addAction("Buy me a coffee…", self.open_support)
        self.menu.addAction("About Floating Calendar", self.show_about)
        self.menu.addAction("Quit Floating Calendar", app.quit)
        # A permanently attached context menu intercepts left-click on macOS.
        # Open it only for a context activation so left-click toggles the window.
        self.tray.activated.connect(self.activated)
        self.tray.show()
        self.timer = QTimer(app)
        self.timer.timeout.connect(self.tick)
        self.timer.start(30_000)
        self.update_timer = QTimer(self.updater)
        self.update_timer.setInterval(12 * 60 * 60 * 1000)
        self.update_timer.timeout.connect(lambda: self.check_updates(False))
        self.startup_update_timer = QTimer(self.updater)
        self.startup_update_timer.setSingleShot(True)
        self.startup_update_timer.timeout.connect(lambda: self.check_updates(False))
        if self.auto_updates_action.isChecked():
            self.update_timer.start()
            self.startup_update_timer.start(5000)
        self.window.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.window.customContextMenuRequested.connect(lambda pos: self.show_menu(self.window.mapToGlobal(pos)))
        self.window.grid.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.window.grid.customContextMenuRequested.connect(lambda pos: self.show_menu(self.window.grid.mapToGlobal(pos)))
        self.app.aboutToQuit.connect(self.window.save_state)
        self.app.aboutToQuit.connect(self.updater.shutdown)

    def activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Context:
            self.show_menu(self.tray.geometry().bottomLeft())
        elif reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_visibility()

    def show_menu(self, position):
        self.visibility_action.setText("Hide Calendar" if self.window.isVisible() else "Show Calendar")
        self.refresh_login_status()
        self.menu.popup(position)

    def refresh_login_status(self):
        try:
            status = self.login_service.status()
        except (RuntimeError, ImportError):
            status = 3
        self.launch_action.blockSignals(True)
        self.launch_action.setChecked(status in (1, 2))
        self.launch_action.setText("Launch at login (approval needed)" if status == 2 else "Launch at login")
        self.launch_action.blockSignals(False)

    def set_launch_at_login(self, enabled):
        try:
            status = self.login_service.set_enabled(enabled)
        except RuntimeError as error:
            self.refresh_login_status()
            QMessageBox.warning(self.window, "Launch at login", str(error))
            return
        self.refresh_login_status()
        if status == 2:
            QMessageBox.information(self.window, "Launch at login",
                                    "Allow Floating Calendar in System Settings → General → Login Items & Extensions.")

    def set_auto_updates(self, enabled):
        self.settings.setValue("auto_updates", enabled)
        self.settings.sync()
        if enabled:
            self.update_timer.start()
            self.check_updates(False)
        else:
            self.update_timer.stop()
            self.startup_update_timer.stop()

    def check_updates(self, manual=False):
        self.check_updates_action.setEnabled(False)
        self.check_updates_action.setText("Checking for updates…")
        self.updater.check(manual)

    def update_completed(self, status, message, url):
        manual = self.updater.manual
        self.updater.manual = False
        self.check_updates_action.setEnabled(True)
        self.check_updates_action.setText("Check for updates…")
        if status != "error":
            self.release_url = url
            self.release_action.setVisible(status == "available")
        if status == "available":
            if manual:
                choice = QMessageBox.question(self.window, "Update available", message + "\n\nOpen the release page?",
                                              QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                if choice == QMessageBox.StandardButton.Yes:
                    self.open_release()
            else:
                self.tray.showMessage("Floating Calendar update available", message + " Open the right-click menu to view it.")
        elif manual:
            QMessageBox.information(self.window, "Check for updates", message)

    def open_release(self):
        if self.release_url:
            QDesktopServices.openUrl(QUrl(self.release_url))

    def toggle_visibility(self):
        if self.window.isVisible():
            self.window.hide()
        else:
            self.show()

    def go_to_today(self):
        self.window.show_today()
        self.show()

    def go_to_date(self):
        self.show()
        self.window.go_to_date()

    def zoom(self, factor):
        self.window.zoom_window(factor)
        self.show()

    def show_about(self):
        self.show()
        QMessageBox.about(self.window, "About Floating Calendar",
                          f"<h3>Floating Calendar</h3><p>Version {APP_VERSION}</p>"
                          "<p>A movable calendar for your Mac. Optional GitHub update checks.</p>"
                          "<p>Browse dates and week numbers, choose months and years, "
                          "and pin the window above other apps. No accounts or calendar connections.</p>"
                          "<p><b>Shortcuts</b><br>⌘+ / ⌘−: Zoom in / out<br>"
                          "⌘0: Original size<br>⌘T: Today<br>"
                          "Esc: Back to calendar, then hide<br>⌘Q: Quit</p>"
                          f'<p><a href="{SUPPORT_URL}">Buy me a coffee via PayPal</a></p>')

    def open_support(self):
        QDesktopServices.openUrl(QUrl(SUPPORT_URL))

    def reset_window_size(self):
        self.window.reset_size()
        self.show()

    def show(self):
        self.tick()
        self.window.ensure_on_screen()
        if self.window.isMinimized():
            self.window.showNormal()
        self.window.show()
        self.window.raise_()
        self.window.activateWindow()

    def tick(self):
        today = QDate.currentDate()
        old = self.window.grid.today
        if old != today:
            # Follow midnight only when the user was viewing the old current month.
            following = (self.window.grid.yearShown(), self.window.grid.monthShown()) == (old.year(), old.month())
            self.window.grid.today = today
            self.window.grid.updateCells()
            self.tray.setIcon(tray_icon(today.day()))
            if following:
                self.window.show_today()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Floating Calendar")
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("LocalTools")
    app.setQuitOnLastWindowClosed(False)
    app.setFont(QFont(".AppleSystemUIFont", 13))

    # Reopening the .app reveals the existing instance instead of adding icons.
    name = f"local.floating-calendar.{os.getuid()}"
    probe = QLocalSocket()
    probe.connectToServer(name)
    if probe.waitForConnected(200):
        probe.write(b"show")
        probe.waitForBytesWritten(500)
        return 0
    QLocalServer.removeServer(name)
    server = QLocalServer(app)
    if not server.listen(name):
        raise RuntimeError(server.errorString())
    controller = CalendarApp(app, QSettings())
    # Alfred/Finder normally reopen the existing process using a 'rapp' Apple
    # event. The socket below only covers launches that start another process.
    controller.reopen_handler = install_reopen_handler(controller.show)

    def incoming():
        while server.hasPendingConnections():
            connection = server.nextPendingConnection()
            controller.show()
            connection.disconnectFromServer()
            connection.deleteLater()

    server.newConnection.connect(incoming)
    controller.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
