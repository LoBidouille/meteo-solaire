"""Set up the Météo Solaire custom integration."""

from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.typing import ConfigType

from .coordinator import DOMAIN, ForecastCoordinator, MeteoSolaireConfigEntry

PLATFORMS = [Platform.WEATHER, Platform.SENSOR]
CARD_URL = "/meteo_solaire/meteo-solaire-card.js"
ICON_URL = "/meteo_solaire/icon.png"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the Lovelace assets and the solar forecast action."""

    directory = Path(__file__).parent
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(CARD_URL, str(directory / "meteo-solaire-card.js"), False),
            StaticPathConfig(ICON_URL, str(directory / "brand" / "icon.png"), False),
        ]
    )

    @callback
    def get_solar_forecast(call: ServiceCall) -> dict:
        for entry in hass.config_entries.async_entries(DOMAIN):
            if entry.state is ConfigEntryState.LOADED:
                coordinator = entry.runtime_data
                if coordinator.last_update_success and coordinator.solar is not None:
                    data = coordinator.data
                    return {
                        "unit": "kWh",
                        "hourly": [
                            {"datetime": stamp, "kwh": kwh}
                            for stamp, kwh in data.solar_hourly.items()
                        ],
                        "daily": [
                            {"date": day.day.isoformat(), "kwh": day.solar_kwh}
                            for day in data.days
                        ],
                    }
        raise HomeAssistantError("La prévision solaire n’est pas disponible.")

    hass.services.async_register(
        DOMAIN,
        "previsions_solaires",
        get_solar_forecast,
        supports_response=SupportsResponse.ONLY,
    )
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: MeteoSolaireConfigEntry
) -> bool:
    coordinator = ForecastCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: MeteoSolaireConfigEntry
) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
