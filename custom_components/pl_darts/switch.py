"""Schakelaar 'Spoilervrij': verbergt uitslagen, winnaars, gemiddelden en de stand."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .coordinator import DartsConfigEntry, DartsCoordinator
from .entity import DartsEntity
from .model import set_spoilervrij, spoilervrij


async def async_setup_entry(
    hass: HomeAssistant, entry: DartsConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([SpoilerSwitch(entry.runtime_data)])


class SpoilerSwitch(DartsEntity, SwitchEntity, RestoreEntity):
    """Aan: nergens uitslagen tonen (handig als je een partij later terugkijkt)."""

    _attr_icon = "mdi:eye-off"

    def __init__(self, coordinator: DartsCoordinator) -> None:
        super().__init__(coordinator, "spoilervrij", "switch")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            set_spoilervrij(last.state == "on")
            self.coordinator.async_update_listeners()

    @property
    def is_on(self) -> bool:
        return spoilervrij()

    async def async_turn_on(self, **kwargs: Any) -> None:
        set_spoilervrij(True)
        self.coordinator.async_update_listeners()

    async def async_turn_off(self, **kwargs: Any) -> None:
        set_spoilervrij(False)
        self.coordinator.async_update_listeners()
