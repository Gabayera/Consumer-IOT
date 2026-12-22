from math import inf, nan
from types import MappingProxyType

import pytest

from consumer.application.parsing.exceptions import InvalidMeasurementError
from consumer.application.parsing.measurement_parser import MeasurementParser
from consumer.domain.enums import Metric
from consumer.domain.measurement import Measurement


def test_group_by_metric_in_enum_order(measurement_parser: MeasurementParser) -> None:
    fields = {"H_L": 20, "T_H": 50, "H_N": 38, "T_N": 64, "H_H": 40, "T_L": 43}
    original = fields.copy()
    expected = (
        Measurement(metric=Metric.TEMPERATURE, current=64, reported_high=50, reported_low=43),
        Measurement(metric=Metric.HUMIDITY, current=38, reported_high=40, reported_low=20),
    )
    assert measurement_parser.parse(fields) == expected
    assert fields == original
    assert measurement_parser.parse(MappingProxyType(dict(reversed(fields.items())))) == expected


@pytest.mark.parametrize("metric", list(Metric))
@pytest.mark.parametrize("value", [-100, -1.5, 0, 0.0, 25.75, 150])
def test_current_only(
    measurement_parser: MeasurementParser, metric: Metric, value: int | float
) -> None:
    result = measurement_parser.parse({f"{metric.prefix}_N": value})
    assert result == (Measurement(metric=metric, current=value),)


@pytest.mark.parametrize("extreme", [None, 0])
def test_optional_extrema(measurement_parser: MeasurementParser, extreme: int | None) -> None:
    result = measurement_parser.parse({"L_H": extreme, "L_L": extreme, "L_N": 0})
    assert result == (
        Measurement(metric=Metric.LIGHT, current=0, reported_high=extreme, reported_low=extreme),
    )


@pytest.mark.parametrize(
    "fields",
    [{}, None, [], "invalid", 123, {1: 25}, {"T_H": 50}, {"T_L": 20}, {"T_N": 25, "H_H": 70}],
)
def test_invalid_collection_or_missing_current(
    measurement_parser: MeasurementParser, fields: object
) -> None:
    with pytest.raises(InvalidMeasurementError):
        measurement_parser.parse(fields)


@pytest.mark.parametrize(
    "name", ["", "T", "T_", "_N", "T_N_X", "X_N", "T_X", "t_n", "T-N", "TEMP_N", "T__N"]
)
def test_malformed_key(measurement_parser: MeasurementParser, name: str) -> None:
    with pytest.raises(InvalidMeasurementError) as error:
        measurement_parser.parse({name: 25})
    assert name in str(error.value)


@pytest.mark.parametrize("suffix", ["N", "H", "L"])
@pytest.mark.parametrize("value", [True, False, "25", [], {}, nan, inf, -inf])
def test_invalid_numbers_preserve_cause(
    measurement_parser: MeasurementParser, suffix: str, value: object
) -> None:
    with pytest.raises(InvalidMeasurementError) as error:
        measurement_parser.parse({"T_N": 25, f"T_{suffix}": value})
    assert isinstance(error.value.__cause__, ValueError if isinstance(value, float) else TypeError)


def test_null_current(measurement_parser: MeasurementParser) -> None:
    with pytest.raises(InvalidMeasurementError):
        measurement_parser.parse({"T_N": None})
