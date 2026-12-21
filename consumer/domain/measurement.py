from dataclasses import dataclass
from math import isfinite

from consumer.domain.enums import Metric


def _validate_numeric(value: int | float, field_name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{field_name} must be an integer or float")
    if isinstance(value, float) and not isfinite(value):
        raise ValueError(f"{field_name} must be finite")


@dataclass(frozen=True, slots=True, kw_only=True)
class Measurement:
    metric: Metric
    current: int | float
    reported_high: int | float | None = None
    reported_low: int | float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.metric, Metric):
            raise TypeError("metric must be a Metric")
        _validate_numeric(self.current, "current")
        if self.reported_high is not None:
            _validate_numeric(self.reported_high, "reported_high")
        if self.reported_low is not None:
            _validate_numeric(self.reported_low, "reported_low")
