"""
Copyright (c) Cutleast
"""

from typing import override

from cutleast_core_lib.ui.settings.settings_page import SettingsPage
from cutleast_core_lib.ui.utilities.icon_provider import IconProvider
from cutleast_core_lib.ui.widgets.link_button import LinkButton
from cutleast_core_lib.ui.widgets.spin_box import SpinBox
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from core.config.app_config import AppConfig


class MigrationSettings(SettingsPage[AppConfig]):
    """
    Page for migration settings.
    """

    HARDLINKS_URL: str = (
        "https://github.com/Cutleast/Mod-Manager-Migrator/blob/main/Hardlinks.md"
    )
    """URL to Hardlinks.md file on GitHub."""

    __glayout: QGridLayout

    __use_hardlinks_box: QCheckBox
    __replace_when_merge_box: QCheckBox
    __activate_dst_instance_box: QCheckBox
    __modname_limit_box: SpinBox

    @override
    def _init_ui(self) -> None:
        scroll_widget = QWidget()
        self.setWidget(scroll_widget)

        vlayout = QVBoxLayout()
        vlayout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll_widget.setLayout(vlayout)

        migration_group = QGroupBox(self.tr("Migration Settings"))
        vlayout.addWidget(migration_group)

        self.__glayout = QGridLayout()
        migration_group.setLayout(self.__glayout)

        self.__init_hardlinks_setting()
        self.__init_replace_setting()
        self.__init_activate_setting()
        self.__init_modname_limit_setting()

        self.__use_hardlinks_box.checkStateChanged.connect(
            lambda _: self.changed_signal.emit()
        )
        self.__replace_when_merge_box.checkStateChanged.connect(
            lambda _: self.changed_signal.emit()
        )
        self.__activate_dst_instance_box.checkStateChanged.connect(
            lambda _: self.changed_signal.emit()
        )
        self.__modname_limit_box.valueChanged.connect(
            lambda _: self.changed_signal.emit()
        )

    def __init_hardlinks_setting(self) -> None:
        self.__glayout.addWidget(QLabel(self.tr("Use hardlinks if possible:")), 0, 0)

        hlayout = QHBoxLayout()
        self.__glayout.addLayout(hlayout, 0, 1)

        self.__use_hardlinks_box = QCheckBox()
        self.__use_hardlinks_box.setChecked(self._config.use_hardlinks)
        hlayout.addWidget(self.__use_hardlinks_box)

        hlayout.addStretch()

        hardlinks_help_button = LinkButton(
            url=MigrationSettings.HARDLINKS_URL,
            display_text=self.tr("What are hardlinks?"),
        )
        IconProvider.bind_qta_icon(
            hardlinks_help_button, hardlinks_help_button.setIcon, "mdi6.information"
        )
        hlayout.addWidget(hardlinks_help_button)

    def __init_replace_setting(self) -> None:
        self.__glayout.addWidget(
            QLabel(self.tr("Replace existing files when merging instances:")), 1, 0
        )

        self.__replace_when_merge_box = QCheckBox()
        self.__replace_when_merge_box.setChecked(self._config.replace_when_merge)
        self.__glayout.addWidget(self.__replace_when_merge_box, 1, 1)

    def __init_activate_setting(self) -> None:
        activate_dst_instance_label = QLabel(
            self.tr(
                "Activate destination instance after migration "
                "if supported by the destination mod manager:"
            )
        )
        activate_dst_instance_label.setWordWrap(True)
        self.__glayout.addWidget(activate_dst_instance_label, 2, 0)

        self.__activate_dst_instance_box = QCheckBox()
        self.__activate_dst_instance_box.setChecked(self._config.activate_new_instance)
        self.__glayout.addWidget(self.__activate_dst_instance_box, 2, 1)

    def __init_modname_limit_setting(self) -> None:
        modname_limit_label = QLabel(
            self.tr(
                "Character limit for mod names (strongly recommended when migrating to "
                "MO2):"
            )
        )
        modname_limit_label.setWordWrap(True)
        self.__glayout.addWidget(modname_limit_label, 3, 0)

        self.__modname_limit_box = SpinBox()
        self.__modname_limit_box.installEventFilter(self)
        self.__modname_limit_box.setRange(-1, 255)
        self.__modname_limit_box.setValue(self._config.modname_limit)
        self.__glayout.addWidget(self.__modname_limit_box, 3, 1)

    @override
    def validate(self) -> None:
        # The input widgets only allow valid values
        pass

    @override
    def apply(self) -> None:
        with self._config_manager.edit():
            self._config.use_hardlinks = self.__use_hardlinks_box.isChecked()
            self._config.replace_when_merge = self.__replace_when_merge_box.isChecked()
            self._config.activate_new_instance = (
                self.__activate_dst_instance_box.isChecked()
            )
            self._config.modname_limit = self.__modname_limit_box.value()
