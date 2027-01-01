"""Premier League Darts voor Home Assistant."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import DartsConfigEntry, DartsCoordinator

CARD_URL = "/pl_darts/pl-darts-schema-card.js"
CARD_VERSION = "0.6.0"

PLATFORMS: list[Platform] = [Platform.CALENDAR, Platform.EVENT, Platform.SENSOR, Platform.SWITCH]


async def async_setup_entry(hass: HomeAssistant, entry: DartsConfigEntry) -> bool:
    """Zet de integratie op."""
    await _register_card(hass)
    coordinator = DartsCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DartsConfigEntry) -> bool:
    """Verwijder de integratie."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _register_card(hass: HomeAssistant) -> None:
    """De WK-schema-kaart meeleveren: geen losse installatie of resource nodig."""
    if hass.data.get(f"{DOMAIN}_card"):
        return
    hass.data[f"{DOMAIN}_card"] = True
    path = Path(__file__).parent / "frontend" / "pl-darts-schema-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(path), False)])
    add_extra_js_url(hass, f"{CARD_URL}?v={CARD_VERSION}")
