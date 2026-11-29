"""Local precipitation, sunshine and photovoltaic forecast sensors."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import UnitOfEnergy, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import NAME, ForecastCoordinator, MeteoSolaireConfigEntry
from .forecast import SiteForecast


def _weekly_energy(data: SiteForecast) -> float | None:
    values = [day.solar_kwh for day in data.days]
    if any(value is None for value in values):
        return None
    return round(sum(value for value in values if value is not None), 3)


@dataclass(frozen=True, kw_only=True)
class ForecastSensorDescription(SensorEntityDescription):
    value: Callable[[SiteForecast], float | datetime | None]
    solar_only: bool = False


SENSORS = (
    ForecastSensorDescription(
        key="production_aujourdhui",
        name="Production prévue aujourd’hui",
        icon="mdi:solar-power",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value=lambda data: data.days[0].solar_kwh,
        solar_only=True,
    ),
    ForecastSensorDescription(
        key="production_demain",
        name="Production prévue demain",
        icon="mdi:solar-power",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value=lambda data: data.days[1].solar_kwh,
        solar_only=True,
    ),
    ForecastSensorDescription(
        key="semaine",
        name="Production prévue sur sept jours",
        icon="mdi:calendar-week",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value=_weekly_energy,
    ),
    ForecastSensorDescription(
        key="ensoleillement_aujourdhui",
        name="Ensoleillement prévu aujourd’hui",
        icon="mdi:weather-sunny",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=1,
        value=lambda data: data.days[0].sunshine_hours,
    ),
    ForecastSensorDescription(
        key="prochaines_precipitations",
        name="Prochaines précipitations prévues",
        icon="mdi:weather-rainy",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda data: data.next_precipitation,
    ),
    ForecastSensorDescription(
        key="mise_a_jour",
        name="Dernière actualisation",
        icon="mdi:clock-outline",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda data: data.updated,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeteoSolaireConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            MeteoSolaireSensor(coordinator, entry.entry_id, description)
            for description in SENSORS
            if coordinator.solar is not None or not description.solar_only
        ]
    )


class MeteoSolaireSensor(CoordinatorEntity[ForecastCoordinator], SensorEntity):
    """Read one forecast value without performing network calls."""

    entity_description: ForecastSensorDescription

    def __init__(
        self,
        coordinator: ForecastCoordinator,
        entry_id: str,
        description: ForecastSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_name = f"{NAME} {description.name.lower()}"

    @property
    def suggested_object_id(self) -> str:
        return f"meteo_solaire_{self.entity_description.key}"

    @property
    def native_value(self) -> float | datetime | None:
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict | None:
        data = self.coordinator.data
        if self.entity_description.key == "prochaines_precipitations":
            return {
                "prevision_disponible": data.precipitation_available,
                "seuil_mm": 0.1,
            }
        if self.entity_description.key != "semaine":
            return None
        return {
            "jours": [
                {
                    "date": day.day.isoformat(),
                    "condition": day.weather.get("condition"),
                    "temperature_min_c": day.weather.get("native_templow"),
                    "temperature_max_c": day.weather.get("native_temperature"),
                    "precipitations_mm": day.weather.get("native_precipitation"),
                    "probabilite_max_pct": day.weather.get("precipitation_probability"),
                    "vent_max_kmh": day.weather.get("native_wind_speed"),
                    "rafales_max_kmh": day.weather.get("native_wind_gust_speed"),
                    "ensoleillement_h": day.sunshine_hours,
                    "production_kwh": day.solar_kwh,
                }
                for day in data.days
            ]
        }
