"""The Voice Incubator integration: satellites as devices, their timer lists,
their areas' Timer ringing, do not disturb and night mode switches, and the
Timer ringing of a satellite in no area."""

from dataclasses import replace
from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory

from homeassistant.components.intent.llm import async_get_tools
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
from homeassistant.helpers.llm import LLM_API_ASSIST, LLMContext, ToolInput
from homeassistant.setup import async_setup_component

from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.typing import WebSocketGenerator

MAC = "d83bdaa3d5f4"


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain="voice_incubator", title="Voice Incubator")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _sync(client, satellites: list[dict]) -> list[dict]:
    await client.send_json_auto_id({"type": "voice_incubator/satellites/sync", "satellites": satellites})
    msg = await client.receive_json()
    assert msg["success"], msg
    return msg["result"]["satellites"]


async def test_config_flow_creates_one_entry(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init("voice_incubator", context={"source": "user"})
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    result = await hass.config_entries.flow.async_init("voice_incubator", context={"source": "user"})
    assert result["type"] == "abort"


async def test_satellite_starts_in_its_esphome_devices_area(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    for name in ("Kitchen", "Office", "Bedroom"):
        ar.async_get(hass).async_create(name)
    devices = dr.async_get(hass)
    esphome = MockConfigEntry(domain="esphome", title="Voice Incubator VPE")
    esphome.add_to_hass(hass)
    existing = devices.async_get_or_create(
        config_entry_id=esphome.entry_id,
        connections={(dr.CONNECTION_NETWORK_MAC, "d8:3b:da:a3:d5:f4")},
        name="Voice Incubator VPE",
    )
    devices.async_update_device(existing.id, area_id="kitchen")

    await _setup(hass)
    client = await hass_ws_client(hass)
    [satellite] = await _sync(client, [{"id": MAC, "name": "voice-incubator-vpe"}])

    # Its own device, in the ESPHome device's area to begin with, and the
    # area's timer list.
    assert satellite["device_id"] != existing.id
    assert satellite["area_id"] == "kitchen"
    assert satellite["device_name"] == "voice-incubator-vpe"
    assert satellite["timer_list"] == "timer_list.kitchen_timers"
    device = devices.async_get(satellite["device_id"])
    assert ("voice_incubator", MAC) in device.identifiers
    entity = er.async_get(hass).async_get(satellite["timer_list"])
    assert entity.device_id == satellite["device_id"] and entity.area_id == "kitchen"
    assert hass.states.get(satellite["timer_list"]).state == "0"

    # From then on the areas are separate.
    devices.async_update_device(existing.id, area_id="office")
    [satellite] = await _sync(client, [{"id": MAC, "name": "voice-incubator-vpe"}])
    assert satellite["area_id"] == "kitchen"
    devices.async_update_device(satellite["device_id"], area_id="bedroom")
    [satellite] = await _sync(client, [{"id": MAC, "name": "voice-incubator-vpe"}])
    assert satellite["area_id"] == "bedroom" and satellite["timer_list"] == "timer_list.bedroom_timers"
    await hass.async_block_till_done()
    assert hass.states.get("timer_list.kitchen_timers") is None  # no satellite there now


async def test_an_areas_satellites_share_its_timer_list(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    kitchen = ar.async_get(hass).async_create("Kitchen")
    await _setup(hass)
    client = await hass_ws_client(hass)
    one, two = await _sync(client, [{"id": "one", "name": "Counter"}, {"id": "two", "name": "Table"}])
    assert (one["timer_list"], two["timer_list"]) == ("timer_list.counter_timers", "timer_list.table_timers")

    # Both in the Kitchen: one list, in the area; their own are gone.
    devices = dr.async_get(hass)
    for satellite in (one, two):
        devices.async_update_device(satellite["device_id"], area_id=kitchen.id)
    await hass.async_block_till_done()
    one, two = await _sync(client, [{"id": "one", "name": "Counter"}, {"id": "two", "name": "Table"}])
    assert one["timer_list"] == two["timer_list"] == "timer_list.kitchen_timers"
    assert hass.states.get("timer_list.counter_timers") is None
    assert hass.states.get("timer_list.table_timers") is None
    assert er.async_get(hass).async_get("timer_list.kitchen_timers").area_id == kitchen.id

    # Renamed with the area.
    ar.async_get(hass).async_update(kitchen.id, name="Galley")
    await hass.async_block_till_done()
    assert hass.states.get("timer_list.kitchen_timers").attributes["friendly_name"] == "Galley timers"

    # One out of every area: its own again; the area's stays for the other.
    devices.async_update_device(two["device_id"], area_id=None)
    await hass.async_block_till_done()
    one, two = await _sync(client, [{"id": "one", "name": "Counter"}, {"id": "two", "name": "Table"}])
    assert one["timer_list"] == "timer_list.kitchen_timers"
    assert two["timer_list"] == "timer_list.table_timers"
    # The last one out: the area's goes.
    devices.async_update_device(one["device_id"], area_id=None)
    await hass.async_block_till_done()
    assert hass.states.get("timer_list.kitchen_timers") is None
    [one] = await _sync(client, [{"id": "one", "name": "Counter"}])
    assert one["timer_list"] == "timer_list.counter_timers"


async def test_satellite_without_esphome_gets_its_own_device(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    [satellite] = await _sync(client, [{"id": "manual", "name": "Desk"}])
    device = dr.async_get(hass).async_get(satellite["device_id"])
    assert device.name == "Desk" and not device.connections
    assert satellite["timer_list"] == "timer_list.desk_timers"


async def test_satellites_survive_a_restart(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    await _sync(client, [{"id": MAC, "name": "Kitchen VPE"}])
    await hass.async_block_till_done()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await client.send_json_auto_id({"type": "voice_incubator/satellites/list"})
    msg = await client.receive_json()
    assert [s["timer_list"] for s in msg["result"]["satellites"]] == [
        "timer_list.kitchen_vpe_timers"
    ]
    assert hass.states.get("timer_list.kitchen_vpe_timers") is not None


async def test_timers_run_and_finish(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, freezer: FrozenDateTimeFactory
) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    [satellite] = await _sync(client, [{"id": MAC, "name": "Kitchen VPE"}])
    entity_id = satellite["timer_list"]

    await client.send_json_auto_id({"type": "timer_list/item/subscribe", "entity_id": entity_id})
    assert (await client.receive_json())["success"]
    snapshot = await client.receive_json()
    assert snapshot["event"] == {"type": "timers", "timers": []}

    response = await hass.services.async_call(
        "timer_list",
        "create_timer",
        {"entity_id": entity_id, "name": "pizza", "duration": {"minutes": 5}},
        blocking=True,
        return_response=True,
    )
    timer_id = response[entity_id]["timer_id"]
    created = await client.receive_json()
    assert created["event"]["event_type"] == "created"
    assert created["event"]["timer"]["name"] == "pizza"
    assert hass.states.get(entity_id).state == "1"

    await client.send_json_auto_id({"type": "timer_list/item/list", "entity_id": entity_id})
    listed = await client.receive_json()
    [timer] = listed["result"]["timers"]
    assert timer["timer_id"] == timer_id and timer["created_duration"] == 300

    freezer.tick(timedelta(minutes=5, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    finished = await client.receive_json()
    assert finished["event"]["event_type"] == "finished"
    assert hass.states.get(entity_id).state == "0"


async def test_finished_trigger(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    [satellite] = await _sync(client, [{"id": MAC, "name": "Kitchen VPE"}])
    entity_id = satellite["timer_list"]
    # Home Assistant's own trigger; and, for a release, the old name, with the
    # old list as its target.
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {
                    "triggers": {"trigger": "timer_list.timer_finished", "target": {"entity_id": entity_id}},
                    "actions": {"event": "timer_done", "event_data": {"name": "{{ trigger.timer.name }}"}},
                },
                {
                    "triggers": {
                        "trigger": "voice_incubator.timer_finished",
                        "target": {"entity_id": "voice_timer_list.kitchen_vpe_timers"},
                    },
                    "actions": {"event": "timer_done", "event_data": {"name": "old {{ trigger.timer.name }}"}},
                },
            ]
        },
    )
    seen = []
    hass.bus.async_listen("timer_done", seen.append)
    response = await hass.services.async_call(
        "timer_list",
        "create_timer",
        {"entity_id": entity_id, "name": "tea", "duration": {"seconds": 1}},
        blocking=True,
        return_response=True,
    )
    await hass.services.async_call(
        "timer_list",
        "finish_timer",
        {"entity_id": entity_id, "timer_id": response[entity_id]["timer_id"]},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert sorted(e.data["name"] for e in seen) == ["old tea", "tea"]


async def test_sync_needs_the_entry(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    assert await async_setup_component(hass, "voice_incubator", {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "voice_incubator/satellites/sync", "satellites": []})
    msg = await client.receive_json()
    assert not msg["success"] and msg["error"]["code"] == "not_loaded"


async def test_removing_the_device_forgets_the_satellite(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    entry = await _setup(hass)
    assert await async_setup_component(hass, "config", {})  # before the client: it freezes the routes
    client = await hass_ws_client(hass)
    [satellite] = await _sync(client, [{"id": MAC, "name": "Kitchen VPE"}])
    await client.send_json_auto_id(
        {
            "type": "config/device_registry/remove_config_entry",
            "config_entry_id": entry.entry_id,
            "device_id": satellite["device_id"],
        }
    )
    assert (await client.receive_json())["success"]
    assert entry.runtime_data.all() == []
    # Its Timer ringing switch went with it.
    await hass.async_block_till_done()
    assert hass.states.get("switch.kitchen_vpe_timer_ringing") is None
    assert entry.runtime_data.ringing == {}


async def test_satellite_comes_with_its_music_assistant_player(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """Music Assistant's player ids are its own; its player data has the MAC.
    The Sendspin client is a protocol player, played through the player that
    wraps it, which has the entity."""
    from types import SimpleNamespace

    from homeassistant.config_entries import ConfigEntryState

    music = MockConfigEntry(domain="music_assistant", title="Music Assistant")
    music.add_to_hass(hass)
    music.mock_state(hass, ConfigEntryState.LOADED)
    sendspin = SimpleNamespace(
        player_id="sendspin-1", device_info=SimpleNamespace(mac_address="D8:3B:DA:A3:D5:F4"), output_protocols=[]
    )
    wrapper = SimpleNamespace(
        player_id="up54cb3d39",
        device_info=SimpleNamespace(mac_address=None),
        output_protocols=[SimpleNamespace(output_protocol_id="native"), SimpleNamespace(output_protocol_id="sendspin-1")],
    )
    other = SimpleNamespace(player_id="up11111111", device_info=SimpleNamespace(mac_address="20:f8:3b:09:00:87"), output_protocols=[])
    music.runtime_data = SimpleNamespace(mass=SimpleNamespace(players=[other, sendspin, wrapper]))
    er.async_get(hass).async_get_or_create(
        "media_player", "music_assistant", "up54cb3d39", suggested_object_id="voice_mike", config_entry=music
    )

    await _setup(hass)
    client = await hass_ws_client(hass)
    [satellite, manual] = await _sync(client, [{"id": MAC, "name": "voice-incubator-vpe"}, {"id": "manual", "name": "Desk"}])
    assert satellite["media_player"] == "media_player.voice_mike"
    assert manual["media_player"] is None
    music.mock_state(hass, ConfigEntryState.NOT_LOADED)  # nothing of Music Assistant's to unload


async def _intent(client, **message) -> dict:
    await client.send_json_auto_id({"type": "voice_incubator/intent/handle", **message})
    msg = await client.receive_json()
    assert msg["success"], msg
    return msg["result"]


async def test_intents_act_on_what_is_exposed(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    """An intent runs as Assist's: only on exposed entities; one exposed but
    unavailable is said apart; and why nothing matched comes back."""
    from homeassistant.components.homeassistant.exposed_entities import (  # pylint: disable=import-outside-toplevel
        async_expose_entity,
    )
    from homeassistant.helpers import area_registry as ar  # pylint: disable=import-outside-toplevel

    from pytest_homeassistant.common import async_mock_service  # pylint: disable=import-outside-toplevel

    assert await async_setup_component(hass, "homeassistant", {})
    await _setup(hass)
    areas = ar.async_get(hass)
    kitchen = areas.async_create("Kitchen")
    office = areas.async_create("Office")
    hall = areas.async_create("Hall")
    entities = er.async_get(hass)
    for name, area, state, exposed in (
        ("ceiling", kitchen, "off", True),
        ("lamp", kitchen, "off", False),
        ("strip", kitchen, "unavailable", True),
        ("desk", office, "off", False),
    ):
        entry = entities.async_get_or_create("light", "test", name, suggested_object_id=name)
        entities.async_update_entity(entry.entity_id, area_id=area.id)
        hass.states.async_set(entry.entity_id, state, {"friendly_name": name.title()})
        async_expose_entity(hass, "conversation", entry.entity_id, exposed)
    turned_on = async_mock_service(hass, "light", "turn_on")
    from homeassistant.components.light import intent as light_intent  # pylint: disable=import-outside-toplevel

    await light_intent.async_setup_intents(hass)
    client = await hass_ws_client(hass)

    # Exposed ones only, by area id; the unavailable one said apart.
    result = await _intent(client, intent="HassTurnOn", slots={"domain": ["light"], "area": kitchen.id})
    acted = sorted(t["id"] for t in result["response"]["data"]["success"] if t["type"] == "entity")
    assert acted == ["light.ceiling", "light.strip"]
    assert [t["id"] for t in result["unavailable"]] == ["light.strip"]
    called = {e for c in turned_on for e in ([c.data["entity_id"]] if isinstance(c.data["entity_id"], str) else c.data["entity_id"])}
    assert "light.lamp" not in called and "light.ceiling" in called

    # A slot as a template of the command's variables.
    turned_on.clear()
    result = await _intent(
        client, intent="HassLightSet", slots={"brightness": "{{ slots.percentage }}", "name": "light.ceiling"},
        variables={"slots": {"percentage": 40}},
    )
    assert "error" not in result and turned_on[-1].data["brightness_pct"] == 40

    # Why not: nothing exposed there; nothing of that kind there; no such intent.
    result = await _intent(client, intent="HassTurnOn", slots={"domain": ["light"], "area": office.id})
    assert result["error"] == {"code": "no_match", "reason": "assistant", "name": None}
    result = await _intent(client, intent="HassTurnOn", slots={"domain": ["light"], "area": hall.id})
    assert result["error"]["code"] == "no_match" and result["error"]["reason"] == "area"
    result = await _intent(client, intent="HassNoSuchThing")
    assert result["error"]["code"] == "unknown_intent"

    # A device the app names: exposed or not.
    result = await _intent(client, intent="HassTurnOn", slots={"name": "light.desk"}, assistant=None)
    assert [t["id"] for t in result["response"]["data"]["success"]] == ["light.desk"]

    # What is exposed to Assist.
    await client.send_json_auto_id({"type": "voice_incubator/exposed"})
    msg = await client.receive_json()
    assert msg["success"] and msg["result"]["entities"] == ["light.ceiling", "light.strip"]


async def _do_not_disturb(client, kind: str = "areas") -> dict:
    """The do not disturb switches (``areas``), or the night mode ones (``night``)."""
    await client.send_json_auto_id({"type": "voice_incubator/do_not_disturb"})
    msg = await client.receive_json()
    assert msg["success"], msg
    return msg["result"][kind]


async def test_do_not_disturb_and_night_mode_for_each_satellites_area(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    bedroom = ar.async_get(hass).async_create("Bedroom")
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    [satellite] = await _sync(client, [{"id": "manual", "name": "Desk"}])
    devices = dr.async_get(hass)

    # A satellite in no area: no area switch (its own Timer ringing only).
    assert hass.states.async_entity_ids("switch") == ["switch.desk_timer_ringing"]
    assert await _do_not_disturb(client) == {}
    assert await _do_not_disturb(client, "night") == {}

    # In an area: its switches, in the area, off.
    devices.async_update_device(satellite["device_id"], area_id=bedroom.id)
    await hass.async_block_till_done()
    assert hass.states.async_entity_ids("switch") == [
        "switch.bedroom_do_not_disturb", "switch.bedroom_night_mode", "switch.bedroom_timer_ringing"
    ]
    switch, night = "switch.bedroom_do_not_disturb", "switch.bedroom_night_mode"
    for entity_id in (switch, night):
        assert hass.states.get(entity_id).state == "off"
        assert er.async_get(hass).async_get(entity_id).area_id == bedroom.id
    assert hass.states.get(night).attributes["icon"] == "mdi:weather-night"
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    assert await _do_not_disturb(client) == {bedroom.id: {"entity_id": switch, "on": True}}
    assert await _do_not_disturb(client, "night") == {bedroom.id: {"entity_id": night, "on": False}}
    await hass.services.async_call("switch", "turn_on", {"entity_id": night}, blocking=True)
    assert await _do_not_disturb(client, "night") == {bedroom.id: {"entity_id": night, "on": True}}

    # On across a reload; renamed with their area.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == "on" and hass.states.get(night).state == "on"
    ar.async_get(hass).async_update(bedroom.id, name="Main Bedroom")
    await hass.async_block_till_done()
    assert hass.states.get(switch).attributes["friendly_name"] == "Main Bedroom do not disturb"
    assert hass.states.get(night).attributes["friendly_name"] == "Main Bedroom night mode"

    # No satellite there any more: gone.
    devices.async_update_device(satellite["device_id"], area_id=None)
    await hass.async_block_till_done()
    assert hass.states.get(switch) is None and hass.states.get(night) is None
    assert await _do_not_disturb(client) == {} and await _do_not_disturb(client, "night") == {}


async def _ringing(client, satellite_id: str, ringing: bool) -> None:
    await client.send_json_auto_id({"type": "voice_incubator/satellites/ringing", "satellite": satellite_id, "ringing": ringing})
    assert (await client.receive_json())["success"]


async def test_timer_ringing_switch(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    entry = await _setup(hass)
    app = await hass_ws_client(hass)
    [satellite] = await _sync(app, [{"id": MAC, "name": "Kitchen VPE"}])
    await hass.async_block_till_done()

    # On the satellite's device, off.
    switch = "switch.kitchen_vpe_timer_ringing"
    state = hass.states.get(switch)
    assert state.state == "off"
    assert state.attributes["friendly_name"] == "Kitchen VPE Timer ringing"
    assert state.attributes["icon"] == "mdi:timer-alert"
    assert er.async_get(hass).async_get(switch).device_id == satellite["device_id"]

    # No app listening: nothing to ring it.
    with pytest.raises(HomeAssistantError, match="not connected"):
        await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    assert hass.states.get(switch).state == "off"

    await app.send_json_auto_id({"type": "voice_incubator/satellites/subscribe"})
    subscribed = await app.receive_json()
    assert subscribed["success"]

    # Turned on: the app is asked to ring it, and it is on once the app says it rings.
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    event = await app.receive_json()
    assert event["id"] == subscribed["id"] and event["event"] == {"type": "ring", "satellite": MAC, "on": True}
    assert hass.states.get(switch).state == "off"
    await _ringing(app, MAC, True)
    assert hass.states.get(switch).state == "on"

    # Turned off: the app is asked to stop, and it is off at once.
    await hass.services.async_call("switch", "turn_off", {"entity_id": switch}, blocking=True)
    assert (await app.receive_json())["event"] == {"type": "ring", "satellite": MAC, "on": False}
    assert hass.states.get(switch).state == "off"

    # A timer rings, then stops ("stop", the button, rung out): the switch follows.
    await _ringing(app, MAC, True)
    assert hass.states.get(switch).state == "on"
    await _ringing(app, MAC, False)
    assert hass.states.get(switch).state == "off"
    await _ringing(app, "unknown", True)  # a satellite it doesn't have: nothing

    # Still there after a reload, off; the app's subscription outlives it.
    await _ringing(app, MAC, True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == "off"
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    assert (await app.receive_json())["event"] == {"type": "ring", "satellite": MAC, "on": True}

    # The app goes: nothing rings.
    await _ringing(app, MAC, True)
    assert hass.states.get(switch).state == "on"
    await app.close()
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == "off"


async def test_timer_ringing_switch_for_each_satellites_area(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    kitchen = ar.async_get(hass).async_create("Kitchen")
    entities = er.async_get(hass)
    entry = MockConfigEntry(domain="voice_incubator", title="Voice Incubator")
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    # From 0.3.0: a satellite in an area had its own.
    device = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("voice_incubator", MAC)}, name="Kitchen VPE")
    devices.async_update_device(device.id, area_id=kitchen.id)
    entities.async_get_or_create("switch", "voice_incubator", f"{MAC}_timer_ringing", suggested_object_id="kitchen_vpe_timer_ringing", config_entry=entry, device_id=device.id)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    app = await hass_ws_client(hass)
    first, second = await _sync(app, [{"id": MAC, "name": "Kitchen VPE"}, {"id": "manual", "name": "Desk"}])
    await hass.async_block_till_done()
    assert first["area_id"] == kitchen.id and second["area_id"] is None
    # The satellite in the kitchen has the area's; its own from 0.3.0 is gone.
    # The one in no area has its own.
    switch = "switch.kitchen_timer_ringing"
    assert entities.async_get("switch.kitchen_vpe_timer_ringing") is None
    assert hass.states.get("switch.desk_timer_ringing").state == "off"
    state = hass.states.get(switch)
    assert state.state == "off" and state.attributes["friendly_name"] == "Kitchen timer ringing"
    assert state.attributes["icon"] == "mdi:timer-alert"
    assert entities.async_get(switch).area_id == kitchen.id and entities.async_get(switch).device_id is None

    # The desk moves into the kitchen: one switch for both, its own gone.
    devices.async_update_device(second["device_id"], area_id=kitchen.id)
    await hass.async_block_till_done()
    assert hass.states.get("switch.desk_timer_ringing") is None
    assert entry.runtime_data.ringing == {}

    await app.send_json_auto_id({"type": "voice_incubator/satellites/subscribe"})
    assert (await app.receive_json())["success"]

    # On while either rings.
    await _ringing(app, "manual", True)
    assert hass.states.get(switch).state == "on"
    await _ringing(app, MAC, True)
    await _ringing(app, "manual", False)
    assert hass.states.get(switch).state == "on"
    await _ringing(app, MAC, False)
    assert hass.states.get(switch).state == "off"

    # Turned on: both ring; off: both stop, and it is off at once.
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    asked = [(await app.receive_json())["event"] for _ in range(2)]
    assert sorted(asked, key=lambda e: e["satellite"]) == [
        {"type": "ring", "satellite": MAC, "on": True},
        {"type": "ring", "satellite": "manual", "on": True},
    ]
    await _ringing(app, MAC, True)
    await _ringing(app, "manual", True)
    await hass.services.async_call("switch", "turn_off", {"entity_id": switch}, blocking=True)
    asked = [(await app.receive_json())["event"] for _ in range(2)]
    assert {e["satellite"] for e in asked} == {MAC, "manual"} and not any(e["on"] for e in asked)
    assert hass.states.get(switch).state == "off"

    # Renamed with its area.
    ar.async_get(hass).async_update(kitchen.id, name="Cookhouse")
    await hass.async_block_till_done()
    assert hass.states.get(switch).attributes["friendly_name"] == "Cookhouse timer ringing"

    # The desk leaves every area, ringing: its own is back, on.
    await _ringing(app, "manual", True)
    devices.async_update_device(second["device_id"], area_id=None)
    await hass.async_block_till_done()
    assert hass.states.get("switch.desk_timer_ringing").state == "on"
    assert hass.states.get(switch).state == "off"

    # No satellite in the kitchen any more: its switch goes.
    devices.async_update_device(first["device_id"], area_id=None)
    await hass.async_block_till_done()
    assert hass.states.get(switch) is None
    assert sorted(entry.runtime_data.ringing) == [MAC, "manual"]


async def test_old_timer_lists_move_to_home_assistants(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    kitchen = ar.async_get(hass).async_create("Kitchen")
    entry = MockConfigEntry(domain="voice_incubator", title="Voice Incubator")
    entry.add_to_hass(hass)
    entities = er.async_get(hass)
    # From before Home Assistant had timer lists: renamed by the user.
    old = entities.async_get_or_create(
        "voice_timer_list", "voice_incubator", "area_kitchen_timers", suggested_object_id="cooking", config_entry=entry
    )
    entities.async_update_entity(old.entity_id, name="Cooking timers", area_id=kitchen.id, aliases=["stove"])

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entities.async_get("voice_timer_list.cooking") is None
    new = entities.async_get("timer_list.cooking")
    assert new.unique_id == "area_kitchen_timers" and new.platform == "voice_incubator"
    assert (new.name, new.area_id, new.aliases) == ("Cooking timers", kitchen.id, ["stove"])

    # A satellite in the kitchen uses it, as it was.
    client = await hass_ws_client(hass)
    [satellite] = await _sync(client, [{"id": "manual", "name": "Desk"}])
    dr.async_get(hass).async_update_device(satellite["device_id"], area_id=kitchen.id)
    await hass.async_block_till_done()
    [satellite] = await _sync(client, [{"id": "manual", "name": "Desk"}])
    assert satellite["timer_list"] == "timer_list.cooking"
    # HA prefixes the displayed name with the device. The user's name stays intact.
    assert entities.async_get("timer_list.cooking").name == "Cooking timers"
    assert hass.states.get("timer_list.cooking").attributes["friendly_name"] == "Desk Cooking timers"


async def test_assist_starts_timer_on_area_list(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, freezer: FrozenDateTimeFactory
) -> None:
    """The timer tool offered to a satellite starts a timer the app hears finish."""
    kitchen = ar.async_get(hass).async_create("Kitchen")
    await _setup(hass)
    client = await hass_ws_client(hass)
    [satellite] = await _sync(client, [{"id": "one", "name": "Counter"}])
    device_id = satellite["device_id"]
    dr.async_get(hass).async_update_device(device_id, area_id=kitchen.id)
    await hass.async_block_till_done()
    [satellite] = await _sync(client, [{"id": "one", "name": "Counter"}])
    entity_id = satellite["timer_list"]
    assert entity_id == "timer_list.kitchen_timers"

    context = LLMContext(
        platform="test", context=Context(), language="en", assistant="conversation", device_id=device_id
    )
    tools = async_get_tools(hass, context, LLM_API_ASSIST)
    assert tools is not None
    by_name = {tool.name: tool for tool in tools.tools}
    assert "intent__HassStartTimer" in by_name
    assert "intent__HassTimerStatus" in by_name
    assert "This device is not able to start timers" not in (tools.prompt or "")
    anonymous = async_get_tools(hass, replace(context, device_id=None), LLM_API_ASSIST)
    assert anonymous is not None
    assert "intent__HassStartTimer" not in {t.name for t in anonymous.tools}

    await client.send_json_auto_id({"type": "timer_list/item/subscribe", "entity_id": entity_id})
    assert (await client.receive_json())["success"]
    assert (await client.receive_json())["event"]["timers"] == []
    tool = by_name["intent__HassStartTimer"]
    await tool.async_call(hass, ToolInput(tool.name, {"seconds": 10, "name": "tea"}), context)
    event = (await client.receive_json())["event"]
    assert event["event_type"] == "created"
    assert event["timer"]["name"] == "tea"
    assert event["timer"]["created_duration"] == 10
    freezer.tick(timedelta(seconds=11))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert (await client.receive_json())["event"]["event_type"] == "finished"


async def test_area_list_keeps_running_timers_when_shared(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """A second satellite shares the same timers. The last one gets the link."""
    kitchen = ar.async_get(hass).async_create("Kitchen")
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    one, two = await _sync(client, [{"id": "one", "name": "Counter"}, {"id": "two", "name": "Table"}])
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    devices.async_update_device(one["device_id"], area_id=kitchen.id)
    await hass.async_block_till_done()
    entity_id = "timer_list.kitchen_timers"
    assert entities.async_get(entity_id).device_id == one["device_id"]
    await hass.services.async_call(
        "timer_list",
        "create_timer",
        {"entity_id": entity_id, "duration": {"minutes": 5}},
        blocking=True,
        return_response=True,
    )
    devices.async_update_device(two["device_id"], area_id=kitchen.id)
    await hass.async_block_till_done()
    assert entities.async_get(entity_id).device_id is None
    assert hass.states.get(entity_id).state == "1"

    devices.async_update_device(one["device_id"], area_id=None)
    await hass.async_block_till_done()
    assert entities.async_get(entity_id).device_id == two["device_id"]
    assert hass.states.get(entity_id).state == "1"
    assert hass.states.get("timer_list.counter_timers").state == "0"

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entities.async_get(entity_id).device_id == two["device_id"]
