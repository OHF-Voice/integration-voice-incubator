"""The timers: a timer list (Home Assistant's timer_list entity, kept in
memory) for each area a satellite is in -- every satellite there shares it --
and one on each satellite in no area.

An area's list ("Kitchen timers", ``timer_list.kitchen_timers``) is also
on its satellite's device when there is just one. A satellite's own
list is on its device ("Desk Timers"). They follow the satellites: one
moved into an area uses the area's (its own goes, with any timer on it),
one moved out of every area has its own again, and an area's list goes
with the last satellite there, and is renamed with its area. Timers are
held in memory: they do not survive a restart.

Being Home Assistant's own timer lists, they show on its timers card, its
timer_list.timer_* triggers follow them, and its Assist finds their timers
("how long is left on the pizza timer?") by area, as it does any device's.
Before Home Assistant had timer lists, this integration brought a copy of
them, as ``voice_timer_list`` entities: ``migrate`` moves those to timer_list
entities with the same object ids, names and areas.
"""

from __future__ import annotations

import asyncio
from typing import Any

from homeassistant.components.timer_list import DOMAIN as TIMER_LIST_DOMAIN, InMemoryTimerListEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
from homeassistant.helpers.entity_platform import (
    AddConfigEntryEntitiesCallback,
    EntityPlatform,
    async_get_current_platform,
)

from .const import DOMAIN
from .satellites import Satellite, Satellites, VoiceIncubatorConfigEntry

OLD_DOMAIN = "voice_timer_list"
"""The domain of the timer lists this integration brought before Home
Assistant had its own."""


def area_unique_id(area_id: str) -> str:
    return f"area_{area_id}_timers"


