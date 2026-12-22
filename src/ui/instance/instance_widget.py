"""
Copyright (c) Cutleast
"""

from typing import override

from cutleast_core_lib.ui.utilities.icon_provider import IconProvider
from cutleast_core_lib.ui.widgets.tab_widget import TabWidget
from mod_manager_lib.core.instance.instance import Instance
from mod_manager_lib.core.instance.mod import Mod
from mod_manager_lib.core.instance.tool import Tool
from PySide6.QtCore import QSize

from .modlist_widget import ModlistWidget
from .tools_widget import ToolsWidget


class InstanceWidget(TabWidget):
    """
    A tab widget displaying two tabs: modlist and tools.
    """

    __modlist_tab: ModlistWidget
    __tools_tab: ToolsWidget

    @override
    def __init__(self) -> None:
        super().__init__()

        self.__modlist_tab = ModlistWidget()
        self.__tools_tab = ToolsWidget()

        self.addTab(self.__modlist_tab, self.tr("Modlist"))
        IconProvider.bind_qta_icon(
            self.__modlist_tab,
            lambda icon: self.setTabIcon(0, icon),
            "mdi6.format-list-checks",
        )
        self.addTab(self.__tools_tab, self.tr("Tools"))
        IconProvider.bind_qta_icon(
            self.__tools_tab, lambda icon: self.setTabIcon(1, icon), "mdi6.tools"
        )
        self.setIconSize(QSize(24, 24))

    def display_modinstance(self, instance: Instance) -> None:
        """
        Displays a mod instance.

        Args:
            instance (Instance): The instance to display.
        """

        self.__modlist_tab.display_modinstance(instance)
        self.__tools_tab.display_modinstance(instance)

    @property
    def checked_mods(self) -> list[Mod]:
        """
        A list of currently checked mods.
        """

        return self.__modlist_tab.checked_mods

    @property
    def checked_tools(self) -> list[Tool]:
        """
        A list of currently checked tools.
        """

        return self.__tools_tab.checked_tools
