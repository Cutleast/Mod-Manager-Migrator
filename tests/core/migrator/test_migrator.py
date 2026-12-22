"""
Copyright (c) Cutleast
"""

from pathlib import Path
from typing import Optional

import pytest
from base_test import BaseTest
from cutleast_core_lib.core.utilities.env_resolver import resolve
from cutleast_core_lib.core.utilities.scale import scale_value
from cutleast_core_lib.test.utils import Utils
from mod_manager_lib.core.game import Game
from mod_manager_lib.core.instance.instance import Instance
from mod_manager_lib.core.instance.metadata import Metadata
from mod_manager_lib.core.instance.mod import Mod
from mod_manager_lib.core.instance.tool import Tool
from mod_manager_lib.core.mod_manager.instance_info import InstanceInfo
from mod_manager_lib.core.mod_manager.mod_manager import ModManager
from mod_manager_lib.core.mod_manager.modorganizer.api import ModOrganizer
from mod_manager_lib.core.mod_manager.modorganizer.instance_info import (
    MO2InstanceInfo,
)
from mod_manager_lib.core.mod_manager.vortex.api import Vortex
from mod_manager_lib.core.mod_manager.vortex.exceptions import (
    OverwriteModNotSupportedError,
)
from mod_manager_lib.core.mod_manager.vortex.profile_info import ProfileInfo
from pyfakefs.fake_filesystem import FakeFilesystem
from setup.mock_plyvel import MockPlyvelDB

from core.config.app_config import AppConfig
from core.migrator.exceptions import (
    NotEnoughSpaceError,
    SameModsLocationDiffManagerError,
)
from core.migrator.file_blacklist import FileBlacklist
from core.migrator.migration_report import MigrationReport
from core.migrator.migrator import Migrator
from core.utilities.filesystem import get_free_disk_space


def get_staging_folder_stub(game: Game) -> Path:
    """
    Stub for the private `Vortex.get_staging_folder` method.
    """

    raise NotImplementedError


