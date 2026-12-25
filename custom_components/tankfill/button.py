"""Button platform for Tank Fill integration."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Tank Fill buttons from a config entry."""
    async_add_entities([TankResetHistoryButton(entry)])


class TankResetHistoryButton(ButtonEntity):
    """Button that removes the usage history, the last refill and the captured price.

    Use it when the history is not correct, for example after readings from a
    different tank. The current volume becomes the new start point.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "reset_history"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:history"

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialise the button."""
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_reset_history"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Oil Tank",
            manufacturer="Tank Fill",
        )

    async def async_press(self) -> None:
        """Remove the usage history."""
        tracker = self.hass.data.get(DOMAIN, {}).get(self._entry.entry_id)
        if tracker is None:
            raise HomeAssistantError("The Tank Fill sensors are not ready")
        tracker.reset_history()
