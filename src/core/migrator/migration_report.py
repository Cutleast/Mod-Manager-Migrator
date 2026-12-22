"""
Copyright (c) Cutleast
"""

from mod_manager_lib.core.instance.mod import Mod
from mod_manager_lib.core.instance.tool import Tool
from pydantic import BaseModel


class MigrationReport(BaseModel, arbitrary_types_allowed=True):
    """
    Model for a migration report.
    Contains information about the failed mods, tools and other errors.
    """

    failed_mods: dict[Mod, Exception] = {}
    """Map of failed mods and their exceptions."""

    failed_tools: dict[Tool, Exception] = {}
    """Map of failed tools and their exceptions."""

    other_errors: dict[str, Exception] = {}
    """Map of display name of errors and their exceptions."""

    @property
    def has_errors(self) -> bool:
        """Whether the report contains errors in any category."""

        return bool(self.failed_mods or self.failed_tools or self.other_errors)
