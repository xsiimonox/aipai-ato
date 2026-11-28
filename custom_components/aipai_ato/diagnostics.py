"""Diagnose ohne Zugang, Gerätekennung oder private Mess-/Zählerhistorie."""
from .const import DOMAIN, VERSION


async def async_get_config_entry_diagnostics(hass, entry):
    coordinators = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
    return {
        "version": VERSION,
        "connection": entry.data.get("connection", "entities"),
        "last_read_succeeded": {source: coordinator.last_update_success for source, coordinator in coordinators.items()},
        "actions_enabled": False,
    }
