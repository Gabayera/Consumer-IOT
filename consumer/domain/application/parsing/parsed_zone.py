from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class ParsedZone:
    zone_number: int
    zone_label: str
    error_code: int
    sensor_family: SensorFamily
    measurements: tuple[Measurement, ...]
