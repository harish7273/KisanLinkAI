import json
import asyncio
from typing import Any, Dict, List

# Shared non-blocking SSE event subscribers for live Admin Dashboard synchronization
event_subscribers: List[asyncio.Queue] = []


async def broadcast_event(event_type: str, data: Dict[str, Any]):
    msg = f"event: {event_type}\ndata: {json.dumps(data)}\n\n"
    dead = []
    for q in list(event_subscribers):
        try:
            await q.put(msg)
        except Exception:
            dead.append(q)
    for q in dead:
        if q in event_subscribers:
            event_subscribers.remove(q)
