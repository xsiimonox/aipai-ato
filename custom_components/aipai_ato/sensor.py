"""Einrichtungsstatus und echte Zuordnungen, keine erfundenen Messwerte."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN, ROLES


async def async_setup_entry(hass, entry, async_add_entities):
    coordinators = hass.data[DOMAIN][entry.entry_id]
    entities = []
    if local := coordinators.get("local"):
        entities.append(AtoReading(local, entry, "local_status", "Lokale Erreichbarkeit", None, "local"))
    if cloud := coordinators.get("cloud"):
        entities.extend(AtoReading(cloud, entry, key, name, unit, "cloud") for key, name, unit in (
            ("temperature", "Temperaturwert", None),
            ("temperature_raw", "Temperaturrohwert", None),
            ("mode", "Betriebsmodus", None),
            ("operation", "Betriebsfreigabe", None),
            ("duration", "Nachfülldauer", "s"),
            ("device_clock", "Geräteuhr", None),
            ("daily_count", "Nachfüllungen am Gerätetag", None),
            ("monthly_count", "Nachfüllungen im Gerätemonat", None),
        ))
    async_add_entities(entities or [AtoStatus(entry)])


class AtoReading(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, key, name, unit, source):
        super().__init__(coordinator)
        self.key = key
        self.source = source
        self.entry = entry
        self._attr_unique_id = f"{entry.data['serial']}_{key}"
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["serial"])}, name=entry.title, manufacturer="AiPai",
        )

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get(self.key)

    @property
    def available(self):
        return super().available and self.native_value is not None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        if self.key not in {"operation", "local_status"}:
            return {"received_at": data.get("received_at")}
        return {
            "ato_project": DOMAIN, "ato_name": self.entry.title,
            "ato_connection": self.source, "ato_data": data,
            "ato_entry_id": self.entry.entry_id,
            "ato_available": self.coordinator.last_update_success,
            "actions_verified": False,
        }


class AtoStatus(SensorEntity):
    _attr_should_poll = False
    _attr_icon = "mdi:water-plus"

    def __init__(self, entry):
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_status"
        self._attr_name = f"{entry.title} Einrichtung"

    @property
    def native_value(self):
        return "Zugeordnet" if all(self._entry.data.get(r) for r in ROLES) else "Nicht eingerichtet"

    @property
    def extra_state_attributes(self):
        return {
            "ato_project": "aipai_ato",
            "ato_name": self._entry.title,
            "ato_sources": {r: self._entry.data.get(r) for r in ROLES},
            "actions_verified": False,
        }
