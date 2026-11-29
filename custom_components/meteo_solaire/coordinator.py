"""Share one weather refresh between all entities."""

import logging
from dataclasses import asdict
from datetime import timedelta
from zoneinfo import ZoneInfo

from aiohttp import ClientError, ClientTimeout
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .forecast import SiteForecast, SolarSettings, build_forecast, forecast_params

DOMAIN = "meteo_solaire"
NAME = "Météo Solaire"
URL = "https://api.open-meteo.com/v1/forecast"
_LOGGER = logging.getLogger(__name__)


class ForecastCoordinator(DataUpdateCoordinator[SiteForecast]):
    """Refresh the forecast for the location configured in Home Assistant."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=NAME,
            update_interval=timedelta(minutes=15),
        )
        settings = SolarSettings(
            **(asdict(SolarSettings()) | entry.data | entry.options)
        )
        self.solar = settings if settings.power_w > 0 else None
        self.session = async_get_clientsession(hass)

    async def _async_update_data(self) -> SiteForecast:
        config = self.hass.config
        params = forecast_params(config.latitude, config.longitude, self.solar)
        try:
            async with self.session.get(
                URL, params=params, timeout=ClientTimeout(total=15)
            ) as response:
                if response.status != 200:
                    raise UpdateFailed(f"Open-Meteo returned HTTP {response.status}")
                payload = await response.json()
            if not isinstance(payload, dict):
                raise TypeError("Expected an object")
            return build_forecast(
                payload, dt_util.utcnow(), ZoneInfo(config.time_zone), self.solar
            )
        except (ClientError, TimeoutError) as err:
            # The HTTP exception may include the request URL and home coordinates.
            raise UpdateFailed(
                f"Open-Meteo connection failed ({type(err).__name__})"
            ) from None
        except (ValueError, OverflowError, OSError, TypeError, KeyError):
            raise UpdateFailed(
                "Open-Meteo returned invalid or incomplete data"
            ) from None


type MeteoSolaireConfigEntry = ConfigEntry[ForecastCoordinator]
