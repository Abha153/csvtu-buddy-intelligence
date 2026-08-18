"""
In-memory WebSocket connection manager.

Broadcasts real-time alerts (new notices, dispute updates, etc.) to every
connected client. This is the "REST/WebSocket for real-time alerts" piece
from the Technical Approach slide.

Note for scale-out: this in-memory manager works great for a single backend
process (fine for the MVP / single-college deployment described in the
Feasibility slide). If you later run multiple backend instances behind a
load balancer, swap this for a Redis pub/sub-backed manager so broadcasts
reach clients connected to any instance.
"""
import json
from typing import Dict, List

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        # user_id -> list of active sockets (a user may have multiple tabs)
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, user_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.setdefault(user_id, []).append(websocket)

    def disconnect(self, user_id: str, websocket: WebSocket) -> None:
        conns = self.active_connections.get(user_id, [])
        if websocket in conns:
            conns.remove(websocket)
        if not conns and user_id in self.active_connections:
            del self.active_connections[user_id]

    async def send_to_user(self, user_id: str, payload: dict) -> None:
        for ws in list(self.active_connections.get(user_id, [])):
            await ws.send_text(json.dumps(payload))

    async def broadcast(self, payload: dict, user_ids: List[str] = None) -> None:
        """Broadcast to all connected users, or a specific subset if given."""
        targets = user_ids if user_ids is not None else list(self.active_connections.keys())
        for uid in targets:
            await self.send_to_user(uid, payload)


manager = ConnectionManager()
