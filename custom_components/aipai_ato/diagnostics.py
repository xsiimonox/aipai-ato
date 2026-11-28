"""Diagnose ohne Zugang, Gerätekennung oder private Mess-/Zählerhistorie."""
from .const import DOMAIN, VERSION


async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    return {
        "version": VERSION,
        "connection": entry.data.get("connection", "entities"),
        "last_read_succeeded": coordinator.last_update_success if coordinator else None,
        "actions_enabled": False,
    }
