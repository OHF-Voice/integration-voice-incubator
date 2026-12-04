"""voice_incubator.timer_finished and the rest, for a release.

The timer lists are Home Assistant's own timer_list entities now, and its
``timer_list.timer_*`` triggers follow them. These are those triggers under
their old names. A target written for the old lists
(``voice_timer_list.kitchen_timers``) is read as the new one
(``timer_list.kitchen_timers``), which keeps its object id (timer_list.migrate).
They go in a later release: automations should use ``timer_list.timer_*``.
"""

from __future__ import annotations

import logging
from typing import Any, override

from homeassistant.components.timer_list import DOMAIN as TIMER_LIST_DOMAIN
from homeassistant.components.timer_list.trigger import TRIGGERS as TIMER_LIST_TRIGGERS
from homeassistant.const import ATTR_ENTITY_ID, CONF_TARGET
from homeassistant.core import HomeAssistant
from homeassistant.helpers.trigger import Trigger
from homeassistant.helpers.typing import ConfigType

from .timer_list import OLD_DOMAIN

_LOGGER = logging.getLogger(__name__)
_warned: set[str] = set()


def _new_entity_id(entity_id: Any) -> Any:
    if isinstance(entity_id, str) and entity_id.startswith(f"{OLD_DOMAIN}."):
        return f"{TIMER_LIST_DOMAIN}.{entity_id.split('.', 1)[1]}"
    return entity_id


def new_target(config: ConfigType) -> ConfigType:
    """The trigger's config with any old timer list in its target as the new one."""
    target = config.get(CONF_TARGET)
    if not isinstance(target, dict) or ATTR_ENTITY_ID not in target:
        return config
    entity_ids = target[ATTR_ENTITY_ID]
    if isinstance(entity_ids, str):
        entity_ids = [e.strip() for e in entity_ids.split(",")]
    return {**config, CONF_TARGET: {**target, ATTR_ENTITY_ID: [_new_entity_id(e) for e in entity_ids]}}


def _old_name(name: str, trigger: type[Trigger]) -> type[Trigger]:
    class OldName(trigger):  # type: ignore[valid-type,misc]
        @override
        @classmethod
        async def async_validate_config(cls, hass: HomeAssistant, config: ConfigType) -> ConfigType:
            if name not in _warned:
                _warned.add(name)
                _LOGGER.warning(
                    "The voice_incubator.%s trigger is now Home Assistant's %s.%s; "
                    "the old name goes in a later release",
                    name,
                    TIMER_LIST_DOMAIN,
                    name,
                )
            return await super().async_validate_config(hass, new_target(config))

    OldName.__name__ = OldName.__qualname__ = trigger.__name__
    return OldName


TRIGGERS: dict[str, type[Trigger]] = {name: _old_name(name, t) for name, t in TIMER_LIST_TRIGGERS.items()}


async def async_get_triggers(hass: HomeAssistant) -> dict[str, type[Trigger]]:
    """The triggers, under their old names."""
    return TRIGGERS
