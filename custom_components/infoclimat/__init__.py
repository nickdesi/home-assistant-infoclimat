"""The Infoclimat integration."""
from datetime import datetime, timedelta, timezone
import json
import urllib.parse
import asyncio

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
import homeassistant.util.dt as dt_util

from .const import DOMAIN, LOGGER, DEFAULT_SCAN_INTERVAL, CONF_TOKEN, CONF_STATION_ID

def _round1(value) -> float:
    return round(float(value), 1)


def _to_int(value) -> int:
    return int(round(float(value)))


# Sensor key -> (Infoclimat API fields, in order of preference, cast).
# Field names and units come from the "metadata" block of the API (version=2).
SENSOR_FIELDS = {
    "temperature": (["temperature"], _round1),            # °C
    "humidite": (["humidite"], _to_int),                  # %
    "point_de_rosee": (["point_de_rosee"], _round1),      # °C
    "pression": (["pression"], _round1),                  # hPa, sea level
    "vent_moyen": (["vent_moyen"], _round1),              # km/h
    # StatIC stations report 10 min gusts, synoptic stations report vent_rafales
    "vent_rafales": (["vent_rafales_10min", "vent_rafales"], _round1),  # km/h
    "direction_vent": (["vent_direction"], _to_int),      # degrees
    "pluie_1h": (["pluie_1h"], _round1),                  # mm over the last hour
    "pluie_cumul": (["pluie_cumul_0h"], _round1),         # mm since midnight
    "pluie_intensite": (["pluie_intensite"], _round1),    # mm/h
    # The API names solar radiation "uv" (W/m²); "radiations" is the same quantity
    "rayonnement_solaire": (["radiations", "uv"], _round1),  # W/m²
}

# Physically plausible bounds per sensor: anything outside is treated as a
# sensor fault (or a sentinel value) and ignored rather than reported.
VALID_RANGES = {
    "temperature": (-60, 60),
    "humidite": (0, 100),
    "point_de_rosee": (-70, 50),
    "pression": (850, 1100),
    "vent_moyen": (0, 400),
    "vent_rafales": (0, 500),
    "direction_vent": (0, 360),
    "pluie_1h": (0, 300),
    "pluie_cumul": (0, 2000),
    "pluie_intensite": (0, 1000),
    "rayonnement_solaire": (0, 1500),
}

# Oldest value (relative to the latest observation) a sensor may still report
MAX_FIELD_AGE = timedelta(hours=2)

# Beyond this, the station is considered not reporting: no value is better
# than an old value presented as current.
MAX_OBSERVATION_AGE = timedelta(hours=3)

