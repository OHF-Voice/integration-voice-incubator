"""Each area a satellite is in has three switches, and a satellite in no
area its own Timer ringing.

**Timer ringing**, as the Voice PE's own firmware has: on while a timer, an
alarm or a reminder rings on a satellite in the area (the app says so) --
every satellite there rings the area's timers alike. Turned off in Home
Assistant, the ringing stops there, as "stop" or the center button would stop
it -- and on every other satellite ringing the same timers. Turned on, the
area's satellites ring as for a timer, with none to name. A satellite in no
area has its own, on its device, for itself.

**Do not disturb**: on, the app keeps out what other areas send there:
announcements, intercom calls, and music that would start or get louder (the
app's voice_incubator/actions.py). What is said in the area itself still works
there.

**Night mode**: on, the satellites there keep light and sound to a minimum
(the app's voice_incubator/night.py): a command that acts answers with a dim
blink, a question or a confirmation is said quietly, and nothing comes in
from other areas -- night mode is do not disturb too. Timers and alarms
still ring.

The areas are those of the satellites' devices: an area's switches come with the
first satellite in an area and go with the last, and are renamed with their
area. Each is in its area; do not disturb and night mode keep their state
across restarts. A satellite's own Timer ringing goes when it moves into an
area, and comes back when it leaves every area.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN
from .satellites import Satellite, Satellites, VoiceIncubatorConfigEntry


@dataclass(frozen=True)
class Kind:
    """One of an area's switches."""

    key: str
    """Its unique id's prefix, and the runtime data's dict of them (by area)."""
    name: str
    icon: str


DO_NOT_DISTURB = Kind("do_not_disturb", "do not disturb", "mdi:minus-circle-outline")
NIGHT_MODE = Kind("night_mode", "night mode", "mdi:weather-night")
TIMER_RINGING = Kind("timer_ringing", "timer ringing", "mdi:timer-alert")
KINDS = (DO_NOT_DISTURB, NIGHT_MODE)
"""The area switches the app reads (``describe``)."""


def own_ringing_unique_id(satellite_id: str) -> str:
    return f"{satellite_id}_timer_ringing"


