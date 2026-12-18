"""Tests for parsing Infoclimat API (version 2) responses."""
import json

import pytest
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.infoclimat import InfoclimatDataUpdateCoordinator

from .conftest import API_URL, NOW, load_fixture

pytestmark = pytest.mark.freeze_time(NOW)


async def _fetch(hass, aioclient_mock, station_id, body, status=200):
    """Run one coordinator update against a mocked API response."""
    text = body if isinstance(body, str) else json.dumps(body)
    aioclient_mock.get(API_URL, text=text, status=status)
    coordinator = InfoclimatDataUpdateCoordinator(hass, token="test-token", station_id=station_id)
    return await coordinator._async_update_data()


async def test_request_uses_api_version_2(hass, aioclient_mock):
    """The request asks for API version 2, the station and the token."""
    await _fetch(hass, aioclient_mock, "000N3", load_fixture("v2_000N3_crest.json"))

    url = aioclient_mock.mock_calls[0][1]
    assert url.query["version"] == "2"
    assert url.query["stations[]"] == "000N3"
    assert url.query["token"] == "test-token"


async def test_parse_full_station(hass, aioclient_mock):
    """A StatIC station with every instrument gives every sensor."""
    data = await _fetch(hass, aioclient_mock, "000N3", load_fixture("v2_000N3_crest.json"))

    assert data == {
        "temperature": -1.3,
        "humidite": 88,
        "point_de_rosee": -3.3,
        "pression": 1032.6,
        "vent_moyen": 25.7,
        "vent_rafales": 41.8,  # from vent_rafales_10min
        "direction_vent": 334,
        "pluie_1h": 0.0,  # only reported on the hour: taken from 17:00
        "pluie_cumul": 0.0,
        "pluie_intensite": 0.0,
        "rayonnement_solaire": 0.0,  # "uv" field, W/m²
    }


async def test_parse_second_station(hass, aioclient_mock):
    """Values come from the latest observation of another station."""
    data = await _fetch(hass, aioclient_mock, "00004", load_fixture("v2_00004_granges.json"))

    assert data["temperature"] == 0.1
    assert data["pression"] == 1034.1
    assert data["vent_rafales"] == 16.1
    assert set(data) == {
        "temperature", "humidite", "point_de_rosee", "pression", "vent_moyen",
        "vent_rafales", "direction_vent", "pluie_1h", "pluie_cumul",
        "pluie_intensite", "rayonnement_solaire",
    }


async def test_missing_instruments_give_no_value(hass, aioclient_mock):
    """Fields that are always null are left out, so no sensor is created."""
    body = load_fixture("v2_000N3_crest.json")
    for obs in body["hourly"]["000N3"]:
        obs["humidite"] = None
        obs["uv"] = None

    data = await _fetch(hass, aioclient_mock, "000N3", body)

    assert "humidite" not in data
    assert "rayonnement_solaire" not in data
    assert data["temperature"] == -1.3


async def test_gusts_fall_back_to_vent_rafales(hass, aioclient_mock):
    """Synoptic stations report gusts in vent_rafales instead of vent_rafales_10min."""
    body = load_fixture("v2_000N3_crest.json")
    for obs in body["hourly"]["000N3"]:
        obs["vent_rafales"] = obs.pop("vent_rafales_10min")
        obs["vent_rafales"] = 55.0 if obs["dh_utc"].endswith("17:50:00") else obs["vent_rafales"]

    data = await _fetch(hass, aioclient_mock, "000N3", body)

    assert data["vent_rafales"] == 55.0


async def test_invalid_values_fall_back_to_previous_observation(hass, aioclient_mock):
    """Out-of-range and non-numeric values are skipped, not reported."""
    body = load_fixture("v2_000N3_crest.json")
    latest = body["hourly"]["000N3"][-1]
    latest.update(temperature=-999, humidite="abc", uv=99999, vent_direction=361)

    data = await _fetch(hass, aioclient_mock, "000N3", body)

    assert data["temperature"] == -1.2  # 17:40 observation
    assert data["humidite"] == 88
    assert data["rayonnement_solaire"] == 0.0
    assert data["direction_vent"] == 360


async def test_values_older_than_two_hours_are_ignored(hass, aioclient_mock):
    """A field last reported more than 2h before the latest observation is dropped."""
    body = load_fixture("v2_000N3_crest.json")
    for obs in body["hourly"]["000N3"]:
        if obs["dh_utc"] >= "2026-12-08 15:50:00":
            obs["pluie_1h"] = None

    data = await _fetch(hass, aioclient_mock, "000N3", body)

    assert "pluie_1h" not in data


async def test_observations_out_of_order_are_sorted(hass, aioclient_mock):
    """The latest observation is chosen by timestamp, not by list position."""
    body = load_fixture("v2_000N3_crest.json")
    body["hourly"]["000N3"].reverse()

    data = await _fetch(hass, aioclient_mock, "000N3", body)

    assert data["temperature"] == -1.3


@pytest.mark.freeze_time("2026-12-08 21:00:00+00:00")
async def test_stale_station_fails(hass, aioclient_mock):
    """A station whose latest observation is over 3h old is not reporting."""
    with pytest.raises(UpdateFailed, match="000N3 is not reporting.*2026-12-08 17:50:00 UTC"):
        await _fetch(hass, aioclient_mock, "000N3", load_fixture("v2_000N3_crest.json"))


async def test_offline_station_fails(hass, aioclient_mock):
    """Real response for 000Z2 (offline since 2026-09-17): no observations."""
    with pytest.raises(UpdateFailed, match="No observations.*000Z2.*station may be offline"):
        await _fetch(hass, aioclient_mock, "000Z2", load_fixture("v2_000Z2_offline.json"))


async def test_api_error_is_reported(hass, aioclient_mock):
    """Errors returned by the API end up in the message."""
    with pytest.raises(UpdateFailed, match="Station 07149 not allowed here"):
        await _fetch(hass, aioclient_mock, "07149", load_fixture("v2_07149_not_allowed.json"))


@pytest.mark.parametrize(
    ("body", "status", "message"),
    [
        ("Wrong ip address", 200, "bound to another IP address"),
        ("Could not authenticate", 200, "authentication failed"),
        ("oops", 500, "HTTP status 500"),
        ("<html>not json</html>", 200, "Invalid JSON"),
        ("[]", 200, "Invalid response format"),
    ],
)
async def test_bad_responses_fail(hass, aioclient_mock, body, status, message):
    """Errors from the API are turned into clear UpdateFailed messages."""
    with pytest.raises(UpdateFailed, match=message):
        await _fetch(hass, aioclient_mock, "000N3", body, status=status)
