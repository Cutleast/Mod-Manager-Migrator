"""
Copyright (c) Cutleast
"""

from typing import Annotated

from cutleast_core_lib.core.config.app_config import AppConfig as BaseAppConfig
from cutleast_core_lib.core.utilities.base_enum import BaseEnum
from cutleast_core_lib.core.utilities.dynamic_default_model import default_factory
from pydantic import Field


class AppConfig(BaseAppConfig):
    """
    App configuration.
    """

    class AppLanguage(BaseEnum):
        """Enum for the languages supported by the app."""

        System = "System"
        German = "de_DE"
        English = "en_US"
        Portuguese = "pt_BR"

    # The fields below intentionally have no aliases to stay compatible with existing
    # configuration files.
    language: AppLanguage = AppLanguage.System
    """App language."""

    use_hardlinks: bool = True
    """Use hardlinks instead of copying files when merging mods."""

    replace_when_merge: bool = True
    """Replace existing files when merging mods."""

    activate_new_instance: bool = True
    """Activate the migrated instance (if supported by the mod manager)."""

    modname_limit: Annotated[int, Field(ge=-1, le=255)] = 100
    """
    Character limit for mod names (especially relevant for MO2 where mod name = folder
    name).
    """

    @default_factory("log_visible")
    @classmethod
    def get_default_log_visible(cls) -> bool:
        """
        Returns:
            bool: Whether the log is visible by default.
        """

        return True

    @default_factory("accent_color")
    @classmethod
    def get_default_accent_color(cls) -> str:
        """
        Returns:
            str: Default accent color.
        """

        return "#da8836"
