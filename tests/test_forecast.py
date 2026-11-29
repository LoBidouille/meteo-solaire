import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "custom_components" / "meteo_solaire")
)

from forecast import SolarSettings, build_forecast, forecast_params, solar_energy

PARIS = ZoneInfo("Europe/Paris")
HOUR = timedelta(hours=1)
SOLAR = SolarSettings(power_w=4000, tilt=30, azimuth=270)


def payload(now, *, irradiance=500):
    reference = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start = reference - timedelta(days=1)
    times = [int((start + HOUR * i).timestamp()) for i in range(240)]
    quarter = int(now.timestamp()) // 900 * 900
    return {
        "current": {
            "time": quarter,
            "weather_code": 0,
            "is_day": 0,
            "temperature_2m": 15,
        },
        "hourly": {
            "time": times,
            "temperature_2m": [20] * 240,
            "weather_code": [0] * 240,
            "is_day": [1] * 240,
            "wind_speed_10m": [18] * 240,
            "wind_gusts_10m": [33] * 240,
            "precipitation": [1] * 240,
            "precipitation_probability": [55] * 240,
            "sunshine_duration": [1800] * 240,
            "global_tilted_irradiance": [irradiance] * 240,
        },
        "minutely_15": {
            "time": [quarter + 900 * i for i in range(25)],
            "precipitation": [0.5, 0.0, 0.2, *([0.0] * 22)],
        },
    }


class ForecastTests(unittest.TestCase):
    def test_site_parameters_and_azimuth_convention(self):
        params = forecast_params(48.85, 2.35, SOLAR)
        self.assertEqual((params["tilt"], params["azimuth"]), (30, 90))
        self.assertEqual(params["timezone"], "GMT")
        self.assertIn("global_tilted_irradiance", params["hourly"])
        self.assertNotIn(
            "global_tilted_irradiance", forecast_params(48.85, 2.35, None)["hourly"]
        )

    def test_solar_converts_and_clips_ac_energy(self):
        self.assertEqual(solar_energy(0, None, None, SOLAR), 0)
        self.assertIsNone(solar_energy(None, 20, 0, SOLAR))
        self.assertAlmostEqual(solar_energy(500, 20, 18, SOLAR), 1.6962918919)
        limited = SolarSettings(power_w=4000, tilt=30, azimuth=270, inverter_w=1000)
        self.assertEqual(solar_energy(1000, 20, 18, limited), 1)

    def test_hourly_periods_use_accumulations_from_the_end_of_the_interval(self):
        now = datetime(2026, 11, 29, 15, 37, tzinfo=UTC)
        raw = payload(now)
        index = raw["hourly"]["time"].index(int(now.replace(minute=0).timestamp()))
        raw["hourly"]["precipitation"][index : index + 2] = [19, 2.6]
        raw["hourly"]["temperature_2m"][index : index + 2] = [15, 17]
        result = build_forecast(raw, now, PARIS, SOLAR)
        self.assertEqual(result.hourly[0]["native_precipitation"], 2.6)
        self.assertEqual(result.hourly[0]["native_temperature"], 15)
        self.assertEqual((len(result.hourly), len(result.days)), (168, 7))
        self.assertEqual(result.current["condition"], "clear-night")
        self.assertEqual(result.next_precipitation, now.replace(minute=45))

    def test_local_daily_totals_on_both_clock_changes(self):
        for date, expected_hours in (
            (datetime(2026, 3, 29, tzinfo=UTC), 23),
            (datetime(2026, 10, 25, tzinfo=UTC), 25),
        ):
            with self.subTest(date=date):
                result = build_forecast(payload(date), date, PARIS, SOLAR)
                today = result.days[0]
                self.assertEqual(today.weather["native_precipitation"], expected_hours)
                self.assertEqual(today.sunshine_hours, expected_hours / 2)
                self.assertAlmostEqual(
                    today.solar_kwh, expected_hours * 1.6962918919, places=2
                )
                self.assertEqual(result.days[1].weather["native_precipitation"], 24)

    def test_missing_optional_data_does_not_turn_into_zero(self):
        now = datetime(2026, 11, 29, 15, 37, tzinfo=UTC)
        raw = payload(now, irradiance=None)
        raw["hourly"]["precipitation"] = [None] * 240
        raw["minutely_15"]["precipitation"] = [None] * 25
        raw["minutely_15"]["precipitation"][6] = 0.0
        result = build_forecast(raw, now, PARIS, SOLAR)
        self.assertIsNone(result.days[0].solar_kwh)
        self.assertIsNone(result.days[0].weather.get("native_precipitation"))
        self.assertIsNone(result.next_precipitation)
        self.assertFalse(result.precipitation_available)

    def test_missing_required_weather_is_rejected(self):
        now = datetime(2026, 11, 29, 15, 37, tzinfo=UTC)
        raw = payload(now)
        raw["hourly"]["temperature_2m"] = [None] * 240
        with self.assertRaises(ValueError):
            build_forecast(raw, now, PARIS, SOLAR)


if __name__ == "__main__":
    unittest.main()
