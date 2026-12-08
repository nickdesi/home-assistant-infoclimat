"""Shared fixtures for the Infoclimat tests."""
import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"

# Latest observation in the v2 fixtures is 2026-12-08 17:50:00 UTC
NOW = "2026-12-08 18:00:00+00:00"

API_URL = "https://www.infoclimat.fr/opendata/?version=2&method=get&format=json"


def load_fixture(name: str) -> dict:
    """Load a recorded Infoclimat API response."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load custom_components/ in every test."""
    yield
