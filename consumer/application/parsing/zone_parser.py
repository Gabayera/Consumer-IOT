import re
from collections.abc import Mapping
from typing import Final

from consumer.application.parsing.exceptions import (
    InvalidPayloadError,
    InvalidZoneError,
    UnsupportedSensorFamilyError,
)
from consumer.application.parsing.measurement_parser import MeasurementParser
from consumer.application.parsing.parsed_zone import ParsedZone
from consumer.domain.enums import SensorFamily
from consumer.domain.measurement import Measurement

_ZONE_PATTERN: Final = re.compile(r"Z(?P<zone>[1-9][0-9]*)_(?P<field>.+)")
_FAMILIES_BY_METRICS: Final = {family.required_metrics: family for family in SensorFamily}


class ZoneParser:
    def __init__(self, measurement_parser: MeasurementParser) -> None:
        self._measurement_parser = measurement_parser

    def parse(self, payload: Mapping[str, object]) -> ParsedZone:
        self._validate_payload(payload)
        number, fields = self._extract_zone_fields(payload)
        label = self._extract_zone_label(fields)
        error_code = self._extract_error_code(fields)
        measurements = self._measurement_parser.parse(
            {key: value for key, value in fields.items() if key not in {"LB", "ER"}}
        )
        return ParsedZone(
            zone_number=number,
            zone_label=label,
            error_code=error_code,
            sensor_family=self._identify_sensor_family(measurements),
            measurements=measurements,
        )

    @staticmethod
    def _validate_payload(payload: Mapping[str, object]) -> None:
        if not isinstance(payload, Mapping) or not payload:
            raise InvalidPayloadError("Expected a nonempty mapping")
        if not all(isinstance(key, str) for key in payload):
            raise InvalidPayloadError("Payload keys must be strings")

    @staticmethod
    def _extract_zone_fields(payload: Mapping[str, object]) -> tuple[int, dict[str, object]]:
        zone_number = None
        fields: dict[str, object] = {}
        for key, value in payload.items():
            if not key.startswith("Z"):
                continue
            match = _ZONE_PATTERN.fullmatch(key)
            if match is None:
                raise InvalidZoneError(f"Malformed zone field {key!r}")
            try:
                number = int(match["zone"])
            except ValueError as exc:
                raise InvalidZoneError("Zone number exceeds the integer conversion limit") from exc
            if zone_number is not None and number != zone_number:
                raise InvalidZoneError(f"Multiple zones found: {zone_number} and {number}")
            zone_number = number
            fields[match["field"]] = value

        if zone_number is None:
            raise InvalidZoneError("No zone fields found")
        return zone_number, fields

    @staticmethod
    def _extract_zone_label(fields: Mapping[str, object]) -> str:
        label = fields.get("LB")
        if not isinstance(label, str) or not label or label != label.strip():
            raise InvalidZoneError("LB must be a nonempty label without surrounding whitespace")
        return label

    @staticmethod
    def _extract_error_code(fields: Mapping[str, object]) -> int:
        code = fields.get("ER")
        if isinstance(code, bool) or not isinstance(code, int) or code < 0:
            raise InvalidZoneError("ER must be a nonnegative integer")
        return code

    @staticmethod
    def _identify_sensor_family(measurements: tuple[Measurement, ...]) -> SensorFamily:
        metrics = frozenset(item.metric for item in measurements)
        family = _FAMILIES_BY_METRICS.get(metrics)
        if family is None:
            names = ", ".join(sorted(metrics))
            raise UnsupportedSensorFamilyError(f"Unsupported metric combination: {names}")
        return family
