from dataclasses import FrozenInstanceError, replace

import pytest

from consumer.domain.controller import ControllerMetadata
from consumer.domain.enums import Metric, SensorFamily
from consumer.domain.identities import EventId, ZoneId
from consumer.domain.measurement import Measurement
from consumer.domain.reading import SensorReading


@pytest.fixture
def reading() -> SensorReading:
    return SensorReading(
        event_id=EventId("sensor", 0, 152),
        zone_id=ZoneId("5300343232510b37353341", 15),
        controller=ControllerMetadata(
            label="Second Hall",
            controller_type=1,
            ethernet=1,
            signal_quality=85,
            credit=15000,
            ac=1,
            battery=100,
            software_version="2.2.14",
        ),
        sensor_family=SensorFamily.TEMPERATURE_HUMIDITY,
        zone_label="Zone 15",
        error_code=0,
        measurements=(
            Measurement(metric=Metric.TEMPERATURE, current=64, reported_high=50, reported_low=43),
            Measurement(metric=Metric.HUMIDITY, current=38, reported_high=40, reported_low=20),
        ),
    )


def test_immutable_event(reading: SensorReading) -> None:
    assert str(reading.event_id) == "sensor:0:152"
    assert str(reading.zone_id) == "5300343232510b37353341:15"
    assert reading.controller.label == "Second Hall"
    assert reading.zone_label == "Zone 15"
    another = replace(reading, event_id=EventId("sensor", 0, 153))
    assert another.zone_id == reading.zone_id
    assert len({reading, replace(reading), another}) == 2
    with pytest.raises(FrozenInstanceError):
        reading.error_code = 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("event_id", "sensor:0:152"),
        ("zone_id", "controller:15"),
        ("controller", {}),
        ("sensor_family", "temperature_humidity"),
        ("zone_label", None),
        ("zone_label", 15),
        ("error_code", True),
        ("error_code", False),
        ("error_code", None),
        ("error_code", "0"),
        ("error_code", 1.5),
        ("measurements", ("temperature",)),
    ],
)
def test_invalid_types(reading: SensorReading, field: str, value: object) -> None:
    with pytest.raises(TypeError, match=field):
        replace(reading, **{field: value})


@pytest.mark.parametrize("label", ["", " ", "\t", " Zone", "Zone "])
def test_invalid_label(reading: SensorReading, label: str) -> None:
    with pytest.raises(ValueError, match="zone_label"):
        replace(reading, zone_label=label)


def test_negative_error(reading: SensorReading) -> None:
    with pytest.raises(ValueError, match="error_code"):
        replace(reading, error_code=-1)


@pytest.mark.parametrize("code", [0, 1, 2, 100])
def test_preserve_flagged_measurements(reading: SensorReading, code: int) -> None:
    updated = replace(reading, error_code=code)
    assert updated.has_error is (code != 0)
    assert updated.measurements == reading.measurements


def test_reject_mutable_collection(reading: SensorReading) -> None:
    with pytest.raises(TypeError, match="measurements"):
        replace(reading, measurements=list(reading.measurements))


def test_duplicate_metric(reading: SensorReading) -> None:
    duplicate = Measurement(metric=Metric.TEMPERATURE, current=25)
    with pytest.raises(ValueError, match="duplicate"):
        replace(reading, measurements=(*reading.measurements, duplicate))


@pytest.mark.parametrize(
    "metrics",
    [
        (),
        (Metric.TEMPERATURE,),
        (Metric.TEMPERATURE, Metric.LIGHT),
        (Metric.TEMPERATURE, Metric.HUMIDITY, Metric.LIGHT),
    ],
)
def test_wrong_metrics(reading: SensorReading, metrics: tuple[Metric, ...]) -> None:
    items = tuple(Measurement(metric=metric, current=25) for metric in metrics)
    with pytest.raises(ValueError, match="measurements"):
        replace(reading, measurements=items)


@pytest.mark.parametrize(
    ("family", "metrics"),
    [
        (SensorFamily.TEMPERATURE_HUMIDITY, (Metric.HUMIDITY, Metric.TEMPERATURE)),
        (SensorFamily.LIGHT, (Metric.LIGHT,)),
        (SensorFamily.CO2_TVOC, (Metric.CO2, Metric.TVOC)),
        (SensorFamily.P100, (Metric.P100,)),
    ],
)
def test_valid_families(
    reading: SensorReading, family: SensorFamily, metrics: tuple[Metric, ...]
) -> None:
    items = tuple(Measurement(metric=metric, current=0) for metric in metrics)
    updated = replace(reading, sensor_family=family, measurements=items)
    assert updated.measurements == items
    assert updated.sensor_family is family


def test_lookup(reading: SensorReading) -> None:
    temperature = reading.get_measurement(Metric.TEMPERATURE)
    assert temperature is not None
    assert temperature.current == 64
    assert temperature.reported_high == 50
    assert reading.get_measurement(Metric.HUMIDITY) is reading.measurements[1]
    assert reading.get_measurement(Metric.LIGHT) is None
    with pytest.raises(TypeError, match="metric"):
        reading.get_measurement("temperature")
