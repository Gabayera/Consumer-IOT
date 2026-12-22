import sys
from types import MappingProxyType
from unittest.mock import create_autospec

import pytest

from consumer.application.parsing.exceptions import (
    InvalidMeasurementError,
    InvalidPayloadError,
    InvalidZoneError,
    UnsupportedSensorFamilyError,
)
from consumer.application.parsing.measurement_parser import MeasurementParser
from consumer.application.parsing.parsed_zone import ParsedZone
from consumer.application.parsing.zone_parser import ZoneParser
from consumer.domain.enums import Metric, SensorFamily
from consumer.domain.measurement import Measurement


def test_temperature_ignores_controller_fields(
    zone_parser: ZoneParser, temperature_payload: dict[str, object]
) -> None:
    temperature_payload.update(T=999, CUSTOM_METADATA={"value": 1})
    original = temperature_payload.copy()
    expected = ParsedZone(
        zone_number=15,
        zone_label="Zone 15",
        error_code=0,
        sensor_family=SensorFamily.TEMPERATURE_HUMIDITY,
        measurements=(
            Measurement(metric=Metric.TEMPERATURE, current=64, reported_high=50, reported_low=43),
            Measurement(metric=Metric.HUMIDITY, current=38, reported_high=40, reported_low=20),
        ),
    )
    assert zone_parser.parse(temperature_payload) == expected
    assert temperature_payload == original
    assert zone_parser.parse(MappingProxyType(dict(reversed(original.items())))) == expected


def test_reuse_across_families(
    zone_parser: ZoneParser,
    light_payload: dict[str, object],
    co2_tvoc_payload: dict[str, object],
    p100_payload: dict[str, object],
) -> None:
    light = zone_parser.parse(light_payload)
    gas = zone_parser.parse(co2_tvoc_payload)
    p100 = zone_parser.parse(p100_payload)
    assert (light.zone_number, light.sensor_family) == (18, SensorFamily.LIGHT)
    assert (gas.zone_number, gas.sensor_family) == (26, SensorFamily.CO2_TVOC)
    assert (p100.zone_number, p100.sensor_family) == (10, SensorFamily.P100)
    assert [
        (m.metric, m.current) for reading in (light, gas, p100) for m in reading.measurements
    ] == [
        (Metric.LIGHT, 40),
        (Metric.CO2, 17),
        (Metric.TVOC, 28),
        (Metric.P100, 98),
    ]


@pytest.mark.parametrize("number", [1, 9, 10, 15, 26, 100, 999])
@pytest.mark.parametrize("code", [0, 1, 2, 100])
def test_zone_without_controller(zone_parser: ZoneParser, number: int, code: int) -> None:
    payload = {f"Z{number}_L_N": 0, f"Z{number}_LB": "Hall: Entrance", f"Z{number}_ER": code}
    zone = zone_parser.parse(payload)
    assert zone.zone_number == number
    assert zone.zone_label == "Hall: Entrance"
    assert zone.error_code == code
    assert zone.measurements == (Measurement(metric=Metric.LIGHT, current=0),)


@pytest.mark.parametrize("payload", [{}, None, [], "invalid", 123, True, {1: "invalid"}])
def test_invalid_payload(zone_parser: ZoneParser, payload: object) -> None:
    with pytest.raises(InvalidPayloadError):
        zone_parser.parse(payload)


def test_no_zone(zone_parser: ZoneParser, controller_fields: dict[str, object]) -> None:
    with pytest.raises(InvalidZoneError):
        zone_parser.parse(controller_fields)


@pytest.mark.parametrize(
    "key",
    [
        "Z0_L_N",
        "Z-1_L_N",
        "Z01_L_N",
        "Z_L_N",
        "Z1",
        "Z1_",
        "ZONE1_L_N",
        "Z1.5_L_N",
        "Z2_LB",
        "Z2_H_N",
    ],
)
def test_malformed_or_mixed_zone(
    zone_parser: ZoneParser, light_payload: dict[str, object], key: str
) -> None:
    with pytest.raises(InvalidZoneError):
        zone_parser.parse(light_payload | {key: 10})


@pytest.mark.skipif(sys.get_int_max_str_digits() == 0, reason="Integer conversion limit disabled")
def test_oversized_zone_number(zone_parser: ZoneParser) -> None:
    digits = "9" * (sys.get_int_max_str_digits() + 1)
    with pytest.raises(InvalidZoneError) as error:
        zone_parser.parse({f"Z{digits}_L_N": 1})
    assert isinstance(error.value.__cause__, ValueError)


@pytest.mark.parametrize("field", ["LB", "ER"])
def test_missing_metadata(
    zone_parser: ZoneParser, light_payload: dict[str, object], field: str
) -> None:
    del light_payload[f"Z18_{field}"]
    with pytest.raises(InvalidZoneError, match=field):
        zone_parser.parse(light_payload)


@pytest.mark.parametrize("label", [None, True, 123, "", " ", "\n", " Zone", "Zone "])
def test_invalid_label(
    zone_parser: ZoneParser, light_payload: dict[str, object], label: object
) -> None:
    with pytest.raises(InvalidZoneError, match="LB"):
        zone_parser.parse(light_payload | {"Z18_LB": label})


@pytest.mark.parametrize("code", [None, True, False, "0", -1, 1.5])
def test_invalid_code(
    zone_parser: ZoneParser, light_payload: dict[str, object], code: object
) -> None:
    with pytest.raises(InvalidZoneError, match="ER"):
        zone_parser.parse(light_payload | {"Z18_ER": code})


@pytest.mark.parametrize("fields", [{}, {"Z1_X_N": 1}, {"Z1_L_X": 2}, {"Z1_L_N": None}])
def test_invalid_measurements(zone_parser: ZoneParser, fields: dict[str, object]) -> None:
    with pytest.raises(InvalidMeasurementError):
        zone_parser.parse({"Z1_LB": "Zone 1", "Z1_ER": 0} | fields)


@pytest.mark.parametrize("prefixes", ["T", "H", "C", "V", "TL", "CVL"])
def test_unsupported_family(zone_parser: ZoneParser, prefixes: str) -> None:
    fields = {f"Z1_{prefix}_N": 25 for prefix in prefixes}
    with pytest.raises(UnsupportedSensorFamilyError) as error:
        zone_parser.parse({"Z1_LB": "Zone 1", "Z1_ER": 0} | fields)
    for metric in Metric:
        if metric.prefix in prefixes:
            assert metric.value in str(error.value)


def test_delegate_only_measurements(light_payload: dict[str, object]) -> None:
    parser = create_autospec(MeasurementParser, instance=True)
    parser.parse.return_value = (Measurement(metric=Metric.LIGHT, current=40),)
    result = ZoneParser(measurement_parser=parser).parse(light_payload)
    parser.parse.assert_called_once_with({"L_N": 40, "L_H": 60, "L_L": 20})
    assert result.sensor_family is SensorFamily.LIGHT
