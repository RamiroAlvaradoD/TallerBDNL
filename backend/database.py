import os
from datetime import datetime, timezone

from pymongo import DESCENDING, MongoClient
from pymongo.collection import Collection

from backend.schemas import SensorInput


class SensorRepository:
    def __init__(self) -> None:
        uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        database = os.getenv("MONGODB_DATABASE", "taller_iot")
        self.client = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
        self.collection: Collection = self.client[database]["sensor_readings"]

    def prepare(self) -> None:
        self.client.admin.command("ping")
        self.collection.create_index([("receivedAt", DESCENDING)])
        self.collection.create_index([("deviceId", 1), ("receivedAt", DESCENDING)])

    def close(self) -> None:
        self.client.close()

    def insert(self, data: SensorInput) -> dict:
        reading = data.model_dump()
        reading["receivedAt"] = datetime.now(timezone.utc)
        result = self.collection.insert_one(reading)
        reading["id"] = str(result.inserted_id)
        reading.pop("_id", None)
        return reading

    def latest(self, device_id: str | None = None) -> dict | None:
        query = {"deviceId": device_id} if device_id else {}
        reading = self.collection.find_one(query, sort=[("receivedAt", DESCENDING)])
        return self._public(reading) if reading else None

    def history(self, device_id: str | None, limit: int) -> list[dict]:
        query = {"deviceId": device_id} if device_id else {}
        cursor = self.collection.find(query).sort("receivedAt", DESCENDING).limit(limit)
        return [self._public(reading) for reading in cursor]

    @staticmethod
    def _public(reading: dict) -> dict:
        return {
            "id": str(reading["_id"]),
            "deviceId": reading["deviceId"],
            "temperatura": reading["temperatura"],
            "humedad": reading["humedad"],
            "nivelAgua": reading["nivelAgua"],
            "receivedAt": reading["receivedAt"],
        }
