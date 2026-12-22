"""
Copyright (c) Cutleast
"""

from pathlib import Path
from typing import Any, Optional, cast

import pytest
from cutleast_core_lib.test.utils import Utils
from cutleast_core_lib.ui.widgets.browse_edit import BrowseLineEdit
from cutleast_core_lib.ui.widgets.enum_placeholder_dropdown import (
    EnumPlaceholderDropdown,
)
from cutleast_core_lib.ui.widgets.placeholder_dropdown import PlaceholderDropdown
from cutleast_core_lib.ui.widgets.tab_widget import TabWidget
from mod_manager_lib.core.game import Game
from mod_manager_lib.core.game_service import GameService
from mod_manager_lib.core.instance.instance import Instance
from mod_manager_lib.core.mod_manager.apis import ModManagerApi
from mod_manager_lib.core.mod_manager.instance_info import InstanceInfo
from mod_manager_lib.core.mod_manager.modorganizer.instance_info import (
    MO2InstanceInfo,
)
from mod_manager_lib.core.mod_manager.service import ModManagerService
from mod_manager_lib.core.mod_manager.vortex.api import Vortex
from mod_manager_lib.core.mod_manager.vortex.profile_info import ProfileInfo
from mod_manager_lib.ui.instance_creator.base_creator_widget import BaseCreatorWidget
from mod_manager_lib.ui.instance_creator.instance_creator_widget import (
    InstanceCreatorWidget,
)
from mod_manager_lib.ui.instance_creator.vortex_creator_widget import (
    VortexCreatorWidget,
)
from mod_manager_lib.ui.instance_selector.base_selector_widget import BaseSelectorWidget
from mod_manager_lib.ui.instance_selector.instance_selector_widget import (
    InstanceSelectorWidget,
)
from mod_manager_lib.ui.instance_selector.modorganizer_selector_widget import (
    ModOrganizerSelectorWidget,
)
from mod_manager_lib.ui.instance_selector.vortex_selector_widget import (
    VortexSelectorWidget,
)
from pyfakefs.fake_filesystem import FakeFilesystem
from PySide6.QtWidgets import QComboBox, QLineEdit, QPushButton
from pytestqt.qtbot import QtBot
from setup.mock_plyvel import MockPlyvelDB

from core.config.app_config import AppConfig
from tests.base_test import BaseTest
from ui.migrator.migrator_widget import MigratorWidget


