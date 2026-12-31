import inspect

from textual import events
from textual.actions import SkipAction

from baca.models import KeyMap


async def dispatch_key(
    maps: list[KeyMap], event: events.Key, *, propagate: bool = True, stop_unhandled: bool = True
) -> None:
    callback = {k: m.action for m in maps for k in m.keys}.get(event.key)
    handled = callback is not None

    if handled:
        try:
            return_value = callback()
            if inspect.isawaitable(return_value):
                await return_value
        except SkipAction:
            pass

    should_stop = propagate and (handled or stop_unhandled)
    if should_stop:
        # stop propagating to base widget
        event.prevent_default()
        # stop propagating to parent widget
        event.stop()
