from dataclasses import dataclass

from consumer.domain.controller import ControllerMetadata
from consumer.domain.enums import Metric, SensorFamily
from consumer.domain.identities import EventId, ZoneId
from consumer.domain.measurement import Measurement


@dataclass(frozen=True, slots=True, kw_only=True)
class SensorReading:
    event_id: EventId
    zone_id: ZoneId
    controller: ControllerMetadata
    sensor_family: SensorFamily
    zone_label: str
    error_code: int
    measurements: tuple[Measurement, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.event_id, EventId):
            raise TypeError("event_id must be an EventId")
        if not isinstance(self.zone_id, ZoneId):
            raise TypeError("zone_id must be a ZoneId")
        if not isinstance(self.controller, ControllerMetadata):
            raise TypeError("controller must be ControllerMetadata")
        if not isinstance(self.sensor_family, SensorFamily):
            raise TypeError("sensor_family must be a SensorFamily")
        if not isinstance(self.zone_label, str):
            raise TypeError("zone_label must be a string")
        if not self.zone_label or self.zone_label != self.zone_label.strip():
            raise ValueError("zone_label must be nonempty without surrounding whitespace")
        if isinstance(self.error_code, bool) or not isinstance(self.error_code, int):
            raise TypeError("error_code must be an integer")
        if self.error_code < 0:
            raise ValueError("error_code must be nonnegative")
        self._validate_measurements()

    def _validate_measurements(self) -> None:
        if not isinstance(self.measurements, tuple):
            raise TypeError("measurements must be a tuple")
        if not self.measurements:
            raise ValueError("measurements must not be empty")
        metrics: set[Metric] = set()
        for measurement in self.measurements:
            if not isinstance(measurement, Measurement):
                raise TypeError("measurements must contain only Measurement instances")
            if measurement.metric in metrics:
                raise ValueError(f"measurements contain duplicate metric {measurement.metric}")
            metrics.add(measurement.metric)
        if metrics != self.sensor_family.required_metrics:
            raise ValueError(f"measurements do not match sensor family {self.sensor_family}")

    @property
    def has_error(self) -> bool:
        return self.error_code != 0

    def get_measurement(self, metric: Metric) -> Measurement | None:
        if not isinstance(metric, Metric):
            raise TypeError("metric must be a Metric")
        return next((item for item in self.measurements if item.metric is metric), None)
