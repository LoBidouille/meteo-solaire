"""Open-Meteo forecast and photovoltaic calculations."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from math import isfinite
from typing import Any
from zoneinfo import ZoneInfo

HOUR = timedelta(hours=1)
QUARTER = timedelta(minutes=15)
WEEK = timedelta(days=7)

INSTANT = {
    "temperature_2m": "native_temperature",
    "apparent_temperature": "native_apparent_temperature",
    "relative_humidity_2m": "humidity",
    "pressure_msl": "native_pressure",
    "cloud_cover": "cloud_coverage",
    "wind_speed_10m": "native_wind_speed",
    "wind_direction_10m": "wind_bearing",
}
PRECEDING_HOUR = {
    "wind_gusts_10m": "native_wind_gust_speed",
    "precipitation": "native_precipitation",
    "precipitation_probability": "precipitation_probability",
}
CURRENT = (*INSTANT, "weather_code", "is_day", "wind_gusts_10m")
HOURLY = (
    *CURRENT,
    *[key for key in PRECEDING_HOUR if key not in CURRENT],
    "sunshine_duration",
)

CONDITION = {
    0: "sunny",
    1: "sunny",
    2: "partlycloudy",
    3: "cloudy",
    45: "fog",
    48: "fog",
    51: "rainy",
    53: "rainy",
    55: "rainy",
    56: "snowy-rainy",
    57: "snowy-rainy",
    61: "rainy",
    63: "rainy",
    65: "pouring",
    66: "snowy-rainy",
    67: "snowy-rainy",
    71: "snowy",
    73: "snowy",
    75: "snowy",
    77: "snowy",
    80: "rainy",
    81: "rainy",
    82: "pouring",
    85: "snowy",
    86: "snowy",
    95: "lightning-rainy",
    96: "lightning-rainy",
    99: "lightning-rainy",
}
Weather = dict[str, float | str]
Aggregation = tuple[Weather, float | None, float | None]


@dataclass(frozen=True, slots=True)
class SolarSettings:
    """A single fixed array, with compass azimuth measured from north."""

    power_w: float = 0
    tilt: float = 30
    azimuth: float = 180
    losses: float = 14
    inverter_w: float = 0


@dataclass(frozen=True, slots=True)
class ForecastDay:
    day: date
    weather: Weather
    sunshine_hours: float | None
    solar_kwh: float | None


@dataclass(frozen=True, slots=True)
class SiteForecast:
    current: Weather
    hourly: list[Weather]
    solar_hourly: dict[str, float | None]
    days: list[ForecastDay]
    updated: datetime
    next_precipitation: datetime | None
    precipitation_available: bool


def forecast_params(
    latitude: float, longitude: float, solar: SolarSettings | None
) -> dict:
    """Build a single request with room for a local daily and rolling hourly horizon."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": "GMT",
        "timeformat": "unixtime",
        "forecast_days": 9,
        "past_days": 1,
        "current": ",".join(CURRENT),
        "hourly": ",".join(HOURLY),
        "minutely_15": "precipitation",
        "forecast_minutely_15": 25,
    }
    if solar is not None:
        params["hourly"] += ",global_tilted_irradiance"
        params["tilt"] = solar.tilt
        params["azimuth"] = solar.azimuth - 180
    return params


def solar_energy(
    irradiance: float | None,
    air_temperature: float | None,
    wind_kmh: float | None,
    settings: SolarSettings,
) -> float | None:
    """Estimate AC energy in kWh over the irradiance's one-hour interval."""
    if irradiance is None:
        return None
    if irradiance <= 0:
        return 0.0
    if air_temperature is None or wind_kmh is None:
        return None

    # Faiman module temperature, followed by the PVWatts DC power relationship.
    module_temperature = air_temperature + irradiance / (
        25 + 6.84 * max(0, wind_kmh) / 3.6
    )
    temperature_factor = max(0, 1 - 0.004 * (module_temperature - 25))
    power_w = settings.power_w * (irradiance / 1000) * temperature_factor
    power_w *= 1 - settings.losses / 100
    if settings.inverter_w:
        power_w = min(power_w, settings.inverter_w)
    return power_w / 1000


def _number(value: Any) -> float | None:
    if type(value) in (int, float) and isfinite(value):
        return value
    return None


def _condition(code: float | None, daylight: float | None) -> str | None:
    if code in (0, 1) and daylight == 0:
        return "clear-night"
    return CONDITION.get(code)


def _numbers(row: dict, keys: dict[str, str]) -> Weather:
    return {
        target: value
        for source, target in keys.items()
        if (value := _number(row.get(source))) is not None
    }


def _timeseries(section: Any) -> dict[datetime, dict[str, float | None]]:
    if not isinstance(section, dict) or not isinstance(section.get("time"), list):
        return {}
    columns = {
        key: values
        for key, values in section.items()
        if key != "time"
        and isinstance(values, list)
        and len(values) == len(section["time"])
    }
    return {
        datetime.fromtimestamp(stamp, UTC): {
            key: _number(values[index]) for key, values in columns.items()
        }
        for index, stamp in enumerate(section["time"])
        if type(stamp) is int
    }


def _complete_sum(values: list[float | None]) -> float | None:
    known = [value for value in values if value is not None]
    if known and len(known) == len(values):
        return sum(known)
    return None


