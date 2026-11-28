"""Zusätzliche ATO-Seitenleiste; Kommunikation bleibt bei der Quellintegration."""

from homeassistant.const import Platform

from . import panel
from .const import DOMAIN
from .client import AtoClient
from .coordinator import AtoCoordinator
from .local import LocalAtoClient
from homeassistant.helpers.aiohttp_client import async_get_clientsession


async def async_setup_entry(hass, entry):
    entries = hass.data.setdefault(DOMAIN, {})
    coordinator = None
    if entry.data.get("connection") in {"cloud", "local"}:
        client = (LocalAtoClient(async_get_clientsession(hass), entry.data['host'], entry.data['serial'])
                  if entry.data['connection'] == 'local' else AtoClient(entry.data, hass.config.time_zone))
        coordinator = AtoCoordinator(hass, client, entry)
        try:
            await coordinator.async_config_entry_first_refresh()
        except BaseException:
            await client.close()
            raise
    if not entries:
        try:
            await panel.async_register(hass)
        except BaseException:
            if coordinator is not None:
                await coordinator.client.close()
            raise
    entries[entry.entry_id] = coordinator
    try:
        await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    except BaseException:
        entries.pop(entry.entry_id)
        if coordinator is not None:
            await coordinator.client.close()
        if not entries:
            panel.async_remove(hass)
        raise
    return True


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR]):
        return False
    entries = hass.data[DOMAIN]
    coordinator = entries.pop(entry.entry_id)
    if coordinator is not None:
        await coordinator.client.close()
    if not entries:
        panel.async_remove(hass)
    return True
