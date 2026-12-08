"""Tests for the Infoclimat sensors created from a real API response."""
import pytest
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.infoclimat.const import CONF_STATION_ID, CONF_TOKEN, DOMAIN

from .conftest import API_URL, NOW, load_fixture

pytestmark = pytest.mark.freeze_time(NOW)


async def _setup(hass, aioclient_mock, station_id, fixture):
    aioclient_mock.get(API_URL, json=load_fixture(fixture))
    entry = MockConfigEntry(
        domain=DOMAIN, data={CONF_TOKEN: "test-token", CONF_STATION_ID: station_id}
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_sensors_created_with_units(hass, aioclient_mock):
    """Every sensor of a full station is created with the API's value and unit."""
    entry = await _setup(hass, aioclient_mock, "000N3", "v2_000N3_crest.json")
    assert entry.state.value == "loaded"

    expected = {
        "temperature": ("-1.3", "°C"),
        "humidite": ("88", "%"),
        "point_de_rosee": ("-3.3", "°C"),
        "pression": ("1032.6", "hPa"),
        "vent_moyen": ("25.7", "km/h"),
        "vent_rafales": ("41.8", "km/h"),
        "direction_vent": ("334", "°"),
        "pluie_1h": ("0.0", "mm"),
        "pluie_cumul": ("0.0", "mm"),
        "pluie_intensite": ("0.0", "mm/h"),
        "rayonnement_solaire": ("0.0", "W/m²"),
    }
    registry = er.async_get(hass)
    assert len(er.async_entries_for_config_entry(registry, entry.entry_id)) == len(expected)
    for key, (value, unit) in expected.items():
        entity_id = registry.async_get_entity_id("sensor", DOMAIN, f"infoclimat_000N3_{key}")
        assert entity_id is not None, key
        state = hass.states.get(entity_id)
        assert state is not None, key
        assert state.state == value, key
        assert state.attributes["unit_of_measurement"] == unit, key


async def test_offline_station_retries_setup(hass, aioclient_mock):
    """The reported bug: an offline station leaves the entry in setup retry."""
    entry = await _setup(hass, aioclient_mock, "000Z2", "v2_000Z2_offline.json")

    assert entry.state.value == "setup_retry"
    assert "station may be offline" in entry.reason
