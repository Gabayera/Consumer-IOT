from dataclasses import FrozenInstanceError, replace

import pytest

from consumer.application.parsing.parsed_zone import ParsedZone
from consumer.domain.enums import Metric, SensorFamily
from consumer.domain.measurement import Measurement


def test_immutable_zone_value() -> None:
    zone = ParsedZone(
        zone_number=15,
        zone_label="Zone 15",
        error_code=0,
        sensor_family=SensorFamily.LIGHT,
        measurements=(Measurement(metric=Metric.LIGHT, current=40),),
    )
    assert isinstance(zone.measurements, tuple)
    assert len({zone, replace(zone), replace(zone, zone_number=16)}) == 2
    with pytest.raises(FrozenInstanceError):
        zone.zone_number = 20
