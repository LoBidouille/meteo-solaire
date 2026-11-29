"""Native Home Assistant weather entity."""

from typing import cast

from homeassistant.components.weather import (
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.const import (
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import NAME, ForecastCoordinator, MeteoSolaireConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeteoSolaireConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([MeteoSolaireWeather(entry.runtime_data, entry.entry_id)])


class MeteoSolaireWeather(CoordinatorEntity[ForecastCoordinator], WeatherEntity):
    """Expose current conditions and subscribe cards to forecast updates."""

    _attr_name = NAME
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_wind_speed_unit = UnitOfSpeed.KILOMETERS_PER_HOUR
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_precipitation_unit = UnitOfPrecipitationDepth.MILLIMETERS
    _attr_supported_features = (
        WeatherEntityFeature.FORECAST_HOURLY | WeatherEntityFeature.FORECAST_DAILY
    )

    def __init__(self, coordinator: ForecastCoordinator, entry_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_weather"
        self._sync_current()

    @property
    def suggested_object_id(self) -> str:
        return "meteo_solaire"

    def _sync_current(self) -> None:
        current = self.coordinator.data.current
        self._attr_condition = current.get("condition")
        self._attr_native_temperature = current.get("native_temperature")
        self._attr_native_apparent_temperature = current.get(
            "native_apparent_temperature"
        )
        self._attr_humidity = current.get("humidity")
        self._attr_cloud_coverage = current.get("cloud_coverage")
        self._attr_native_pressure = current.get("native_pressure")
        self._attr_native_wind_speed = current.get("native_wind_speed")
        self._attr_native_wind_gust_speed = current.get("native_wind_gust_speed")
        self._attr_wind_bearing = current.get("wind_bearing")

    @callback
    def _handle_coordinator_update(self) -> None:
        self._sync_current()
        super()._handle_coordinator_update()
        self.hass.async_create_task(self.async_update_listeners(None))

    async def async_forecast_daily(self) -> list[Forecast] | None:
        if self.coordinator.last_update_success:
            return [
                cast(Forecast, day.weather.copy()) for day in self.coordinator.data.days
            ]
        return None

    async def async_forecast_hourly(self) -> list[Forecast] | None:
        if self.coordinator.last_update_success:
            return [
                cast(Forecast, hour.copy()) for hour in self.coordinator.data.hourly
            ]
        return None
