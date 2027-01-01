"""Gebeurtenis bij elke nieuwe uitslag en bij elke partij die begint."""
from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import DartsConfigEntry, DartsCoordinator
from .entity import DartsEntity
from .events import EVENT_RESULT, EVENT_TYPES
from .model import spoilervrij


async def async_setup_entry(
    hass: HomeAssistant, entry: DartsConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([DartsResultEvent(entry.runtime_data)])


class DartsResultEvent(DartsEntity, EventEntity):
    """Gaat af met type 'uitslag' of 'partij_begint', voor PL en WK.

    De gegevens (spelers, stand, winnaar, gemiddelden, ronde, competitie)
    staan in de attributen en in trigger.to_state van een automatisering.
    """

    _attr_event_types = EVENT_TYPES

    def __init__(self, coordinator: DartsCoordinator) -> None:
        super().__init__(coordinator, "uitslag", "event")
        self._handled: int | None = None

    @callback
    def _handle_coordinator_update(self) -> None:
        data = self.coordinator.data
        if data is None or id(data) == self._handled:
            return
        self._handled = id(data)
        for event_type, match in data.new_events:
            if event_type == EVENT_RESULT and spoilervrij():
                continue  # spoilervrij: geen melding van de uitslag
            payload = match.as_dict()
            payload["titel"] = match.title
            self._trigger_event(event_type, payload)
            self.async_write_ha_state()
