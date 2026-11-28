"""Native HA-Seitenleistenregistrierung."""

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig

from .const import VERSION


async def async_register(hass):
    if not hass.data.get("aipai_ato_static"):
        await hass.http.async_register_static_paths([
            StaticPathConfig("/aipai_ato_static", str(Path(__file__).parent / "panel"), False)
        ])
        hass.data["aipai_ato_static"] = True
    await panel_custom.async_register_panel(
        hass,
        webcomponent_name="aipai-ato-panel",
        frontend_url_path="aipai-ato",
        sidebar_title="Nachfüllanlage",
        sidebar_icon="mdi:water-plus",
        module_url=f"/aipai_ato_static/ato.js?v={VERSION}",
        require_admin=True,
    )


def async_remove(hass):
    frontend.async_remove_panel(hass, "aipai-ato")
