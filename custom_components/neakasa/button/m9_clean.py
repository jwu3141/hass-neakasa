"""Opt-in M9 cleaning control."""

from __future__ import annotations

from .clean import NeakasaCleanButton


class NeakasaM9CleanButton(NeakasaCleanButton):
    """Start a supervised clean after the owner enables this button."""

    _unique_id_suffix = "m9_clean"
    _attr_entity_registry_enabled_default = False
