"""The last M9 measurement assigned to a named cat."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass

from .cat_weight import NeakasaCatWeightSensor


class NeakasaM9CatWeightSensor(NeakasaCatWeightSensor):
    """Expose a measured cat weight with the existing per-cat registry ID."""

    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_translation_key = "m9_cat_weight"
    _attr_suggested_display_precision = 2
