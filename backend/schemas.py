from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat


class SensorInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    deviceId: Annotated[str, Field(min_length=1)]
    temperatura: Annotated[FiniteFloat, Field(description="Temperatura en grados Celsius (°C)")]
    humedad: FiniteFloat
    nivelAgua: Annotated[int, Field(ge=0, le=4, strict=True)]


class SensorReading(SensorInput):
    id: str
    receivedAt: datetime
