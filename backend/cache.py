import json
import os
from datetime import datetime

import redis


class LatestReadingCache:
    """Redis key-value cache for the latest global and per-device reading."""

    def __init__(self) -> None:
        self.client = redis.Redis.from_url(
            os.getenv("REDIS_URL", "redis://localhost:6379/0"),
            socket_connect_timeout=1,
            socket_timeout=1,
            decode_responses=True,
        )
        self.ttl_seconds = 30
        self.dirty = False

    def mark_dirty(self) -> None:
        # A failed Redis operation means an older cached value may remain.
        self.dirty = True

    @staticmethod
    def _key(device_id: str | None) -> str:
        return f"sensor:latest:{device_id}" if device_id else "sensor:latest:all"

    def put(self, reading: dict, include_global: bool = True) -> None:
        value = dict(reading)
        value["receivedAt"] = value["receivedAt"].isoformat()
        serialized = json.dumps(value)
        with self.client.pipeline() as pipe:
            if include_global:
                pipe.set(self._key(None), serialized, ex=self.ttl_seconds)
            pipe.set(self._key(reading["deviceId"]), serialized, ex=self.ttl_seconds)
            pipe.execute()
        self.dirty = False

    def get(self, device_id: str | None) -> dict | None:
        if self.dirty:
            return None
        value = self.client.get(self._key(device_id))
        if value is None:
            return None
        reading = json.loads(value)
        reading["receivedAt"] = datetime.fromisoformat(reading["receivedAt"])
        return reading
