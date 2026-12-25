"""Tests for the reset button."""

import asyncio
import sys
from unittest.mock import MagicMock

import pytest

from custom_components.tankfill.button import TankResetHistoryButton
from custom_components.tankfill.const import DOMAIN

HomeAssistantError = sys.modules["homeassistant.exceptions"].HomeAssistantError


class FakeConfigEntry:
    """Minimal config entry for testing."""

    def __init__(self, entry_id="test_entry"):
        self.entry_id = entry_id


def test_unique_id():
    button = TankResetHistoryButton(FakeConfigEntry())
    assert button._attr_unique_id == "test_entry_reset_history"


def test_press_resets_the_tracker_of_the_entry():
    button = TankResetHistoryButton(FakeConfigEntry())
    tracker = MagicMock()
    other = MagicMock()
    button.hass = MagicMock()
    button.hass.data = {DOMAIN: {"test_entry": tracker, "other_entry": other}}

    asyncio.run(button.async_press())

    tracker.reset_history.assert_called_once()
    other.reset_history.assert_not_called()


def test_press_without_tracker_raises():
    button = TankResetHistoryButton(FakeConfigEntry())
    button.hass = MagicMock()
    button.hass.data = {}

    with pytest.raises(HomeAssistantError):
        asyncio.run(button.async_press())
