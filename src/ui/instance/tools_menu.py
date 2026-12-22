"""
Copyright (c) Cutleast
"""

from typing import TYPE_CHECKING, Optional

from cutleast_core_lib.ui.utilities.icon_provider import IconProvider
from cutleast_core_lib.ui.widgets.menu import Menu
from mod_manager_lib.core.instance.tool import Tool
from PySide6.QtGui import QAction, QCursor

if TYPE_CHECKING:
    from .tools_widget import ToolsWidget


class ToolsMenu(Menu):
    """
    Contextmenu for ToolsWidget.
    """

    __parent: ToolsWidget

    __uncheck_action: QAction
    __check_action: QAction
    __open_modpage_action: QAction
    __open_in_explorer_action: QAction

    def __init__(self, parent: ToolsWidget) -> None:
        """
        Args:
            parent (ToolsWidget): The widget this menu belongs to.
        """

        super().__init__()

        self.__parent = parent

        self.__init_item_actions()
        self.__init_open_actions()

    def __init_item_actions(self) -> None:
        expand_all_action: QAction = self.addAction(self.tr("Expand all"))
        IconProvider.bind_qta_icon(
            expand_all_action, expand_all_action.setIcon, "mdi6.arrow-expand-vertical"
        )
        expand_all_action.triggered.connect(self.__parent.expandAll)

        collapse_all_action: QAction = self.addAction(self.tr("Collapse all"))
        IconProvider.bind_qta_icon(
            collapse_all_action,
            collapse_all_action.setIcon,
            "mdi6.arrow-collapse-vertical",
        )
        collapse_all_action.triggered.connect(self.__parent.collapseAll)

        self.__uncheck_action = self.addAction(self.tr("Exclude selected tool(s)"))
        IconProvider.bind_qta_icon(
            self.__uncheck_action, self.__uncheck_action.setIcon, "mdi6.close"
        )
        self.__uncheck_action.triggered.connect(self.__parent.uncheck_selected)

        self.__check_action = self.addAction(self.tr("Include selected tool(s)"))
        IconProvider.bind_qta_icon(
            self.__check_action, self.__check_action.setIcon, "mdi6.check"
        )
        self.__check_action.triggered.connect(self.__parent.check_selected)

        self.addSeparator()

    def __init_open_actions(self) -> None:
        self.__open_modpage_action = self.addAction(
            self.tr("Open mod page on Nexus Mods...")
        )
        IconProvider.bind_icon(
            self.__open_modpage_action, self.__open_modpage_action.setIcon, "nexus_mods"
        )
        self.__open_modpage_action.triggered.connect(self.__parent.open_modpage)

        self.__open_in_explorer_action = self.addAction(self.tr("Open in Explorer..."))
        IconProvider.bind_qta_icon(
            self.__open_in_explorer_action,
            self.__open_in_explorer_action.setIcon,
            "mdi6.folder",
        )
        self.__open_in_explorer_action.triggered.connect(self.__parent.open_in_explorer)

    def open(self) -> None:
        """
        Opens the context menu at the current cursor position.
        """

        current_item: Optional[Tool] = self.__parent.get_current_item()

        self.__uncheck_action.setVisible(
            current_item is not None and not current_item.is_in_game_dir
        )
        self.__check_action.setVisible(
            current_item is not None and not current_item.is_in_game_dir
        )
        self.__open_modpage_action.setVisible(
            current_item is not None
            and current_item.mod is not None
            and current_item.mod.get_modpage_url() is not None
        )
        self.__open_in_explorer_action.setVisible(current_item is not None)

        self.exec(QCursor.pos())
