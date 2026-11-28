"""ATO-Zustände für die Seitenleiste bereitstellen."""

from homeassistant.const import Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import panel
from .client import AtoClient
from .const import DOMAIN
from .coordinator import AtoCoordinator
from .local import LocalAtoClient


async def async_setup_entry(hass, entry):
    entries = hass.data.setdefault(DOMAIN, {})
    connection = entry.data.get("connection")
    local_host = entry.data["host"] if connection == "local" else entry.data.get("local_host")
    coordinators = {}
    if local_host:
        client = LocalAtoClient(async_get_clientsession(hass), local_host, entry.data["serial"])
        coordinators["local"] = AtoCoordinator(hass, client, entry)
    if connection == "cloud":
        client = AtoClient(entry.data, hass.config.time_zone)
        coordinators["cloud"] = AtoCoordinator(hass, client, entry)

    if not entries:
        await panel.async_register(hass)
    entries[entry.entry_id] = coordinators
    try:
        for coordinator in coordinators.values():
            # Jede Quelle kann unabhängig ausfallen. HA pollt nach einem Fehler weiter.
            await coordinator.async_refresh()
        await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    except BaseException:
        await _async_remove_entry(hass, entry)
        raise
    return True


async def _async_remove_entry(hass, entry):
    entries = hass.data[DOMAIN]
    for coordinator in entries.pop(entry.entry_id).values():
        await coordinator.client.close()
    if not entries:
        panel.async_remove(hass)


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR]):
        return False
    await _async_remove_entry(hass, entry)
    return True
