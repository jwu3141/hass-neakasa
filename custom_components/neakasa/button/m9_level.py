"""Opt-in M9 leveling control."""

from __future__ import annotations

from .level import NeakasaLevelButton


class NeakasaM9LevelButton(NeakasaLevelButton):
    """Start supervised leveling after the owner enables this button."""

    _unique_id_suffix = "m9_level"
    _attr_entity_registry_enabled_default = False
