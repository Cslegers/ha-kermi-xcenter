"""Button platform — resetting alarms and warnings through the web interface.

Created only where the options allow changing settings and the controller offers
them. Disabled by default: a reset hides why something stopped.
"""

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import KermiConfigEntry
from .entity import KermiWebControlEntity, async_add_web_extras
from .web import KermiWebCoordinator


@dataclass(frozen=True, kw_only=True)
class KermiButtonDescription(ButtonEntityDescription):
    """Describes something to trigger."""

    module: str
    control: str
    """Key of the setting in the library's ``WEB_CONTROLS``."""


BUTTONS: tuple[KermiButtonDescription, ...] = tuple(
    KermiButtonDescription(
        key=f"web_control_{control}",
        translation_key=control,
        module="heat_pump",
        control=control,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
    )
    for control in ("alarm_reset", "warning_reset")
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KermiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons the controller offers."""
    async_add_web_extras(
        entry,
        async_add_entities,
        BUTTONS,
        lambda description: description.control,
        KermiButton,
        controls=True,
    )


class KermiButton(KermiWebControlEntity, ButtonEntity):
    """Something to trigger."""

    entity_description: KermiButtonDescription

    def __init__(
        self, coordinator: KermiWebCoordinator, description: KermiButtonDescription
    ) -> None:
        """Initialize the button."""
        super().__init__(
            coordinator, description, description.module, description.control
        )

    async def async_press(self) -> None:
        """Trigger it."""
        await self._async_set(True)
