"""Select platform — settings with a few options.

Three are on Modbus: the heating circuit's operating type and how the external
heat generator may be used for heating and hot water. Those of the web interface
exist only where the options allow changing settings and the controller offers
them; see the library's ``web_controls``.
"""

from dataclasses import dataclass
from enum import IntEnum

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import KermiConfigEntry, KermiCoordinator
from .entity import (
    HEATING_CIRCUIT,
    HOT_WATER,
    KermiEntity,
    KermiWebControlEntity,
    async_add_web_extras,
    module_serves,
)
from .vendor.kermi_xcenter_modbus.enums import ExternalHeatGeneratorMode, OperatingType
from .web import KermiWebCoordinator


@dataclass(frozen=True, kw_only=True)
class KermiModbusSelectDescription(SelectEntityDescription):
    """Describes a writable Modbus register with options."""

    module: str
    component: str
    attribute: str
    function: str
    """What the module has to serve for the setting to mean anything."""
    values: dict[str, IntEnum]


def _generator_select(module: str, function: str) -> KermiModbusSelectDescription:
    """Describe how the external heat generator may be used for *function*."""
    attribute = "heating_mode" if function == HEATING_CIRCUIT else "hot_water_mode"
    return KermiModbusSelectDescription(
        key=f"{module}_external_heat_generator_{attribute}",
        translation_key=f"external_heat_generator_{attribute}",
        module=module,
        component="external_heat_generator",
        attribute=attribute,
        function=function,
        values={mode.name.lower(): mode for mode in ExternalHeatGeneratorMode},
        entity_category=EntityCategory.CONFIG,
    )


def _operating_type_select(module: str) -> KermiModbusSelectDescription:
    """Describe the circuit's operating type.

    Value 1 is "Heizen" in the manufacturer's guide for the storage module, but
    "Aus" in its table for the universal module and in the web interface. It may
    stop the heating, so it has to be enabled by hand.
    """
    return KermiModbusSelectDescription(
        key=f"{module}_heating_circuit_operating_type",
        translation_key="circuit_operating_type",
        module=module,
        component=HEATING_CIRCUIT,
        attribute="operating_type",
        function=HEATING_CIRCUIT,
        values={"auto": OperatingType.AUTO, "off": OperatingType.HEATING},
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    )


MODBUS_SELECTS: tuple[KermiModbusSelectDescription, ...] = (
    *(
        _generator_select(module, function)
        for module in ("storage_heating", "storage_hot_water")
        for function in (HEATING_CIRCUIT, HOT_WATER)
    ),
    *(
        _operating_type_select(module)
        for module in ("storage_heating", "storage_hot_water", "universal_module")
    ),
)


@dataclass(frozen=True, kw_only=True)
class KermiSelectDescription(SelectEntityDescription):
    """Describes a setting with options."""

    module: str
    control: str
    """Key of the setting in the library's ``WEB_CONTROLS``."""
    values: dict[str, int]
    """The controller's number for each option."""


SELECTS: tuple[KermiSelectDescription, ...] = (
    KermiSelectDescription(
        key="web_control_circulation_mode",
        translation_key="circulation_mode",
        module="fresh_water",
        control="circulation_mode",
        values={"on_demand": 0, "temperature": 1, "continuous": 3, "off": 4},
    ),
    # Can stop the heating altogether, so it has to be enabled by hand.
    KermiSelectDescription(
        key="web_control_heating_mode",
        translation_key="heating_mode",
        module="storage_heating",
        control="heating_mode",
        values={"curve": 0, "fixed": 1, "off": 2},
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KermiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the selects this installation has."""
    coordinator = entry.runtime_data
    async_add_entities(
        KermiModbusSelect(coordinator, description)
        for description in MODBUS_SELECTS
        if module_serves(coordinator.device, description.module, description.function)
    )
    async_add_web_extras(
        entry,
        async_add_entities,
        SELECTS,
        lambda description: description.control,
        KermiSelect,
        controls=True,
    )


class KermiModbusSelect(KermiEntity, SelectEntity):
    """A writable Modbus register with options."""

    entity_description: KermiModbusSelectDescription

    def __init__(
        self, coordinator: KermiCoordinator, description: KermiModbusSelectDescription
    ) -> None:
        """Initialize the select."""
        super().__init__(
            coordinator, description, description.module, description.component
        )
        self._attr_options = list(description.values)

    @property
    def current_option(self) -> str | None:
        """Return the option in use, or None for one not known here."""
        current = self._value(self.entity_description.attribute)
        return next(
            (
                option
                for option, value in self.entity_description.values.items()
                if value == current
            ),
            None,
        )

    async def async_select_option(self, option: str) -> None:
        """Choose an option."""
        await self._async_write(
            self.entity_description.attribute, self.entity_description.values[option]
        )


class KermiSelect(KermiWebControlEntity, SelectEntity):
    """A setting with options."""

    entity_description: KermiSelectDescription

    def __init__(
        self, coordinator: KermiWebCoordinator, description: KermiSelectDescription
    ) -> None:
        """Initialize the select."""
        super().__init__(
            coordinator, description, description.module, description.control
        )
        self._attr_options = list(description.values)

    @property
    def current_option(self) -> str | None:
        """Return the option in use, or None for one not known here."""
        return next(
            (
                option
                for option, value in self.entity_description.values.items()
                if value == self._current
            ),
            None,
        )

    async def async_select_option(self, option: str) -> None:
        """Choose an option."""
        await self._async_set(self.entity_description.values[option])
