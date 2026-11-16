from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pymongo.errors import PyMongoError
from redis.exceptions import RedisError

from backend.cache import LatestReadingCache
from backend.database import SensorRepository
from backend.schemas import SensorInput, SensorReading


@asynccontextmanager
async def lifespan(app: FastAPI):
    repository = SensorRepository()
    try:
        repository.prepare()
        app.state.repository = repository
        app.state.cache = LatestReadingCache()
        yield
    finally:
        repository.close()


app = FastAPI(title="Taller 5 - Conexion IoT", lifespan=lifespan)
WEB_DIR = Path(__file__).resolve().parent.parent / "web"
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(WEB_DIR / "index.html")


def get_repository() -> SensorRepository:
    return app.state.repository


Repository = Annotated[SensorRepository, Depends(get_repository)]


def get_cache() -> LatestReadingCache:
    return app.state.cache


Cache = Annotated[LatestReadingCache, Depends(get_cache)]


@app.post("/sensor-data", response_model=SensorReading, status_code=status.HTTP_201_CREATED)
def create_sensor_data(data: SensorInput, repository: Repository, cache: Cache):
    try:
        reading = repository.insert(data)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="MongoDB no disponible") from exc
    try:
        cache.put(reading)
    except RedisError:
        cache.mark_dirty()
    return reading


@app.get("/sensor-data/latest", response_model=SensorReading)
def get_latest_sensor_data(
    repository: Repository,
    cache: Cache,
    deviceId: Annotated[str | None, Query(min_length=1)] = None,
):
    try:
        reading = cache.get(deviceId)
        if reading is not None:
            return reading
    except RedisError:
        cache.mark_dirty()
    try:
        reading = repository.latest(deviceId)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="MongoDB no disponible") from exc
    if reading is None:
        raise HTTPException(status_code=404, detail="No hay lecturas para el dispositivo")
    try:
        cache.put(reading, include_global=deviceId is None)
    except RedisError:
        cache.mark_dirty()
    return reading


@app.get("/sensor-data", response_model=list[SensorReading])
def get_sensor_data(
    repository: Repository,
    deviceId: Annotated[str | None, Query(min_length=1)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
):
    try:
        return repository.history(deviceId, limit)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="MongoDB no disponible") from exc