class TestMigratorWidget(BaseTest):
    """
    Tests `ui.migrator.migrator_widget.MigratorWidget`.
    """

    GAME_DROPDOWN: tuple[str, type[PlaceholderDropdown]] = (
        "game_dropdown",
        PlaceholderDropdown,
    )
    """Identifier for accessing the private game_dropdown field."""

    SRC_SELECTOR: tuple[str, type[InstanceSelectorWidget]] = (
        "src_selector",
        InstanceSelectorWidget,
    )
    """Identifier for accessing the private src_selector field."""

    MOD_MANAGER_DROPDOWN: tuple[str, type[EnumPlaceholderDropdown[ModManagerApi]]] = (
        "mod_manager_dropdown",
        EnumPlaceholderDropdown[ModManagerApi],
    )
    """
    Identifier for accessing the private mod_manager_dropdown field of InstanceSelector
    and InstanceCreator.
    """

    MOD_MANAGER_SELECTORS: tuple[str, type[dict[ModManagerApi, BaseSelectorWidget]]] = (
        "mod_managers",
        dict,
    )
    """Identifier for accessing the private mod_managers field of InstanceSelector."""

    LOAD_SRC_BUTTON: tuple[str, type[QPushButton]] = ("load_src_button", QPushButton)
    """Identifier for accessing the private load_src_button field."""

    DST_INSTANCE_TAB: tuple[str, type[TabWidget]] = ("dst_instance_tab", TabWidget)
    """Identifier for accessing the private dst_instance_tab field."""

    DST_CREATOR: tuple[str, type[InstanceCreatorWidget]] = (
        "dst_creator",
        InstanceCreatorWidget,
    )
    """Identifier for accessing the private dst_creator field."""

    MOD_MANAGER_CREATORS: tuple[str, type[dict[ModManagerApi, BaseCreatorWidget]]] = (
        "mod_managers",
        dict,
    )
    """Identifier for accessing the private mod_managers field of InstanceCreator."""

    DST_SELECTOR: tuple[str, type[InstanceSelectorWidget]] = (
        "dst_selector",
        InstanceSelectorWidget,
    )
    """Identifier for accessing the private dst_selector field."""

    MIGRATE_BUTTON: tuple[str, type[QPushButton]] = ("migrate_button", QPushButton)
    """Identifier for accessing the private migrate_button field."""

    @pytest.fixture
    def widget(self, app_config: AppConfig, qtbot: QtBot) -> MigratorWidget:
        """
        Creates an instance of the MigratorWidget to test.

        Returns:
            MigratorWidget: A new MigratorWidget instance
        """

        return MigratorWidget(app_config)

    def test_initial_state(self, widget: MigratorWidget) -> None:
        """
        Tests the initial state of the MigratorWidget.

        Args:
            widget (MigratorWidget): MigratorWidget instance
        """

        # given
        game_dropdown: PlaceholderDropdown = Utils.get_private_field(
            widget, *TestMigratorWidget.GAME_DROPDOWN
        )
        src_selector: InstanceSelectorWidget = Utils.get_private_field(
            widget, *TestMigratorWidget.SRC_SELECTOR
        )
        load_src_button: QPushButton = Utils.get_private_field(
            widget, *TestMigratorWidget.LOAD_SRC_BUTTON
        )
        dst_instance_tab: TabWidget = Utils.get_private_field(
            widget, *TestMigratorWidget.DST_INSTANCE_TAB
        )
        migrate_button: QPushButton = Utils.get_private_field(
            widget, *TestMigratorWidget.MIGRATE_BUTTON
        )

        # then
        assert game_dropdown.currentIndex() == -1
        assert game_dropdown.isEnabled()
        assert game_dropdown.count() == len(GameService.get_supported_games())
        assert widget.get_selected_game() is None
        assert not src_selector.isEnabled()
        assert src_selector.get_cur_mod_manager() is None
        assert src_selector.get_cur_instance_data() is None
        assert not load_src_button.isEnabled()

        assert not dst_instance_tab.isEnabled()
        assert dst_instance_tab.currentIndex() == 0
        assert not migrate_button.isEnabled()

    def test_select_src_instance(
        self,
        widget: MigratorWidget,
        test_fs: FakeFilesystem,
        instance: Instance,
        qtbot: QtBot,
    ) -> None:
        """
        Tests the selection of a game, source mod manager and instance.
        """

        # given
        skyrimse: Game = GameService.get_game_by_id("skyrimse")
        game_dropdown: PlaceholderDropdown = Utils.get_private_field(
            widget, *TestMigratorWidget.GAME_DROPDOWN
        )
        src_selector: InstanceSelectorWidget = Utils.get_private_field(
            widget, *TestMigratorWidget.SRC_SELECTOR
        )
        src_mod_manager_dropdown: EnumPlaceholderDropdown[ModManagerApi] = (
            Utils.get_private_field(
                src_selector, *TestMigratorWidget.MOD_MANAGER_DROPDOWN
            )
        )
        src_mod_managers: dict[ModManagerApi, BaseSelectorWidget] = (
            Utils.get_private_field(
                src_selector, *TestMigratorWidget.MOD_MANAGER_SELECTORS
            )
        )
        load_src_button: QPushButton = Utils.get_private_field(
            widget, *TestMigratorWidget.LOAD_SRC_BUTTON
        )
        dst_creator: InstanceCreatorWidget = Utils.get_private_field(
            widget, *TestMigratorWidget.DST_CREATOR
        )

        # when
        game_dropdown.setCurrentText(skyrimse.display_name)

        # then
        assert widget.get_selected_game() is skyrimse
        assert src_mod_manager_dropdown.isEnabled()
        assert not dst_creator.isEnabled()

        # when
        src_mod_manager_dropdown.setCurrentValue(ModManagerApi.ModOrganizer)

        # then
        cur_mod_manager: Optional[ModManagerApi] = src_selector.get_cur_mod_manager()
        assert cur_mod_manager == ModManagerApi.ModOrganizer

        # when
        mo2_selector_widget: BaseSelectorWidget = src_mod_managers[cur_mod_manager]

        # then
        assert isinstance(mo2_selector_widget, ModOrganizerSelectorWidget)

        # when
        Utils.get_private_field(
            mo2_selector_widget, "instance_dropdown", QComboBox
        ).setCurrentText("Portable")
        Utils.get_private_field(
            mo2_selector_widget, "portable_path_entry", BrowseLineEdit
        ).setText("C:\\Modding\\Test Instance")
        Utils.get_private_field(
            mo2_selector_widget, "profile_dropdown", QComboBox
        ).setCurrentText("Default")

        # then
        assert load_src_button.isEnabled()

        # when
        with qtbot.waitSignal(widget.src_selected, timeout=10_000) as signal:
            load_src_button.click()

        # then
        assert signal.args is not None
        src_instance: Optional[Any] = signal.args[0]
        assert isinstance(src_instance, Instance)
        assert src_instance.mods == instance.mods
        assert not load_src_button.isEnabled()
        assert dst_creator.isEnabled()

        # when
        src_instance = widget.get_src_instance()
        src_instance_info: Optional[InstanceInfo] = widget.get_src_instance_info()

        # then
        assert src_instance is not None
        assert isinstance(src_instance_info, MO2InstanceInfo)
        assert src_instance_info == MO2InstanceInfo(
            display_name="Portable",
            game=skyrimse,
            profile="Default",
            is_global=False,
            base_folder=Path("C:\\Modding\\Test Instance"),
            mods_folder=Path("C:\\Modding\\Test Instance\\mods"),
            profiles_folder=Path("C:\\Modding\\Test Instance\\profiles"),
        )

    def test_change_src_instance(
        self,
        widget: MigratorWidget,
        test_fs: FakeFilesystem,
        full_vortex_db: MockPlyvelDB,
        vortex_profile_info: ProfileInfo,
        instance: Instance,
        qtbot: QtBot,
    ) -> None:
        """
        Tests the selection of another instance after loading the first one.
        """

        self.test_select_src_instance(widget, test_fs, instance, qtbot)

        # given
        skyrimse: Game = GameService.get_game_by_id("skyrimse")
        game_dropdown: PlaceholderDropdown = Utils.get_private_field(
            widget, *TestMigratorWidget.GAME_DROPDOWN
        )
        src_selector: InstanceSelectorWidget = Utils.get_private_field(
            widget, *TestMigratorWidget.SRC_SELECTOR
        )
        src_mod_manager_dropdown: QComboBox = Utils.get_private_field(
            src_selector, *TestMigratorWidget.MOD_MANAGER_DROPDOWN
        )
        src_mod_managers: dict[ModManagerApi, BaseSelectorWidget] = (
            Utils.get_private_field(
                src_selector, *TestMigratorWidget.MOD_MANAGER_SELECTORS
            )
        )
        vortex: Vortex = cast(
            Vortex, ModManagerService.get_mod_manager(ModManagerApi.Vortex)
        )
        vortex.db_path.mkdir(parents=True, exist_ok=True)
        load_src_button: QPushButton = Utils.get_private_field(
            widget, *TestMigratorWidget.LOAD_SRC_BUTTON
        )

        # when
        game_dropdown.setCurrentIndex(-1)  # unselect game

        # then
        assert widget.get_selected_game() is None
        assert widget.get_src_instance() is None
        assert widget.get_src_instance_info() is None
        assert not src_mod_manager_dropdown.isEnabled()
        assert src_mod_manager_dropdown.currentIndex() == -1
        assert not src_selector.isEnabled()
        assert not load_src_button.isEnabled()

        # when
        game_dropdown.setCurrentText(skyrimse.display_name)

        # then
        assert src_mod_manager_dropdown.isEnabled()

        # when
        src_mod_manager_dropdown.setCurrentText(ModManagerApi.Vortex.value)

        # then
        cur_mod_manager: Optional[ModManagerApi] = src_selector.get_cur_mod_manager()
        assert cur_mod_manager == ModManagerApi.Vortex

        # when
        vortex_selector_widget: BaseSelectorWidget = src_mod_managers[cur_mod_manager]

        # then
        assert isinstance(vortex_selector_widget, VortexSelectorWidget)

        # when
        profile_dropdown: PlaceholderDropdown = Utils.get_private_field(
            vortex_selector_widget, "profile_dropdown", PlaceholderDropdown
        )

        # then
        assert profile_dropdown.count() == 2
        assert profile_dropdown.itemText(1) == vortex_profile_info.display_name

        # when
        profile_dropdown.setCurrentIndex(1)

        # then
        assert load_src_button.isEnabled()

        # when
        with qtbot.waitSignal(widget.src_selected, timeout=10_000) as signal:
            load_src_button.click()

        # then
        assert signal.args is not None
        src_instance: Optional[Any] = signal.args[0]
        assert isinstance(src_instance, Instance)

        # when
        src_instance = widget.get_src_instance()
        src_instance_info: Optional[InstanceInfo] = widget.get_src_instance_info()

        # then
        assert src_instance is not None
        assert isinstance(src_instance_info, ProfileInfo)
        assert src_instance_info == vortex_profile_info

    def test_create_dst_instance(
        self,
        widget: MigratorWidget,
        test_fs: FakeFilesystem,
        ready_vortex_db: MockPlyvelDB,
        instance: Instance,
        qtbot: QtBot,
    ) -> None:
        """
        Tests the creation of the destination instance after loading the source instance.
        """

        self.test_select_src_instance(widget, test_fs, instance, qtbot)

        # given
        dst_instance_tab: TabWidget = Utils.get_private_field(
            widget, *TestMigratorWidget.DST_INSTANCE_TAB
        )
        dst_creator: InstanceCreatorWidget = Utils.get_private_field(
            widget, *TestMigratorWidget.DST_CREATOR
        )
        dst_mod_manager_dropdown: EnumPlaceholderDropdown[ModManagerApi] = (
            Utils.get_private_field(
                dst_creator, *TestMigratorWidget.MOD_MANAGER_DROPDOWN
            )
        )
        dst_mod_managers: dict[ModManagerApi, BaseCreatorWidget] = (
            Utils.get_private_field(
                dst_creator, *TestMigratorWidget.MOD_MANAGER_CREATORS
            )
        )
        vortex: Vortex = cast(
            Vortex, ModManagerService.get_mod_manager(ModManagerApi.Vortex)
        )
        vortex.db_path.mkdir(parents=True, exist_ok=True)
        migrate_button: QPushButton = Utils.get_private_field(
            widget, *TestMigratorWidget.MIGRATE_BUTTON
        )

        # then
        assert dst_instance_tab.isEnabled()
        assert dst_creator.get_selected_mod_manager() is None
        assert not migrate_button.isEnabled()

        # when
        dst_mod_manager_dropdown.setCurrentValue(ModManagerApi.Vortex)

        # then
        assert dst_creator.get_selected_mod_manager() == ModManagerApi.Vortex

        # when
        vortex_creator_widget: BaseCreatorWidget = dst_mod_managers[ModManagerApi.Vortex]

        # then
        assert isinstance(vortex_creator_widget, VortexCreatorWidget)

        # when
        Utils.get_private_field(
            vortex_creator_widget, "profile_name_entry", QLineEdit
        ).setText("test")

        # then
        assert vortex_creator_widget.validate()
        assert migrate_button.isEnabled()

        # when
        profile: ProfileInfo = vortex_creator_widget.get_instance(
            GameService.get_game_by_id("skyrimse")
        )

        # then
        assert profile.display_name.startswith("test")

        # when/then
        with qtbot.waitSignal(widget.migration_started):
            migrate_button.click()

    def test_dst_instance_tab(
        self,
        widget: MigratorWidget,
        test_fs: FakeFilesystem,
        full_vortex_db: MockPlyvelDB,
        instance: Instance,
        qtbot: QtBot,
    ) -> None:
        """
        Tests the switching between the destination instance creator and selector.
        """

        self.test_select_src_instance(widget, test_fs, instance, qtbot)

        # given
        skyrimse: Game = GameService.get_game_by_id("skyrimse")
        dst_instance_tab: TabWidget = Utils.get_private_field(
            widget, *TestMigratorWidget.DST_INSTANCE_TAB
        )
        dst_creator: InstanceCreatorWidget = Utils.get_private_field(
            widget, *TestMigratorWidget.DST_CREATOR
        )
        dst_selector: InstanceSelectorWidget = Utils.get_private_field(
            widget, *TestMigratorWidget.DST_SELECTOR
        )
        creator_mod_manager_dropdown: EnumPlaceholderDropdown[ModManagerApi] = (
            Utils.get_private_field(
                dst_creator, *TestMigratorWidget.MOD_MANAGER_DROPDOWN
            )
        )
        mod_manager_creators: dict[ModManagerApi, BaseCreatorWidget] = (
            Utils.get_private_field(
                dst_creator, *TestMigratorWidget.MOD_MANAGER_CREATORS
            )
        )
        vortex: Vortex = cast(
            Vortex, ModManagerService.get_mod_manager(ModManagerApi.Vortex)
        )
        vortex.db_path.mkdir(parents=True, exist_ok=True)
        selector_mod_manager_dropdown: EnumPlaceholderDropdown[ModManagerApi] = (
            Utils.get_private_field(
                dst_selector, *TestMigratorWidget.MOD_MANAGER_DROPDOWN
            )
        )
        mod_manager_selectors: dict[ModManagerApi, BaseSelectorWidget] = (
            Utils.get_private_field(
                dst_selector, *TestMigratorWidget.MOD_MANAGER_SELECTORS
            )
        )
        migrate_button: QPushButton = Utils.get_private_field(
            widget, *TestMigratorWidget.MIGRATE_BUTTON
        )

        # then
        assert dst_instance_tab.isEnabled()
        assert dst_instance_tab.currentIndex() == 0
        assert dst_instance_tab.currentWidget() is dst_creator
        assert not migrate_button.isEnabled()

        # when
        dst_instance_tab.setCurrentWidget(dst_selector)

        # then
        assert dst_instance_tab.currentIndex() == 1
        assert dst_instance_tab.currentWidget() is dst_selector
        assert selector_mod_manager_dropdown.isEnabled()
        assert not migrate_button.isEnabled()

        # when
        selector_mod_manager_dropdown.setCurrentValue(ModManagerApi.Vortex)
        vortex_selector_widget: BaseSelectorWidget = mod_manager_selectors[
            ModManagerApi.Vortex
        ]

        # then
        assert isinstance(vortex_selector_widget, VortexSelectorWidget)

        # when
        selector_profile_dropdown: PlaceholderDropdown = Utils.get_private_field(
            vortex_selector_widget, "profile_dropdown", PlaceholderDropdown
        )

        # then
        assert selector_profile_dropdown.isEnabled()
        assert selector_profile_dropdown.count() == 2
        assert not migrate_button.isEnabled()

        # when
        selector_profile_dropdown.setCurrentIndex(0)

        # then
        assert migrate_button.isEnabled()

        # when
        dst_instance_tab.setCurrentWidget(dst_creator)

        # then
        assert not migrate_button.isEnabled()

        # when
        vortex_creator_widget: BaseCreatorWidget = mod_manager_creators[
            ModManagerApi.Vortex
        ]

        # then
        assert isinstance(vortex_creator_widget, VortexCreatorWidget)

        # when
        creator_mod_manager_dropdown.setCurrentText(ModManagerApi.Vortex.value)
        Utils.get_private_field(
            vortex_creator_widget, "profile_name_entry", QLineEdit
        ).setText("test")

        # then
        assert migrate_button.isEnabled()

        # when
        dst_instance_tab.setCurrentWidget(dst_selector)

        # then
        assert migrate_button.isEnabled()

        # when
        with qtbot.waitSignal(widget.migration_started):
            migrate_button.click()

        # then
        assert widget.get_dst_instance_info(skyrimse) == ProfileInfo(
            display_name="Default (BkIX54nayg)", game=skyrimse, id="BkIX54nayg"
        )

        # when
        dst_instance_tab.setCurrentWidget(dst_creator)
        with qtbot.waitSignal(widget.migration_started):
            migrate_button.click()

        # then
        assert widget.get_dst_instance_info(skyrimse).display_name == "test"
