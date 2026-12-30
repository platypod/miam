"""Tells the open screens of a household that something changed. Never what.

In memory, so it needs the app to run as one process (it does: see Dockerfile).
"""

import asyncio
from collections.abc import AsyncIterator
from uuid import UUID

# Reopening checks again that the person still belongs to the household.
LIFETIME = 10 * 60
HEARTBEAT = 25  # keeps proxies from closing a quiet connection

_open: dict[UUID, set[asyncio.Event]] = {}


def changed(household_id: UUID) -> None:
    """Call it once the change is committed: screens read again at once."""
    for event in _open.get(household_id, ()):
        event.set()


async def stream(household_id: UUID, lifetime: float = LIFETIME, heartbeat: float = HEARTBEAT) -> AsyncIterator[str]:
    event = asyncio.Event()
    _open.setdefault(household_id, set()).add(event)
    try:
        end = asyncio.get_running_loop().time() + lifetime
        yield "retry: 3000\n\n"
        while (left := end - asyncio.get_running_loop().time()) > 0:
            try:
                await asyncio.wait_for(event.wait(), min(heartbeat, left))
            except TimeoutError:
                yield ": still here\n\n"
                continue
            event.clear()
            yield "data: changed\n\n"
    finally:
        _open[household_id].discard(event)
        if not _open[household_id]:
            del _open[household_id]
