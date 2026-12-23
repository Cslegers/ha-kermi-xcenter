"""Test fixtures for the Kermi x-center integration.

``pytest-homeassistant-custom-component`` registers itself through an entry
point, so it needs no ``pytest_plugins`` declaration here.
"""

from collections.abc import Generator  # noqa: TC003
from unittest.mock import patch

import pytest
from captured import CAPTURE, HOST
from homeassistant.const import CONF_HOST, CONF_PORT
from modbus_connection import ModbusProtocolError
from modbus_connection.mock import MockModbusConnection
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.kermi_xcenter.const import DEFAULT_UNIT_IDS, DOMAIN


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load the integration from custom_components in every test."""
    return


@pytest.fixture
def connection() -> MockModbusConnection:
    """Return a mock connection carrying the captured installation."""
    conn = MockModbusConnection()
    for unit_id, registers in CAPTURE.items():
        unit = conn.for_unit(unit_id)
        for address, value in registers.items():
            unit.holding[address] = value
    # No universal module. A real controller signals that with a truncated
    # frame rather than a Modbus exception, so reproduce that here.
    for address in (150, 250, 300):
        conn.for_unit(30).fail_read(
            address, ModbusProtocolError("Invalid response PDU length")
        )
    return conn


@pytest.fixture
def mock_units(connection: MockModbusConnection) -> Generator[MockModbusConnection]:
    """Hand the integration units from the mock connection."""
    with patch(
        "custom_components.kermi_xcenter.async_get_unit",
        side_effect=lambda _hass, _entry, _params, unit_id: connection.for_unit(
            unit_id
        ),
    ):
        yield connection


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a configured entry for the captured installation."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Kermi x-center",
        data={CONF_HOST: HOST, CONF_PORT: 502, **DEFAULT_UNIT_IDS},
        unique_id=f"{HOST}_502",
    )
