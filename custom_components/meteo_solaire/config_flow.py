"""Config and options forms for Météo Solaire."""

from dataclasses import asdict

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)

from .coordinator import DOMAIN, NAME
from .forecast import SolarSettings

_DEFAULTS = asdict(SolarSettings())


def _schema(settings: dict) -> vol.Schema:
    fields = {
        "power_w": (0, 1_000_000, "Wc"),
        "tilt": (0, 90, "°"),
        "azimuth": (0, 360, "°"),
        "losses": (0, 100, "%"),
        "inverter_w": (0, 1_000_000, "W"),
    }
    return vol.Schema(
        {
            vol.Required(key, default=settings[key]): NumberSelector(
                NumberSelectorConfig(
                    min=minimum,
                    max=maximum,
                    step="any",
                    unit_of_measurement=unit,
                    mode=NumberSelectorMode.BOX,
                )
            )
            for key, (minimum, maximum, unit) in fields.items()
        }
    )


class MeteoSolaireConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a single forecast for the Home Assistant home zone."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> ConfigFlowResult:
        await self.async_set_unique_id("home")
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title=NAME, data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema(_DEFAULTS))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlowWithReload:
        return MeteoSolaireOptionsFlow()


class MeteoSolaireOptionsFlow(OptionsFlowWithReload):
    """Update array parameters without reinstalling the integration."""

    async def async_step_init(self, user_input: dict | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        settings = _DEFAULTS | self.config_entry.data | self.config_entry.options
        return self.async_show_form(step_id="init", data_schema=_schema(settings))
