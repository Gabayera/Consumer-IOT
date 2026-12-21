from dataclasses import FrozenInstanceError, replace
from math import inf, nan

import pytest

from consumer.domain.enums import Metric
from consumer.domain.measurement import Measurement


@pytest.mark.parametrize("metric", list(Metric))
@pytest.mark.parametrize("value", [0, -10, 25, 30.5, -12.75, 0.0])
def test_numeric_measurements(metric: Metric, value: int | float) -> None:
    item = Measurement(metric=metric, current=value)
    assert item.metric is metric
    assert item.current == value
    assert item.reported_high is None
    assert item.reported_low is None


@pytest.mark.parametrize("metric", ["temperature", None, 1, True])
def test_invalid_metric(metric: object) -> None:
    with pytest.raises(TypeError, match="metric"):
        Measurement(metric=metric, current=25)


@pytest.mark.parametrize("field", ["current", "reported_high", "reported_low"])
@pytest.mark.parametrize("value", [True, False, "25", [], {}, nan, inf, -inf])
def test_invalid_values(field: str, value: object) -> None:
    item = Measurement(metric=Metric.TEMPERATURE, current=25)
    with pytest.raises(ValueError if isinstance(value, float) else TypeError, match=field):
        replace(item, **{field: value})


def test_missing_current() -> None:
    with pytest.raises(TypeError, match="current"):
        Measurement(metric=Metric.LIGHT, current=None)


def test_preserve_raw_values() -> None:
    item = Measurement(metric=Metric.HUMIDITY, current=150, reported_high=0, reported_low=0)
    assert (item.current, item.reported_high, item.reported_low) == (150, 0, 0)
    assert len({item, replace(item)}) == 1
    with pytest.raises(FrozenInstanceError):
        item.current = 100