@callback
def migrate(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Move the old voice_timer_list entities to timer_list ones: the same
    object id (``voice_timer_list.kitchen_timers`` is now
    ``timer_list.kitchen_timers``), name, area, aliases and labels. Their
    timers were in memory, so none is lost but those running now."""
    entities = er.async_get(hass)
    for old in er.async_entries_for_config_entry(entities, entry.entry_id):
        if old.domain != OLD_DOMAIN:
            continue
        object_id = old.entity_id.split(".", 1)[1]
        entities.async_remove(old.entity_id)
        if entities.async_get_entity_id(TIMER_LIST_DOMAIN, DOMAIN, old.unique_id) is not None:
            continue
        new = entities.async_get_or_create(
            TIMER_LIST_DOMAIN,
            DOMAIN,
            old.unique_id,
            suggested_object_id=object_id,
            config_entry=entry,
            device_id=old.device_id,
        )
        entities.async_update_entity(
            new.entity_id,
            name=old.name,
            area_id=old.area_id,
            aliases=old.aliases,
            labels=old.labels,
            icon=old.icon,
            hidden_by=old.hidden_by,
            disabled_by=old.disabled_by,
            categories=old.categories,
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VoiceIncubatorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """A list for each satellite's area, and for each satellite in none:
    now, and as satellites come and move."""
    satellites = entry.runtime_data
    lists = satellites.timer_lists = TimerLists(hass, satellites, async_get_current_platform())
    await lists.async_update()

    @callback
    def changed(_event: Event[Any]) -> None:
        hass.async_create_task(lists.async_update())

    entry.async_on_unload(hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, changed))
    entry.async_on_unload(hass.bus.async_listen(ar.EVENT_AREA_REGISTRY_UPDATED, changed))


class TimerLists:
    """The lists there are, kept to where the satellites are."""

    def __init__(self, hass: HomeAssistant, satellites: Satellites, platform: EntityPlatform) -> None:
        self.hass = hass
        self.satellites = satellites
        self.platform = platform
        self.areas: dict[str, AreaTimerList] = {}
        self.own: dict[str, VoiceTimerList] = {}
        """By satellite id."""
        self._lock = asyncio.Lock()

    def area_of(self, satellite: Satellite) -> str | None:
        return self.satellites.area_of(satellite)

    def entity_id(self, satellite: Satellite) -> str | None:
        """The list the satellite uses: its area's, else its own."""
        area_id = self.area_of(satellite)
        unique_id = area_unique_id(area_id) if area_id else satellite.timer_list_unique_id
        return er.async_get(self.hass).async_get_entity_id(TIMER_LIST_DOMAIN, DOMAIN, unique_id)

    async def async_update(self) -> None:
        async with self._lock:
            satellites = self.satellites.all()
            where = {s.id: self.area_of(s) for s in satellites}
            members: dict[str, list[str]] = {}
            for satellite_id, area_id in where.items():
                if area_id is not None:
                    members.setdefault(area_id, []).append(satellite_id)
            areas = set(members)
            alone = {s.id: s for s in satellites if where[s.id] is None}
            names = ar.async_get(self.hass)
            entities = er.async_get(self.hass)

            def name_of(area_id: str) -> str:
                area = names.async_get_area(area_id)
                return area.name if area is not None else area_id

            added: list[InMemoryTimerListEntity] = []
            for area_id in sorted(areas - set(self.areas)):
                self.areas[area_id] = AreaTimerList(area_id, name_of(area_id))
                added.append(self.areas[area_id])
            for satellite_id in sorted(set(alone) - set(self.own)):
                self.own[satellite_id] = VoiceTimerList(alone[satellite_id])
                added.append(self.own[satellite_id])
            for area_id in set(self.areas) - areas:
                self._remove(self.areas.pop(area_id).entity_id)
            # In an area now: its own list goes, even one from before areas had them.
            for satellite in satellites:
                if where[satellite.id] is not None:
                    gone = self.own.pop(satellite.id, None)
                    self._remove(
                        gone.entity_id if gone is not None
                        else entities.async_get_entity_id(TIMER_LIST_DOMAIN, DOMAIN, satellite.timer_list_unique_id)
                    )
            for area_id, timer_list in self.areas.items():
                if timer_list.hass is not None and timer_list.name != f"{name_of(area_id)} timers":
                    timer_list.rename(name_of(area_id))
            if added:
                await self.platform.async_add_entities(added)

            # Assist looks for a timer list on the calling device both when
            # offering timer tools and when starting a timer. Link the existing
            # list only while the area has one satellite. A shared list has no
            # single owner. Keep the entity and its running timers either way.
            devices = dr.async_get(self.hass)
            for area_id, ids in members.items():
                entity_id = entities.async_get_entity_id(TIMER_LIST_DOMAIN, DOMAIN, area_unique_id(area_id))
                if entity_id is None or (entity := entities.async_get(entity_id)) is None:
                    continue
                device = None
                if len(ids) == 1:
                    device = devices.async_get_device_by_identifier(
                        (DOMAIN, ids[0]), self.satellites.entry.entry_id
                    )
                device_id = device.id if device is not None else None
                if entity.device_id != device_id:
                    entities.async_update_entity(entity_id, device_id=device_id)

    def _remove(self, entity_id: str | None) -> None:
        entities = er.async_get(self.hass)
        if entity_id and entities.async_get(entity_id) is not None:
            entities.async_remove(entity_id)


class VoiceTimerList(InMemoryTimerListEntity):
    """A satellite's own timers, in no area."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:timer-outline"

    def __init__(self, satellite: Satellite) -> None:
        super().__init__()
        self._attr_name = "Timers"
        self._attr_unique_id = satellite.timer_list_unique_id
        self._attr_device_info = satellite.device_info()


class AreaTimerList(InMemoryTimerListEntity):
    """An area's timers, which every satellite there shares."""

    _attr_icon = "mdi:timer-outline"

    def __init__(self, area_id: str, area_name: str) -> None:
        super().__init__()
        self._attr_name = f"{area_name} timers"
        self._attr_unique_id = area_unique_id(area_id)
        self.area = area_id

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Keep the area explicit even when the list is shared.
        if self.registry_entry is not None and self.registry_entry.area_id is None:
            er.async_get(self.hass).async_update_entity(self.entity_id, area_id=self.area)

    @callback
    def rename(self, area_name: str) -> None:
        self._attr_name = f"{area_name} timers"
        self.async_write_ha_state()
