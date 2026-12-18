"""Config flow for Infoclimat integration."""
from typing import Any
import voluptuous as vol
import aiohttp
import asyncio

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import homeassistant.util.dt as dt_util

from .const import DOMAIN, CONF_TOKEN, CONF_STATION_ID, LOGGER

class InfoclimatConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Infoclimat."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            station_id = user_input[CONF_STATION_ID].strip()

            # Validate input parameters by calling the Infoclimat API
            session = async_get_clientsession(self.hass)
            today_str = dt_util.now().strftime("%Y-%m-%d")
            
            test_url = (
                "https://www.infoclimat.fr/opendata/?"
                "method=get&format=json&"
                f"stations[]={station_id}&"
                f"start={today_str}&end={today_str}&"
                f"token={token}"
            )

            try:
                async with asyncio.timeout(10):
                    response = await session.get(test_url)
                    if response.status == 200:
                        text_response = await response.text()
                        if "Could not authenticate" in text_response:
                            errors["base"] = "invalid_auth"
                        else:
                            # Try to get station name from GeoJSON
                            station_name = f"Station {station_id}"
                            try:
                                geo_url = "https://www.infoclimat.fr/opendata/stations_xhr.php?format=geojson"
                                geo_resp = await session.get(geo_url)
                                if geo_resp.status == 200:
                                    geo_data = await geo_resp.json()
                                    features = geo_data.get("features", [])
                                    for feat in features:
                                        properties = feat.get("properties", {})
                                        if properties.get("id") == station_id:
                                            station_name = properties.get("name", station_name)
                                            break
                            except Exception as geo_err:
                                LOGGER.warning("Could not fetch station name from GeoJSON: %s", geo_err)

                            # Create configuration entry
                            return self.async_create_entry(
                                title=f"Infoclimat ({station_name})",
                                data={
                                    CONF_TOKEN: token,
                                    CONF_STATION_ID: station_id,
                                },
                            )
                    else:
                        errors["base"] = "cannot_connect"
            except aiohttp.ClientError:
                errors["base"] = "cannot_connect"
            except Exception as err:  # pylint: disable=broad-except
                LOGGER.exception("Unexpected exception in config flow validation: %s", err)
                errors["base"] = "unknown"

        # Show input form
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TOKEN): str,
                    vol.Required(CONF_STATION_ID): str,
                }
            ),
            errors=errors,
        )
