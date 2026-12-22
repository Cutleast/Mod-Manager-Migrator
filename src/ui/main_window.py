"""
Copyright (c) Cutleast
"""

import logging
from typing import override

from cutleast_core_lib.core.config.manager import ConfigManager
from cutleast_core_lib.core.utilities.path_limit_fixer import PathLimitFixer
from cutleast_core_lib.core.utilities.updater import Updater
from cutleast_core_lib.ui.alerts.button import AlertButton
from cutleast_core_lib.ui.alerts.widget import AlertWidget
from cutleast_core_lib.ui.utilities.icon_provider import IconProvider
from cutleast_core_lib.ui.utilities.state_manager import WidgetStateManager
from cutleast_core_lib.ui.utilities.window_manager import WindowManager
from cutleast_core_lib.ui.widgets.extended_main_window import ExtendedMainWindow
from cutleast_core_lib.ui.widgets.link_button import LinkButton
from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QMessageBox

from core.config.app_config import AppConfig
from licenses import LICENSES

from .main_widget import MainWidget
from .menubar import MenuBar
from .settings.settings_dialog import SettingsDialog
from .statusbar import StatusBar
from .widgets.about_dialog import AboutDialog


class MainWindow(ExtendedMainWindow):
    """
    Main window of the application.
    """

    KOFI_URL: str = "https://ko-fi.com/cutleast"
    """URL to Ko-fi page."""

    __app_config_manager: ConfigManager[AppConfig]
    __app_config: AppConfig

    __menu_bar: MenuBar
    __alert_button: AlertButton
    __alerts_window: AlertWidget
    __ko_fi_button: LinkButton
    __main_widget: MainWidget
    __status_bar: StatusBar

    log: logging.Logger = logging.getLogger("MainWindow")

    def __init__(self, app_config_manager: ConfigManager[AppConfig]) -> None:
        """
        Args:
            app_config_manager (ConfigManager[AppConfig]):
                Manager for the application configuration.
        """

        super().__init__()

        self.__app_config_manager = app_config_manager
        self.__app_config = app_config_manager.config

        self.__init_ui()

        # Creating the main widget processes pending native events, which would reset a
        # size that was set before.
        self.resize(1300, 800)

        self.__menu_bar.settings_signal.connect(self.__open_settings)
        self.__menu_bar.updater_signal.connect(self.__check_for_updates)
        self.__menu_bar.fix_path_limit_signal.connect(self.__fix_path_limit)
        self.__menu_bar.about_signal.connect(self.__show_about)
        self.__menu_bar.about_qt_signal.connect(self.__show_about_qt)
        self.__menu_bar.exit_signal.connect(self.close)
        self.__alert_button.clicked.connect(self.__open_alerts_window)

        self.__app_config_manager.saved.connect(self.__on_config_saved)

    def __init_ui(self) -> None:
        self.__init_menu_bar()
        self.__init_title_bar()
        self.__init_main_widget()
        self.__init_status_bar()

    def __init_menu_bar(self) -> None:
        self.__menu_bar = MenuBar()
        self.setMenuBar(self.__menu_bar)

    def __init_title_bar(self) -> None:
        self.__alert_button = AlertButton()
        self.__alert_button.setProperty("transparent", True)
        self.titleBar().addWidget(self.__alert_button)

        self.__alerts_window = AlertWidget()
        self.__alerts_window.setWindowTitle(self.tr("Current alerts"))
        self.__alerts_window.resize(1200, 600)
        WidgetStateManager.get().register_geometry("alerts_window", self.__alerts_window)

        self.__ko_fi_button = LinkButton(
            MainWindow.KOFI_URL,
            "",
            IconProvider.get_icon("ko-fi", set_colors=False),
        )
        self.__ko_fi_button.setProperty("transparent", True)
        self.titleBar().addWidget(self.__ko_fi_button)

    def __init_main_widget(self) -> None:
        self.__main_widget = MainWidget(self.__app_config)
        self.setCentralWidget(self.__main_widget)

    def __init_status_bar(self) -> None:
        self.__status_bar = StatusBar()
        self.__status_bar.set_log_visible(self.__app_config.log_visible)
        self.setStatusBar(self.__status_bar)

    def __on_config_saved(self) -> None:
        self.__status_bar.set_log_visible(self.__app_config.log_visible)

    @override
    def show(self) -> None:
        super().show()

        self.__detect_path_limit()

        # The updater is initialized after the main window
        self.__menu_bar.set_update_action_visible(Updater.has_instance())

    def __open_settings(self) -> None:
        SettingsDialog(self.__app_config_manager).exec()

    def __check_for_updates(self) -> None:
        upd = Updater.get()
        if upd.is_update_available():
            upd.run()
        else:
            messagebox = QMessageBox(self)
            messagebox.setWindowTitle(self.tr("No Updates Available"))
            messagebox.setText(self.tr("There are no updates available."))
            messagebox.setTextFormat(Qt.TextFormat.RichText)
            messagebox.setIcon(QMessageBox.Icon.Information)
            messagebox.exec()

    def __show_about(self) -> None:
        AboutDialog(app_license="", licenses=LICENSES, parent=self).exec()

    def __show_about_qt(self) -> None:
        QMessageBox.aboutQt(self, self.tr("About Qt"))

    def __detect_path_limit(self) -> None:
        """
        Detects if the NTFS path length limit is enabled and asks if the user wants to
        disable it.
        """

        path_limit_enabled: bool = PathLimitFixer.is_path_limit_enabled()
        self.log.info(f"Path length limit enabled: {path_limit_enabled}")

        if path_limit_enabled:
            reply = QMessageBox.question(
                self,
                self.tr("Path Limit Enabled"),
                self.tr(
                    "The NTFS path length limit is enabled and paths longer than 255 "
                    "characters will cause issues. Would you like to disable it "
                    "(admin rights may be required)? "
                    "A reboot is required for this to take effect."
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if reply == QMessageBox.StandardButton.Yes:
                self.__fix_path_limit()

    def __fix_path_limit(self) -> None:
        from app import App

        PathLimitFixer.disable_path_limit(App.get().res_path)

    def __open_alerts_window(self) -> None:
        WindowManager.get().show(self.__alerts_window, delete_on_close=False)

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        if not WindowManager.get().close_all():
            event.ignore()
            return

        super().closeEvent(event)
