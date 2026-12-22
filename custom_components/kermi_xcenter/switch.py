"""Switch platform — on/off settings of the web interface.

Created only where the options allow changing settings and the controller offers
them; see the library's ``web_controls``.
"""

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import KermiConfigEntry
from .entity import KermiWebControlEntity, async_add_web_extras
from .vendor.kermi_xcenter_modbus.web_controls import WEB_CONTROLS, ControlKind
from .web import KermiWebCoordinator

#: On/off settings the controller keeps as a number.
_NUMERIC = {item.key for item in WEB_CONTROLS if item.kind is ControlKind.OPTION}


@dataclass(frozen=True, kw_only=True)
class KermiSwitchDescription(SwitchEntityDescription):
    """Describes an on/off setting."""

    module: str
    control: str
    """Key of the setting in the library's ``WEB_CONTROLS``."""


def _config_switch(
    control: str,
    module: str,
    translation_key: str | None = None,
    *,
    enabled: bool = True,
) -> KermiSwitchDescription:
    """Describe a setting that is set once rather than used daily."""
    return KermiSwitchDescription(
        key=f"web_control_{control}",
        translation_key=translation_key or control,
        module=module,
        control=control,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=enabled,
    )


SWITCHES: tuple[KermiSwitchDescription, ...] = (
    KermiSwitchDescription(
        key="web_control_present",
        translation_key="present",
        module="heat_pump",
        control="present",
    ),
    KermiSwitchDescription(
        key="web_control_whisper_mode",
        translation_key="whisper_mode",
        module="heat_pump",
        control="whisper_mode",
    ),
    _config_switch("pv_modulation", "heat_pump"),
    _config_switch("heating_generator_pv", "storage_heating", "generator_pv"),
    _config_switch("hot_water_generator_pv", "storage_hot_water", "generator_pv"),
    _config_switch("tapping_support", "fresh_water"),
    # These can stop the heating or hot water, or are the installer's choice, so
    # they have to be enabled by hand.
    _config_switch("heating_enabled", "storage_heating", enabled=False),
    _config_switch("cooling_enabled", "storage_heating", enabled=False),
    _config_switch("hot_water_enabled", "storage_hot_water", enabled=False),
    _config_switch(
        "heating_generator_comfort",
        "storage_heating",
        "generator_comfort",
        enabled=False,
    ),
    _config_switch(
        "hot_water_generator_comfort",
        "storage_hot_water",
        "generator_comfort",
        enabled=False,
    ),
    _config_switch(
        "heating_generator_on_fault",
        "storage_heating",
        "generator_on_fault",
        enabled=False,
    ),
    _config_switch(
        "hot_water_generator_on_fault",
        "storage_hot_water",
        "generator_on_fault",
        enabled=False,
    ),
    _config_switch("storage_layering", "fresh_water", enabled=False),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KermiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches the controller offers."""
    async_add_web_extras(
        entry,
        async_add_entities,
        SWITCHES,
        lambda description: description.control,
        KermiSwitch,
        controls=True,
    )


class KermiSwitch(KermiWebControlEntity, SwitchEntity):
    """An on/off setting."""

    entity_description: KermiSwitchDescription

    def __init__(
        self, coordinator: KermiWebCoordinator, description: KermiSwitchDescription
    ) -> None:
        """Initialize the switch."""
        super().__init__(
            coordinator, description, description.module, description.control
        )

    @property
    def is_on(self) -> bool | None:
        """Return whether it is on."""
        current = self._current
        return None if current is None else bool(current)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Switch it on."""
        await self._async_switch(on=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Switch it off."""
        await self._async_switch(on=False)

    async def _async_switch(self, *, on: bool) -> None:
        """Send it the way the controller keeps it."""
        await self._async_set(int(on) if self._control in _NUMERIC else on)
