from enum import StrEnum, unique


@unique
class Metric(StrEnum):
    TEMPERATURE = "temperature"  # producer prefix: T
    HUMIDITY = "humidity"  # producer prefix: H
    LIGHT = "light"  # producer prefix: L
    CO2 = "co2"  # producer prefix: C
    TVOC = "tvoc"  # producer prefix: V
    P100 = "p100"  # producer prefix: P

    @property
    def prefix(self) -> str:
        return _PREFIXES[self]


@unique
class SensorFamily(StrEnum):
    TEMPERATURE_HUMIDITY = "temperature_humidity"
    LIGHT = "light"
    CO2_TVOC = "co2_tvoc"
    P100 = "p100"

    @property
    def required_metrics(self) -> frozenset[Metric]:
        return _FAMILY_METRICS[self]


_PREFIXES: dict[Metric, str] = {
    Metric.TEMPERATURE: "T",
    Metric.HUMIDITY: "H",
    Metric.LIGHT: "L",
    Metric.CO2: "C",
    Metric.TVOC: "V",
    Metric.P100: "P",
}

_FAMILY_METRICS: dict[SensorFamily, frozenset[Metric]] = {
    SensorFamily.TEMPERATURE_HUMIDITY: frozenset({Metric.TEMPERATURE, Metric.HUMIDITY}),
    SensorFamily.LIGHT: frozenset({Metric.LIGHT}),
    SensorFamily.CO2_TVOC: frozenset({Metric.CO2, Metric.TVOC}),
    SensorFamily.P100: frozenset({Metric.P100}),
}