async def async_setup_entry(
    hass: HomeAssistant, entry: VoiceIncubatorConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Each kind of area switch for each satellite's area, and a Timer ringing
    for each satellite in no area: now, and as they change."""
    satellites = entry.runtime_data
    kinds: dict[Kind, dict[str, Any]] = {
        DO_NOT_DISTURB: satellites.do_not_disturb,
        NIGHT_MODE: satellites.night_mode,
        TIMER_RINGING: satellites.area_ringing,
    }

    def make(kind: Kind, area_id: str, area_name: str) -> SwitchEntity:
        if kind is TIMER_RINGING:
            return AreaRingingSwitch(satellites, area_id, area_name)
        return AreaSwitch(kind, area_id, area_name)

    @callback
    def update(_event: Event[Any] | None = None) -> None:
        where = {s.id: satellites.area_of(s) for s in satellites.all()}
        areas = {a for a in where.values() if a}
        registry = ar.async_get(hass)
        entities = er.async_get(hass)

        def remove(entity_id: str | None) -> None:
            if entity_id and entities.async_get(entity_id) is not None:
                entities.async_remove(entity_id)

        added: list[SwitchEntity] = []
        for kind, switches in kinds.items():
            for area_id in sorted(areas - set(switches)):
                area = registry.async_get_area(area_id)
                if area is not None:
                    switches[area_id] = make(kind, area_id, area.name)
                    added.append(switches[area_id])
            for area_id in set(switches) - areas:
                remove(switches.pop(area_id).entity_id)
            for area_id, switch in switches.items():
                area = registry.async_get_area(area_id)
                if area is not None and switch.hass is not None and switch.name != f"{area.name} {kind.name}":
                    switch.rename(area.name)
        # A satellite's own Timer ringing only while it is in no area -- in
        # one, its area's is it (and one from before areas had them goes).
        for satellite in satellites.all():
            if where[satellite.id] is None and satellite.id not in satellites.ringing:
                satellites.ringing[satellite.id] = RingingSwitch(satellites, satellite)
                added.append(satellites.ringing[satellite.id])
            elif where[satellite.id] is not None:
                gone = satellites.ringing.pop(satellite.id, None)
                remove(
                    gone.entity_id if gone is not None
                    else entities.async_get_entity_id("switch", DOMAIN, own_ringing_unique_id(satellite.id))
                )
        if added:
            async_add_entities(added)
        satellites.show_ringing()

    satellites.on_added = lambda _added: update()
    update()
    entry.async_on_unload(hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, update))
    entry.async_on_unload(hass.bus.async_listen(ar.EVENT_AREA_REGISTRY_UPDATED, update))


class AreaSwitch(SwitchEntity, RestoreEntity):
    """An area's do not disturb, or its night mode."""

    _attr_should_poll = False

    def __init__(self, kind: Kind, area_id: str, area_name: str) -> None:
        self.kind = kind
        self.area = area_id
        self._attr_unique_id = f"{kind.key}_{area_id}"
        self._attr_name = f"{area_name} {kind.name}"
        self._attr_icon = kind.icon
        self._attr_is_on = False

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        self._attr_is_on = last is not None and last.state == STATE_ON
        # In its area: no device carries it there.
        if self.registry_entry is not None and self.registry_entry.area_id is None:
            er.async_get(self.hass).async_update_entity(self.entity_id, area_id=self.area)

    @callback
    def rename(self, area_name: str) -> None:
        self._attr_name = f"{area_name} {self.kind.name}"
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._attr_is_on = False
        self.async_write_ha_state()


class Ringing(SwitchEntity):
    """Timer ringing: on while one of its satellites rings; off stops them,
    on rings them."""

    _attr_should_poll = False
    _attr_icon = TIMER_RINGING.icon

    def __init__(self, satellites: Satellites) -> None:
        self.satellites = satellites
        self._attr_is_on = False

    def members(self) -> list[str]:
        """Its satellites (ids)."""
        raise NotImplementedError

    @callback
    def update_ringing(self) -> None:
        ringing = bool(self.satellites.ringing_now.intersection(self.members()))
        if self._attr_is_on == ringing:
            return
        self._attr_is_on = ringing
        if self.hass is not None:
            self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.update_ringing()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Ring its satellites: on once the app says one rings."""
        if not self.satellites.ask_app(self.members(), ring=True):
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="app_not_connected")

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop its satellites' ringing (with no app, nothing rings)."""
        members = self.members()
        self.satellites.ask_app(members, ring=False)
        self.satellites.stopped(members)


class AreaRingingSwitch(Ringing):
    """An area's Timer ringing: its satellites ring its timers alike."""

    def __init__(self, satellites: Satellites, area_id: str, area_name: str) -> None:
        super().__init__(satellites)
        self.area = area_id
        self._attr_unique_id = f"{TIMER_RINGING.key}_{area_id}"
        self._attr_name = f"{area_name} {TIMER_RINGING.name}"

    def members(self) -> list[str]:
        return self.satellites.in_area(self.area)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # In its area: no device carries it there.
        if self.registry_entry is not None and self.registry_entry.area_id is None:
            er.async_get(self.hass).async_update_entity(self.entity_id, area_id=self.area)

    @callback
    def rename(self, area_name: str) -> None:
        self._attr_name = f"{area_name} {TIMER_RINGING.name}"
        self.async_write_ha_state()


class RingingSwitch(Ringing):
    """The Timer ringing of a satellite in no area, on its device."""

    _attr_has_entity_name = True
    _attr_name = "Timer ringing"

    def __init__(self, satellites: Satellites, satellite: Satellite) -> None:
        super().__init__(satellites)
        self.satellite_id = satellite.id
        self._attr_unique_id = own_ringing_unique_id(satellite.id)
        self._attr_device_info = satellite.device_info()

    def members(self) -> list[str]:
        return [self.satellite_id]


def describe(switches: dict[str, AreaSwitch]) -> dict[str, dict[str, Any]]:
    """Each area's switch and whether it is on, for the app."""
    return {
        area_id: {"entity_id": s.entity_id, "on": bool(s.is_on)}
        for area_id, s in sorted(switches.items())
        if s.entity_id is not None
    }
