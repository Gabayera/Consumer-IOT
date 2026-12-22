from dataclasses import dataclass

from consumer.domain.enums import SensorFamily
from consumer.domain.measurement import Measurement


@dataclass(frozen=True, slots=True, kw_only=True)
class ParsedZone:
    zone_number: int
    zone_label: str
    error_code: int
    sensor_family: SensorFamily
    measurements: tuple[Measurement, ...]
