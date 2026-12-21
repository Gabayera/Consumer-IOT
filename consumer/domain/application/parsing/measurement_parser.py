from collections.abc import Mapping
from typing import Final
from consumer.domain.enums import Metric
from consumer.domain.measurement import Measurement
from consumer.application.parsing.exceptions import InvalidMeasurementError

_METRICS_BY_PREFIX: Final[dict[str, Metric]] = {
    "T": Metric.TEMPERATURE,
    "H": Metric.HUMIDITY,
    "L": Metric.LIGHT,
    "C": Metric.CO2,
    "V": Metric.TVOC,
    "P": Metric.P100,
}
_VALID_SUFFIXES: Final[frozenset[str]] = ["N", "H", "L"]


class MeasurementParser:
    def parse(self, fields: Mapping[str, object]) -> tuple[Measurement, ...]:
        group_dict: dict[Metric, dict[str, object]] = dict()

        for key, _ in fields:
            if key[-1] not in _VALID_SUFFIXES:
                raise InvalidMeasurementError
            if key[0] not in _METRICS_BY_PREFIX.keys():
                raise InvalidMeasurementError