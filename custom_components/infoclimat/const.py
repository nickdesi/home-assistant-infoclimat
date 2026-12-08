"""Constants for the Infoclimat integration."""
from datetime import timedelta
import logging

DOMAIN = "infoclimat"
LOGGER = logging.getLogger(__package__)

DEFAULT_SCAN_INTERVAL = timedelta(minutes=10)

CONF_TOKEN = "token"
CONF_STATION_ID = "station_id"
CONF_STATION_NAME = "station_name"

# Map JSON keys to sensor specifications: (device_class, unit, state_class, icon)
SENSOR_TYPES = {
    "temperature": ("temperature", "°C", "measurement", "mdi:thermometer"),
    "humidite": ("humidity", "%", "measurement", "mdi:water-percent"),
    "point_de_rosee": ("temperature", "°C", "measurement", "mdi:thermometer-water"),
    "pression": ("pressure", "hPa", "measurement", "mdi:gauge"),
    "vent_moyen": ("wind_speed", "km/h", "measurement", "mdi:weather-windy"),
    "vent_rafales": ("wind_speed", "km/h", "measurement", "mdi:weather-windy-gusty"),
    "direction_vent": (None, "°", "measurement", "mdi:compass"),
    "pluie_1h": ("precipitation", "mm", "measurement", "mdi:weather-rainy"),
    "pluie_cumul": ("precipitation", "mm", "total_increasing", "mdi:weather-rainy"),
    "pluie_intensite": ("precipitation_intensity", "mm/h", "measurement", "mdi:weather-pouring"),
    "rayonnement_solaire": ("irradiance", "W/m²", "measurement", "mdi:solar-power"),
}