PLATFORMS = ["sensor"]

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Infoclimat from a config entry."""
    coordinator = InfoclimatDataUpdateCoordinator(
        hass,
        token=entry.data[CONF_TOKEN],
        station_id=entry.data[CONF_STATION_ID],
    )

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


class InfoclimatDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching Infoclimat data."""

    def __init__(self, hass: HomeAssistant, token: str, station_id: str) -> None:
        """Initialize."""
        super().__init__(
            hass,
            LOGGER,
            name=f"Infoclimat {station_id}",
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.token = token
        self.station_id = station_id
        self.session = async_get_clientsession(hass)

    async def _async_update_data(self):
        """Fetch data from Infoclimat API."""
        # Query yesterday and today to ensure we always have data (especially around midnight)
        now_local = dt_util.now()
        yesterday = now_local - timedelta(days=1)
        
        start_str = yesterday.strftime("%Y-%m-%d")
        end_str = now_local.strftime("%Y-%m-%d")

        url = (
            "https://www.infoclimat.fr/opendata/?"
            "version=2&method=get&format=json&"
            f"stations[]={urllib.parse.quote(self.station_id)}&"
            f"start={start_str}&end={end_str}&"
            f"token={urllib.parse.quote(self.token)}"
        )

        try:
            async with asyncio.timeout(15):
                response = await self.session.get(url)
                status = response.status
                text_response = await response.text()
        except Exception as err:
            raise UpdateFailed(f"Communication error with Infoclimat API: {err}") from err

        if status != 200:
            raise UpdateFailed(f"Error fetching data from Infoclimat: HTTP status {status}")
        if "Could not authenticate" in text_response:
            raise UpdateFailed("Infoclimat authentication failed. Please check your token.")
        if "Wrong ip address" in text_response:
            raise UpdateFailed(
                "Infoclimat rejected the request: this token is bound to another IP address."
            )

        try:
            data = json.loads(text_response)
        except ValueError as err:
            raise UpdateFailed(
                f"Invalid JSON received from Infoclimat: {text_response[:200]!r}"
            ) from err

        if not isinstance(data, dict):
            raise UpdateFailed("Invalid response format received from Infoclimat")

        # Observations live under hourly[<station_id>] as a list of records:
        # {"dh_utc": "YYYY-MM-DD HH:MM:SS", "temperature": -1.2, "pression": 1032.9, ...}
        hourly = data.get("hourly") or {}
        observations = [
            obs for obs in hourly.get(self.station_id) or []
            if isinstance(obs, dict) and obs.get("dh_utc")
        ]

        if not observations:
            api_errors = "; ".join(str(e) for e in data.get("errors") or [])
            message = (
                f"No observations returned by Infoclimat for station {self.station_id} "
                f"between {start_str} and {end_str}"
            )
            if api_errors:
                message += f" (API: {api_errors})"
            else:
                message += " (the station may be offline)"
            raise UpdateFailed(message)

        observations.sort(key=lambda obs: obs["dh_utc"])
        latest_time = self._parse_utc(observations[-1]["dh_utc"])
        if dt_util.utcnow() - latest_time > MAX_OBSERVATION_AGE:
            raise UpdateFailed(
                f"Station {self.station_id} is not reporting: latest Infoclimat "
                f"observation is from {observations[-1]['dh_utc']} UTC"
            )

        LOGGER.debug(
            "Latest Infoclimat observation for %s is from %s UTC: %s",
            self.station_id, observations[-1]["dh_utc"], observations[-1],
        )

        # Values are already in the units announced by the API metadata
        # (°C, hPa, %, km/h, degrees, mm). Some fields are only reported at
        # some timestamps (e.g. pluie_1h on the hour), so each sensor takes the
        # most recent non-null value no older than MAX_FIELD_AGE.
        parsed_data = {}
        for sensor_key, (api_keys, cast) in SENSOR_FIELDS.items():
            value = self._latest_value(sensor_key, observations, api_keys, cast, latest_time)
            if value is not None:
                parsed_data[sensor_key] = value

        if not parsed_data:
            raise UpdateFailed(
                f"Infoclimat observations for station {self.station_id} contain no usable values"
            )

        return parsed_data

    def _latest_value(self, sensor_key, observations, api_keys, cast, latest_time):
        """Return the most recent valid value among api_keys, or None.

        Null, unparsable and out-of-range values are skipped; values older than
        MAX_FIELD_AGE relative to the latest observation are never returned.
        """
        low, high = VALID_RANGES[sensor_key]
        for obs in reversed(observations):
            if latest_time - self._parse_utc(obs["dh_utc"]) > MAX_FIELD_AGE:
                return None
            for api_key in api_keys:
                raw = obs.get(api_key)
                if raw is None:
                    continue
                try:
                    value = cast(raw)
                except (TypeError, ValueError):
                    LOGGER.debug("Ignoring unparsable %s value %r", api_key, raw)
                    continue
                if not low <= value <= high:
                    LOGGER.debug(
                        "Ignoring out-of-range %s value %r at %s", api_key, raw, obs["dh_utc"]
                    )
                    continue
                return value
        return None

    @staticmethod
    def _parse_utc(value: str) -> datetime:
        """Parse an Infoclimat dh_utc timestamp."""
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
