"""Lesender Abruf, keine automatische Uhrkorrektur oder Fehlerquittierung."""
from datetime import timedelta
import aiohttp

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
import logging


class AtoCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, client, entry):
        super().__init__(hass, logging.getLogger(__name__), name=entry.title,
                         update_interval=timedelta(seconds=60), config_entry=entry)
        self.client = client

    async def _async_update_data(self):
        try:
            state = await self.client.read()
        except (aiohttp.ClientError, TimeoutError, ConnectionError, OSError, ValueError) as exc:
            raise UpdateFailed("ATO-Leseantwort nicht verfügbar") from exc
        state["received_at"] = dt_util.utcnow().isoformat()
        return state
