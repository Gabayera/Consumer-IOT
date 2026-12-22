from collections.abc import Mapping
from typing import Final, cast

from consumer.application.parsing.exceptions import InvalidMeasurementError
from consumer.domain.enums import Metric
from consumer.domain.measurement import Measurement

_METRICS_BY_PREFIX: Final = {metric.prefix: metric for metric in Metric}
_VALID_SUFFIXES: Final = frozenset({"N", "H", "L"})


class MeasurementParser:
    def parse(self, fields: Mapping[str, object]) -> tuple[Measurement, ...]:
        if not isinstance(fields, Mapping) or not fields:
            raise InvalidMeasurementError("Expected a nonempty mapping of measurement fields")

        groups: dict[Metric, dict[str, object]] = {}
        for key, value in fields.items():
            if not isinstance(key, str):
                raise InvalidMeasurementError("Measurement field names must be strings")
            metric, suffix = self._parse_field_name(key)
            groups.setdefault(metric, {})[suffix] = value

        # Keep the same order regardless of the producer's JSON key order.
        return tuple(
            self._build_measurement(metric, groups[metric]) for metric in Metric if metric in groups
        )

    @staticmethod
    def _parse_field_name(field_name: str) -> tuple[Metric, str]:
        prefix, _, suffix = field_name.partition("_")
        metric = _METRICS_BY_PREFIX.get(prefix)
        if metric is None or suffix not in _VALID_SUFFIXES:
            raise InvalidMeasurementError(f"Invalid measurement field {field_name!r}")
        return metric, suffix

    @staticmethod
    def _build_measurement(metric: Metric, values: Mapping[str, object]) -> Measurement:
        if "N" not in values:
            raise InvalidMeasurementError(f"Missing current field {metric.prefix}_N")
        try:
            # Measurement validates the original values at runtime without coercion.
            return Measurement(
                metric=metric,
                current=cast(int | float, values["N"]),
                reported_high=cast(int | float | None, values.get("H")),
                reported_low=cast(int | float | None, values.get("L")),
            )
        except (TypeError, ValueError) as exc:
            raise InvalidMeasurementError(f"Invalid {metric} measurement: {exc}") from exc