def _summarize_day(
    day: date, timezone: ZoneInfo, hours: list[Aggregation]
) -> ForecastDay:
    midnight = datetime.combine(day, time.min, timezone)
    rows = [row for row, _, _ in hours]
    weather: Weather = {"datetime": midnight.astimezone(UTC).isoformat()}
    temperatures = [_number(row.get("native_temperature")) for row in rows]
    known_temperatures = [value for value in temperatures if value is not None]
    if known_temperatures:
        weather["native_temperature"] = max(known_temperatures)
        weather["native_templow"] = min(known_temperatures)

    for field in (
        "native_wind_speed",
        "native_wind_gust_speed",
        "precipitation_probability",
    ):
        values = [
            value for row in rows if (value := _number(row.get(field))) is not None
        ]
        if values:
            weather[field] = max(values)
    wind_rows = [
        row for row in rows if "wind_bearing" in row and "native_wind_speed" in row
    ]
    if wind_rows:
        weather["wind_bearing"] = max(
            wind_rows, key=lambda row: row["native_wind_speed"]
        )["wind_bearing"]

    conditions = [
        row["condition"]
        for row in rows
        if row.get("condition") not in (None, "clear-night")
    ]
    wet_conditions = ("lightning-rainy", "pouring", "snowy-rainy", "snowy", "rainy")
    if conditions:
        weather["condition"] = next(
            (condition for condition in wet_conditions if condition in conditions),
            Counter(conditions).most_common(1)[0][0],
        )
    elif any(row.get("condition") == "clear-night" for row in rows):
        weather["condition"] = "clear-night"

    expected_hours = (
        datetime.combine(day + timedelta(days=1), time.min, timezone).astimezone(UTC)
        - midnight.astimezone(UTC)
    ) // HOUR
    sunshine = energy = None
    if len(rows) == expected_hours:
        rain = _complete_sum([_number(row.get("native_precipitation")) for row in rows])
        if rain is not None:
            weather["native_precipitation"] = round(rain, 2)
        sunshine = _complete_sum([seconds for _, seconds, _ in hours])
        energy = _complete_sum([energy for _, _, energy in hours])
    return ForecastDay(
        day,
        weather,
        round(sunshine / 3600, 2) if sunshine is not None else None,
        round(energy, 3) if energy is not None else None,
    )


def build_forecast(
    payload: dict,
    now: datetime,
    timezone: ZoneInfo,
    solar: SolarSettings | None,
) -> SiteForecast:
    """Produce seven local days and 168 hourly periods with UTC timestamps."""
    current_data = payload.get("current")
    if (
        not isinstance(current_data, dict)
        or _number(current_data.get("temperature_2m")) is None
    ):
        raise ValueError("Missing current temperature")
    current = _numbers(
        current_data, {**INSTANT, "wind_gusts_10m": "native_wind_gust_speed"}
    )
    if (
        condition := _condition(
            current_data.get("weather_code"), current_data.get("is_day")
        )
    ) is not None:
        current["condition"] = condition

    today = now.astimezone(timezone).date()
    first_hour = now.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    series = _timeseries(payload.get("hourly"))
    hourly: list[Weather] = []
    solar_hourly: dict[str, float | None] = {}
    per_day: dict[date, list[Aggregation]] = defaultdict(list)
    for start, instantaneous in sorted(series.items()):
        if (end := series.get(start + HOUR)) is None:
            continue
        day = start.astimezone(timezone).date()
        for_hourly = first_hour <= start < first_hour + WEEK
        for_daily = today <= day < today + WEEK
        if not (for_hourly or for_daily):
            continue
        values = {
            "datetime": start.isoformat(),
            **_numbers(instantaneous, INSTANT),
            **_numbers(end, PRECEDING_HOUR),
        }
        if (
            condition := _condition(
                instantaneous.get("weather_code"), instantaneous.get("is_day")
            )
        ) is not None:
            values["condition"] = condition
        energy = None
        if solar is not None:
            energy = solar_energy(
                end.get("global_tilted_irradiance"),
                instantaneous.get("temperature_2m"),
                instantaneous.get("wind_speed_10m"),
                solar,
            )
        if for_hourly:
            hourly.append(values)
            if solar is not None:
                solar_hourly[start.isoformat()] = (
                    round(energy, 3) if energy is not None else None
                )
        if for_daily:
            per_day[day].append((values, end.get("sunshine_duration"), energy))

    if not any("native_temperature" in hour for hour in hourly):
        raise ValueError("Missing hourly temperature")
    days = [
        _summarize_day(
            today + timedelta(days=i), timezone, per_day[today + timedelta(days=i)]
        )
        for i in range(7)
    ]
    quarters = _timeseries(payload.get("minutely_15"))
    window_start = datetime.fromtimestamp(int(now.timestamp()) // 900 * 900, UTC)
    precipitation = [
        (end - QUARTER, amount)
        for end, row in sorted(quarters.items())
        if now < end <= window_start + timedelta(hours=6)
        and (amount := row.get("precipitation")) is not None
    ]
    next_precipitation = next(
        (max(start, now) for start, amount in precipitation if amount >= 0.1), None
    )
    return SiteForecast(
        current,
        hourly,
        solar_hourly,
        days,
        now,
        next_precipitation,
        len(precipitation) == 24,
    )
