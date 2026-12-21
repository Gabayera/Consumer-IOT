import pytest

from consumer.domain.enums import Metric, SensorFamily


@pytest.mark.parametrize(
    ("metric", "value", "prefix"),
    [
        (Metric.TEMPERATURE, "temperature", "T"),
        (Metric.HUMIDITY, "humidity", "H"),
        (Metric.LIGHT, "light", "L"),
        (Metric.CO2, "co2", "C"),
        (Metric.TVOC, "tvoc", "V"),
        (Metric.P100, "p100", "P"),
    ],
)
def test_metric_contract(metric: Metric, value: str, prefix: str) -> None:
    assert Metric(value) is metric
    assert str(metric) == value
    assert metric.prefix == prefix


@pytest.mark.parametrize(
    ("family", "value", "metrics"),
    [
        (
            SensorFamily.TEMPERATURE_HUMIDITY,
            "temperature_humidity",
            {Metric.TEMPERATURE, Metric.HUMIDITY},
        ),
        (SensorFamily.LIGHT, "light", {Metric.LIGHT}),
        (SensorFamily.CO2_TVOC, "co2_tvoc", {Metric.CO2, Metric.TVOC}),
        (SensorFamily.P100, "p100", {Metric.P100}),
    ],
)
def test_family_contract(family: SensorFamily, value: str, metrics: set[Metric]) -> None:
    assert SensorFamily(value) is family
    assert isinstance(family.required_metrics, frozenset)
    assert family.required_metrics == metrics


def test_all_metrics_are_supported() -> None:
    assert len(Metric) == 6
    assert all(family.required_metrics for family in SensorFamily)
    assert {metric for family in SensorFamily for metric in family.required_metrics} == set(Metric)


def test_unknown_values() -> None:
    with pytest.raises(ValueError):
        Metric("unknown")
    with pytest.raises(ValueError):
        SensorFamily("unknown")
