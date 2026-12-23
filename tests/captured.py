"""An installation captured from a real x-center IFM, for the setup tests.

A decode or address mistake shows up as a wrong temperature rather than a
passing test. It has a heat pump, both storage modules and the photovoltaic
feed-in register, but no universal module.
"""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

HOST = "192.168.1.50"

CAPTURE: dict[int, dict[int, int]] = {
    2: {1: 0},
    40: {
        1: 237,
        2: 215,
        3: 215,
        50: 235,
        51: 226,
        52: 0,
        100: 0,
        101: 0,
        102: 0,
        103: 0,
        104: 0,
        105: 0,
        106: 0,
        107: 0,
        108: 0,
        109: 0,
        110: 0,
        111: 0,
        150: 50179,
        151: 59748,
        152: 49898,
        200: 0,
        250: 0,
        300: 0,
        301: 0,
        302: 400,
        303: 550,
    },
    50: {
        1: 360,
        2: 258,
        50: 0,
        51: 0,
        100: 0,
        101: 0,
        102: 480,
        103: 0,
        104: 500,
        150: 1,
        151: 460,
        152: 259,
        153: 1,
        154: 0,
        155: 2,
        156: 0,
        157: 1,
        158: 180,
        159: 160,
        160: 220,
        161: 200,
        162: 0,
        163: 0,
        200: 0,
        201: 0,
        202: 0,
        203: 0,
        250: 360,
        251: 0xD8F1,
        252: 460,
        253: 0xD8F1,
        254: 215,
        255: 180,
        300: 23339,
        301: 301,
    },
    51: {
        1: 0,
        2: 0,
        50: 0,
        51: 0,
        100: 442,
        101: 480,
        102: 480,
        103: 0,
        104: 500,
        150: 9,
        151: 0,
        152: 350,
        153: 0,
        154: 0,
        155: 2,
        156: 0,
        157: 0,
        158: 180,
        159: 160,
        160: 220,
        161: 200,
        162: 0,
        163: 0,
        200: 0,
        201: 0,
        202: 0,
        203: 0,
        250: 444,
        251: 0xD8F1,
        252: 0xD8F1,
        253: 0xD8F1,
        254: 0,
        255: 0,
        300: 0,
        301: 577,
    },
}


async def setup_integration(
    hass: HomeAssistant, entry: MockConfigEntry
) -> MockConfigEntry:
    """Add and set up *entry*."""
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