class TestMigrator(BaseTest):
    """
    Tests `core.migrator.migrator.Migrator`.
    """

    def test_migration_mo2_to_mo2(
        self,
        app_config: AppConfig,
        test_fs: FakeFilesystem,
        mo2_instance_info: MO2InstanceInfo,
        instance: Instance,
    ) -> None:
        """
        Tests `core.migrator.migrator.Migrator.migrate()` from MO2 to MO2.
        """

        # given
        mo2 = ModOrganizer()
        migrator = Migrator()
        dst_path = Path("E:\\Modding\\Test Instance")
        dst_info = MO2InstanceInfo(
            display_name="Test Instance",
            game=mo2_instance_info.game,
            profile="Default",
            is_global=False,
            base_folder=dst_path,
            mods_folder=dst_path / "mods",
            profiles_folder=dst_path / "profiles",
            install_mo2=False,  # This is important for now as the download is not mocked, yet
        )

        # when
        report: MigrationReport = migrator.migrate(
            src_instance=instance,
            src_info=mo2_instance_info,
            dst_info=dst_info,
            src_mod_manager=mo2,
            dst_mod_manager=mo2,
            use_hardlinks=True,
            replace=True,
            modname_limit=app_config.modname_limit,
            activate_new_instance=app_config.activate_new_instance,
            included_tools=instance.tools,
        )

        # then
        assert not report.has_errors

        # when
        migrated_instance: Instance = mo2.load_instance(
            dst_info, app_config.modname_limit, FileBlacklist.get_files()
        )

        # then
        self.assert_modlists_equal(migrated_instance.mods, instance.mods)
        self.assert_tools_equal(migrated_instance.tools, instance.tools)
        assert migrated_instance.game_folder == instance.game_folder
        self.assert_additional_files_equal(mo2_instance_info, dst_info, mo2, mo2)

    def test_migration_mo2_to_vortex(
        self,
        app_config: AppConfig,
        ready_vortex_db: MockPlyvelDB,
        test_fs: FakeFilesystem,
        mo2_instance_info: MO2InstanceInfo,
        instance: Instance,
    ) -> None:
        """
        Tests `core.migrator.migrator.Migrator.migrate()` from MO2 to Vortex.
        """

        appdata_path: Path = resolve(Path("%APPDATA%") / "Vortex")
        game_folder: Path = appdata_path / "skyrimse"
        game_folder.mkdir(parents=True, exist_ok=True)

        # given
        mo2 = ModOrganizer()
        vortex = Vortex()
        vortex.db_path.mkdir(parents=True, exist_ok=True)
        migrator = Migrator()
        dst_info = ProfileInfo(
            display_name="Test Instance",
            game=mo2_instance_info.game,
            id="5e6f7g8h9j",
        )

        # when
        report: MigrationReport = migrator.migrate(
            src_instance=instance,
            src_info=mo2_instance_info,
            dst_info=dst_info,
            src_mod_manager=mo2,
            dst_mod_manager=vortex,
            use_hardlinks=True,
            replace=True,
            modname_limit=app_config.modname_limit,
            activate_new_instance=True,
            included_tools=instance.tools,
        )

        # then
        assert not report.failed_tools
        assert len(report.failed_mods) == 1
        assert list(report.failed_mods) == [  # check that only the overwrite mod failed
            instance.mods[-1]
        ]
        assert isinstance(
            report.failed_mods[instance.mods[-1]], OverwriteModNotSupportedError
        )
        assert (
            ready_vortex_db.get(b"settings###profiles###activeProfileId")
            == b'"5e6f7g8h9j"'
        )
        assert (
            ready_vortex_db.get(b"settings###profiles###lastActiveProfile###skyrimse")
            == b'"5e6f7g8h9j"'
        )

        # when
        migrated_profile_info = ProfileInfo(
            display_name="Test Instance (5e6f7g8h9j)",
            game=mo2_instance_info.game,
            id="5e6f7g8h9j",
        )
        migrated_instance: Instance = vortex.load_instance(
            migrated_profile_info, app_config.modname_limit, FileBlacklist.get_files()
        )

        # then
        self.assert_modlists_equal(
            migrated_instance.loadorder,
            instance.get_loadorder(False),
            self.__get_file_redirects(migrated_instance.loadorder, vortex),
            self.__get_file_redirects(instance.get_loadorder(False), mo2),
            exclude_separators=True,  # Vortex doesn't support separators and ignores them when migrating
            exclude_overwrite=True,  # Vortex doesn't support the overwrite mod type
        )
        self.assert_tools_equal(migrated_instance.tools, instance.tools)
        assert migrated_instance.game_folder == instance.game_folder
        self.assert_additional_files_equal(
            mo2_instance_info, migrated_profile_info, mo2, vortex
        )

    def test_migration_to_vortex_without_activating_profile(
        self,
        app_config: AppConfig,
        ready_vortex_db: MockPlyvelDB,
        test_fs: FakeFilesystem,
        mo2_instance_info: MO2InstanceInfo,
        instance: Instance,
    ) -> None:
        """
        Tests `core.migrator.migrator.Migrator.migrate()` to Vortex without activating
        the new profile.
        """

        appdata_path: Path = resolve(Path("%APPDATA%") / "Vortex")
        game_folder: Path = appdata_path / "skyrimse"
        game_folder.mkdir(parents=True, exist_ok=True)

        # given
        mo2 = ModOrganizer()
        vortex = Vortex()
        vortex.db_path.mkdir(parents=True, exist_ok=True)
        migrator = Migrator()
        dst_info = ProfileInfo(
            display_name="Test Instance",
            game=mo2_instance_info.game,
            id="5e6f7g8h9j",
        )

        # when
        report: MigrationReport = migrator.migrate(
            src_instance=instance,
            src_info=mo2_instance_info,
            dst_info=dst_info,
            src_mod_manager=mo2,
            dst_mod_manager=vortex,
            use_hardlinks=True,
            replace=True,
            modname_limit=app_config.modname_limit,
            activate_new_instance=False,
            included_tools=instance.tools,
        )

        # then
        assert not report.failed_tools
        assert list(report.failed_mods) == [  # check that only the overwrite mod failed
            instance.mods[-1]
        ]

        # when
        assert (
            ready_vortex_db.get(b"settings###profiles###activeProfileId")
            != b'"5e6f7g8h9j"'
        )
        assert (
            ready_vortex_db.get(b"settings###profiles###lastActiveProfile###skyrimse")
            != b'"5e6f7g8h9j"'
        )

    def test_migration_vortex_to_mo2(
        self,
        data_folder: Path,
        app_config: AppConfig,
        full_vortex_db: MockPlyvelDB,
        test_fs: FakeFilesystem,
        vortex_profile_info: ProfileInfo,
    ) -> None:
        """
        Tests `core.migrator.migrator.Migrator.migrate()` from Vortex to MO2.
        """

        # given
        vortex = Vortex()
        vortex.db_path.mkdir(parents=True, exist_ok=True)
        mo2 = ModOrganizer()
        migrator = Migrator()
        dst_path = Path("E:\\Modding\\Test Instance")
        dst_info = MO2InstanceInfo(
            display_name="Test Instance",
            game=vortex_profile_info.game,
            profile="Default",
            is_global=False,
            base_folder=dst_path,
            mods_folder=dst_path / "mods",
            profiles_folder=dst_path / "profiles",
            install_mo2=False,  # This is important for now as the download is not mocked, yet
        )
        src_instance = vortex.load_instance(
            vortex_profile_info, app_config.modname_limit, FileBlacklist.get_files()
        )

        # when
        report: MigrationReport = migrator.migrate(
            src_instance=src_instance,
            src_info=vortex_profile_info,
            dst_info=dst_info,
            src_mod_manager=vortex,
            dst_mod_manager=mo2,
            use_hardlinks=True,
            replace=True,
            modname_limit=app_config.modname_limit,
            activate_new_instance=app_config.activate_new_instance,
            included_tools=src_instance.tools,
        )

        # then
        assert not report.has_errors

        # when
        migrated_instance: Instance = mo2.load_instance(
            dst_info, app_config.modname_limit, FileBlacklist.get_files()
        )

        # then
        self.assert_modlists_equal(
            migrated_instance.loadorder,
            src_instance.loadorder,
            self.__get_file_redirects(migrated_instance.loadorder, mo2),
            self.__get_file_redirects(src_instance.loadorder, vortex),
        )
        self.assert_tools_equal(migrated_instance.tools, src_instance.tools)
        assert migrated_instance.game_folder == src_instance.game_folder
        self.assert_additional_files_equal(vortex_profile_info, dst_info, vortex, mo2)

    def test_migration_vortex_to_vortex(
        self,
        data_folder: Path,
        app_config: AppConfig,
        full_vortex_db: MockPlyvelDB,
        test_fs: FakeFilesystem,
        vortex_profile_info: ProfileInfo,
    ) -> None:
        """
        Tests `core.migrator.migrator.Migrator.migrate()` from Vortex to Vortex.
        """

        # given
        vortex = Vortex()
        vortex.db_path.mkdir(parents=True, exist_ok=True)
        migrator = Migrator()
        dst_info = ProfileInfo(
            display_name="Test Instance",
            game=vortex_profile_info.game,
            id="5e6f7g8h9j",
        )
        src_instance = vortex.load_instance(
            vortex_profile_info, app_config.modname_limit, FileBlacklist.get_files()
        )
        # src_instance.game_folder.mkdir(parents=True, exist_ok=True) TODO: Check if still required

        # when
        report: MigrationReport = migrator.migrate(
            src_instance=src_instance,
            src_info=vortex_profile_info,
            dst_info=dst_info,
            src_mod_manager=vortex,
            dst_mod_manager=vortex,
            use_hardlinks=True,
            replace=True,
            modname_limit=app_config.modname_limit,
            activate_new_instance=True,
            included_tools=src_instance.tools,
        )

        # then
        assert not report.has_errors
        assert (
            full_vortex_db.get(b"settings###profiles###activeProfileId")
            == b'"5e6f7g8h9j"'
        )
        assert (
            full_vortex_db.get(b"settings###profiles###lastActiveProfile###skyrimse")
            == b'"5e6f7g8h9j"'
        )

        # when
        migrated_profile_info = ProfileInfo(
            display_name="Test Instance (5e6f7g8h9j)",
            game=dst_info.game,
            id="5e6f7g8h9j",
        )
        migrated_instance: Instance = vortex.load_instance(
            migrated_profile_info, app_config.modname_limit, FileBlacklist.get_files()
        )

        # then
        self.assert_modlists_equal(migrated_instance.loadorder, src_instance.loadorder)
        self.assert_tools_equal(migrated_instance.tools, src_instance.tools)
        self.assert_additional_files_equal(vortex_profile_info, dst_info, vortex, vortex)

    def test_not_enough_space_error(
        self,
        app_config: AppConfig,
        test_fs: FakeFilesystem,
        mo2_instance_info: MO2InstanceInfo,
        instance: Instance,
    ) -> None:
        """
        Tests that `Migrator.migrate()` raises the NotEnoughSpaceError exception correctly.
        """

        # given
        mo2 = ModOrganizer()
        migrator = Migrator()
        dst_path = Path("F:\\Modding\\Test Instance")
        dst_info = MO2InstanceInfo(
            display_name="Test Instance",
            game=mo2_instance_info.game,
            profile="Default",
            is_global=False,
            base_folder=dst_path,
            mods_folder=dst_path / "mods",
            profiles_folder=dst_path / "profiles",
            install_mo2=False,  # This is important for now as the download is not mocked, yet
        )
        test_fs.set_disk_usage(instance.size // 2, dst_path.drive)

        # when / then
        with pytest.raises(NotEnoughSpaceError) as ex:
            migrator.migrate(
                src_instance=instance,
                src_info=mo2_instance_info,
                dst_info=dst_info,
                src_mod_manager=mo2,
                dst_mod_manager=mo2,
                use_hardlinks=True,
                replace=True,
                modname_limit=app_config.modname_limit,
                activate_new_instance=True,
                included_tools=instance.tools,
            )
        assert dst_path.drive in str(ex.value)
        assert scale_value(instance.size) in str(ex.value)
        assert scale_value(get_free_disk_space(dst_path.drive)) in str(ex.value)

        # given
        dst_path = Path("C:\\Modding\\Migrated Test Instance")
        dst_info = MO2InstanceInfo(
            display_name="Migrated Test Instance",
            game=mo2_instance_info.game,
            profile="Default",
            is_global=False,
            base_folder=dst_path,
            mods_folder=dst_path / "mods",
            profiles_folder=dst_path / "profiles",
            install_mo2=False,  # This is important for now as the download is not mocked, yet
        )
        test_fs.set_disk_usage(int(instance.size * 1.5), dst_path.drive)

        # when / then
        with pytest.raises(NotEnoughSpaceError) as ex:
            migrator.migrate(
                src_instance=instance,
                src_info=mo2_instance_info,
                dst_info=dst_info,
                src_mod_manager=mo2,
                dst_mod_manager=mo2,
                use_hardlinks=False,
                replace=True,
                modname_limit=app_config.modname_limit,
                activate_new_instance=True,
                included_tools=instance.tools,
            )
        assert dst_path.drive in str(ex.value)
        assert scale_value(instance.size) in str(ex.value)
        assert scale_value(get_free_disk_space(dst_path.drive)) in str(ex.value)

        # when
        report: MigrationReport = migrator.migrate(
            src_instance=instance,
            src_info=mo2_instance_info,
            dst_info=dst_info,
            src_mod_manager=mo2,
            dst_mod_manager=mo2,
            use_hardlinks=True,
            replace=True,
            modname_limit=app_config.modname_limit,
            activate_new_instance=app_config.activate_new_instance,
            included_tools=instance.tools,
        )

        # then
        assert not report.has_errors

    def test_migration_mo2_to_existing_vortex_profile(
        self,
        app_config: AppConfig,
        full_vortex_db: MockPlyvelDB,
        test_fs: FakeFilesystem,
        mo2_instance_info: MO2InstanceInfo,
        instance: Instance,
        vortex_profile_info: ProfileInfo,
    ) -> None:
        """
        Tests the migration from a MO2 instance to an existing Vortex profile.
        """

        # given
        mo2 = ModOrganizer()
        vortex = Vortex()
        vortex.db_path.mkdir(parents=True, exist_ok=True)
        migrator = Migrator()

        # when
        report: MigrationReport = migrator.migrate(
            src_instance=instance,
            src_info=mo2_instance_info,
            dst_info=vortex_profile_info,
            src_mod_manager=mo2,
            dst_mod_manager=vortex,
            use_hardlinks=True,
            replace=False,
            modname_limit=app_config.modname_limit,
            activate_new_instance=app_config.activate_new_instance,
            included_tools=instance.tools,
        )

        # then
        assert not report.failed_tools
        assert list(report.failed_mods) == [  # check that only the overwrite mod failed
            instance.mods[-1]
        ]

        # when
        migrated_instance: Instance = vortex.load_instance(
            vortex_profile_info, app_config.modname_limit, FileBlacklist.get_files()
        )

        # then
        self.assert_modlists_equal(
            migrated_instance.get_loadorder(False),
            instance.get_loadorder(False),
            self.__get_file_redirects(migrated_instance.mods, vortex),
            self.__get_file_redirects(instance.mods, mo2),
            compare_metadata_instead_of_names=True,
            exclude_separators=True,
            exclude_overwrite=True,
        )
        self.assert_additional_files_equal(
            mo2_instance_info, vortex_profile_info, mo2, vortex
        )
        # TODO: Fix this test
        # self.assert_tools_equal(
        #     migrated_instance.tools, instance.tools, compare_display_names=False
        # )

    def test_vortex_to_mo2_same_mods_folder(
        self,
        app_config: AppConfig,
        full_vortex_db: MockPlyvelDB,
        test_fs: FakeFilesystem,
        vortex_profile_info: ProfileInfo,
    ) -> None:
        """
        Tests that an exception is raised when the destination mods folder is Vortex'
        staging folder.
        """

        # given
        vortex = Vortex()
        vortex.db_path.mkdir(parents=True, exist_ok=True)
        mo2 = ModOrganizer()
        migrator = Migrator()
        dst_path = Path("E:\\Modding\\Test Instance")
        staging_folder: Path = Utils.get_private_method(
            vortex, "get_staging_folder", get_staging_folder_stub
        )(vortex_profile_info.game)
        dst_info = MO2InstanceInfo(
            display_name="Test Instance",
            game=vortex_profile_info.game,
            profile="Default",
            is_global=False,
            base_folder=dst_path,
            mods_folder=staging_folder,
            profiles_folder=dst_path / "profiles",
            install_mo2=False,  # This is important for now as the download is not mocked, yet
        )
        src_instance: Instance = vortex.load_instance(
            vortex_profile_info, app_config.modname_limit, FileBlacklist.get_files()
        )

        # when/then
        with pytest.raises(SameModsLocationDiffManagerError):
            migrator.migrate(
                src_instance=src_instance,
                src_info=vortex_profile_info,
                dst_info=dst_info,
                src_mod_manager=vortex,
                dst_mod_manager=mo2,
                use_hardlinks=True,
                replace=False,
                modname_limit=app_config.modname_limit,
                activate_new_instance=app_config.activate_new_instance,
                included_tools=src_instance.tools,
            )

    def test_partial_migration(
        self,
        app_config: AppConfig,
        test_fs: FakeFilesystem,
        mo2_instance_info: MO2InstanceInfo,
        instance: Instance,
    ) -> None:
        """
        Tests a partial migration of some selected mods.
        """

        # given
        mo2 = ModOrganizer()
        migrator = Migrator()
        dst_path = Path("E:\\Modding\\Test Instance")
        dst_info = MO2InstanceInfo(
            display_name="Test Instance",
            game=mo2_instance_info.game,
            profile="Default",
            is_global=False,
            base_folder=dst_path,
            mods_folder=dst_path / "mods",
            profiles_folder=dst_path / "profiles",
            install_mo2=False,  # This is important for now as the download is not mocked, yet
        )

        # deselect all mods and reselect some
        for mod in instance.mods:
            mod.installed = False

        instance.mods[0].installed = True  # Test Mods separator
        instance.mods[1].installed = True  # Engine Fixes
        instance.mods[-3].installed = True  # DIP separator
        instance.mods[-2].installed = True  # DIP
        instance.mods[-1].installed = True  # Overwrite mod

        # when
        report: MigrationReport = migrator.migrate(
            src_instance=instance,
            src_info=mo2_instance_info,
            dst_info=dst_info,
            src_mod_manager=mo2,
            dst_mod_manager=mo2,
            use_hardlinks=True,
            replace=True,
            modname_limit=app_config.modname_limit,
            activate_new_instance=app_config.activate_new_instance,
            included_tools=instance.tools,
        )

        # then
        assert not report.has_errors

        # when
        migrated_instance: Instance = mo2.load_instance(
            dst_info, app_config.modname_limit, FileBlacklist.get_files()
        )

        # then
        assert len(migrated_instance.mods) == 5
        assert [m.display_name for m in migrated_instance.mods] == [
            "Test Mods",
            "(Part 2) Engine Fixes - skse64 Preloader and TBB Lib",
            "DIP",
            "Dynamic Interface Patcher - DIP",
            "Overwrite",
        ]

    def assert_modlists_equal(
        self,
        modlist1: list[Mod],
        modlist2: list[Mod],
        file_redirects1: Optional[dict[Mod, dict[Path, Path]]] = None,
        file_redirects2: Optional[dict[Mod, dict[Path, Path]]] = None,
        check_files: bool = True,
        compare_metadata_instead_of_names: bool = False,
        exclude_separators: bool = False,
        exclude_overwrite: bool = False,
    ) -> None:
        """
        Asserts that two mod lists are equal. Compares loadorder, metadata, enabled
        and files (if `check_files` is True).

        Args:
            modlist1 (list[Mod]): First mod list.
            modlist2 (list[Mod]): Second mod list.
            file_redirects1 (dict[Mod, dict[Path, Path]], optional):
                File redirects for the first mod list. Defaults to {}.
            file_redirects2 (dict[Mod, dict[Path, Path]], optional):
                File redirects for the second mod list. Defaults to {}.
            check_files (bool, optional):
                Whether to check the files of the mods. Defaults to True.
            compare_metadata_instead_of_names (bool, optional):
                Whether to compare the metadata of the mods instead of their names.
                Defaults to False.
            exclude_separators (bool, optional):
                Whether to exclude separators from the comparison. Defaults to False.
            exclude_overwrite (bool, optional):
                Whether to exclude the overwrite mod from the comparison.
                Defaults to False.

        Raises:
            AssertionError: When the mod lists are not equal.
        """

        if exclude_separators:
            modlist1 = list(filter(lambda m: m.mod_type != Mod.Type.Separator, modlist1))
            modlist2 = list(filter(lambda m: m.mod_type != Mod.Type.Separator, modlist2))

        if exclude_overwrite:
            modlist1 = list(filter(lambda m: m.mod_type != Mod.Type.Overwrite, modlist1))
            modlist2 = list(filter(lambda m: m.mod_type != Mod.Type.Overwrite, modlist2))

        if compare_metadata_instead_of_names:
            metadata1: list[Metadata] = [mod.metadata for mod in modlist1]
            metadata2: list[Metadata] = [mod.metadata for mod in modlist2]

            assert metadata1 == metadata2
        else:
            modnames1: list[str] = [mod.display_name for mod in modlist1]
            modnames2: list[str] = [mod.display_name for mod in modlist2]

            assert modnames1 == modnames2

        for mod1, mod2 in zip(modlist1, modlist2):
            redirects1: dict[Path, Path] = (file_redirects1 or {}).get(mod1, {})
            redirects2: dict[Path, Path] = (file_redirects2 or {}).get(mod2, {})
            assert mod1.metadata == mod2.metadata
            assert mod1.enabled == mod2.enabled
            assert mod1.mod_type == mod2.mod_type
            assert mod1.deploy_path == mod2.deploy_path
            assert [m.metadata for m in mod1.mod_conflicts] == [
                m.metadata for m in mod2.mod_conflicts
            ]
            assert {f: m.metadata for f, m in mod1.file_conflicts.items()} == {
                f: m.metadata for f, m in mod2.file_conflicts.items()
            }
            if check_files:
                assert sorted(
                    filter(  # Do not check special files
                        lambda f: (
                            str(f).lower() not in FileBlacklist.get_files()
                            and str(f) not in mod1.file_conflicts
                            and f not in redirects1
                            and f not in redirects2
                        ),
                        mod1.files,
                    )
                ) == sorted(
                    filter(  # Do not check special files
                        lambda f: (
                            str(f).lower() not in FileBlacklist.get_files()
                            and str(f) not in mod2.file_conflicts
                            and f not in redirects2
                            and f not in redirects1
                        ),
                        mod2.files,
                    )
                )

    def assert_tools_equal(
        self, tools1: list[Tool], tools2: list[Tool], compare_display_names: bool = True
    ) -> None:
        """
        Asserts that two lists of tools are equal.
        Compares name, (relative) path, arguments and mod mappings.

        Args:
            tools1 (list[Tool]): First list of tools
            tools2 (list[Tool]): Second list of tools
            compare_display_names (bool, optional):
                Whether to compare the display names of the tools. Defaults to True.
        """

        if compare_display_names:
            toolnames1: list[str] = [tool.display_name for tool in tools1]
            toolnames2: list[str] = [tool.display_name for tool in tools2]

            assert toolnames1 == toolnames2
        else:
            assert sorted(tools1, key=lambda t: t.executable.name.lower()) == sorted(
                tools2, key=lambda t: t.executable.name.lower()
            )

        for tool1, tool2 in zip(tools1, tools2):
            assert tool1.executable == tool2.executable
            assert tool1.commandline_args == tool2.commandline_args
            assert tool1.is_in_game_dir == tool2.is_in_game_dir
            assert tool1.working_dir == tool2.working_dir

            if tool1.mod is not None and tool2.mod is not None:
                assert tool1.mod is not tool2.mod
                assert tool1.mod.metadata == tool2.mod.metadata
            else:
                assert tool1.mod == tool2.mod

    def assert_additional_files_equal[I1: InstanceInfo, I2: InstanceInfo](
        self,
        src_info: I1,
        dst_info: I2,
        src_mod_manager: ModManager[I1],
        dst_mod_manager: ModManager[I2],
    ) -> None:
        """
        Asserts that the additional files of two instances are equal.

        Args:
            src_info (I1): Source instance info
            dst_info (I2): Destination instance info
            src_mod_manager (ModManager[I1]): Source mod manager
            dst_mod_manager (ModManager[I2]): Destination mod manager
        """

        source_files: list[Path] = [
            f.relative_to(src_mod_manager.get_additional_files_folder(src_info))
            for f in src_mod_manager.get_additional_files(src_info)
        ]

        destination_files: list[Path] = [
            f.relative_to(dst_mod_manager.get_additional_files_folder(dst_info))
            for f in dst_mod_manager.get_additional_files(dst_info)
        ]

        assert source_files == destination_files

    def __get_file_redirects(
        self, mods: list[Mod], src_mod_manager: ModManager
    ) -> dict[Mod, dict[Path, Path]]:
        file_redirects: dict[Mod, dict[Path, Path]] = {}
        for mod in mods:
            redirects: dict[Path, Path] = src_mod_manager.get_actual_files(mod)

            if redirects:
                file_redirects[mod] = redirects

        return file_redirects
