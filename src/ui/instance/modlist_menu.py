"""
Copyright (c) Cutleast
"""

from typing import TYPE_CHECKING, Optional

from cutleast_core_lib.ui.utilities.icon_provider import IconProvider
from cutleast_core_lib.ui.widgets.menu import Menu
from mod_manager_lib.core.instance.mod import Mod
from PySide6.QtGui import QAction, QCursor

if TYPE_CHECKING:
    from .modlist_widget import ModlistWidget


class ModlistMenu(Menu):
    """
    Contextmenu for ModlistWidget.
    """

    __parent: ModlistWidget

    __exclude_action: QAction
    __include_action: QAction
    __open_modpage_action: QAction
    __open_in_explorer_action: QAction

    def __init__(self, parent: ModlistWidget) -> None:
        """
        Args:
            parent (ModlistWidget): The widget this menu belongs to.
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

        self.addSeparator()

        self.__exclude_action = self.addAction(
            self.tr("Exclude selected mod(s) from migration")
        )
        IconProvider.bind_qta_icon(
            self.__exclude_action, self.__exclude_action.setIcon, "mdi6.close"
        )
        self.__exclude_action.triggered.connect(self.__parent.exclude_selected)

        self.__include_action = self.addAction(
            self.tr("Include selected mod(s) in migration")
        )
        IconProvider.bind_qta_icon(
            self.__include_action, self.__include_action.setIcon, "mdi6.check"
        )
        self.__include_action.triggered.connect(self.__parent.include_selected)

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

        current_item: Optional[Mod] = self.__parent.get_current_item()

        if current_item is not None:
            self.__open_modpage_action.setVisible(
                current_item.get_modpage_url() is not None
            )
        else:
            self.__open_modpage_action.setVisible(False)

        self.__exclude_action.setVisible(current_item is not None)
        self.__include_action.setVisible(current_item is not None)
        self.__open_in_explorer_action.setVisible(current_item is not None)

        self.exec(QCursor.pos())
