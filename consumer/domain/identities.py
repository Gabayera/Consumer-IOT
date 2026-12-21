from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EventId:
    topic: str
    partition: int
    offset: int

    def __post_init__(self) -> None:
        _validate_identifier(self.topic, "topic")
        _validate_integer(self.partition, "partition", minimum=0)
        _validate_integer(self.offset, "offset", minimum=0)

    def __str__(self) -> str:
        return f"{self.topic}:{self.partition}:{self.offset}"


@dataclass(frozen=True, slots=True)
class ZoneId:
    controller_id: str
    zone_number: int

    def __post_init__(self) -> None:
        _validate_identifier(self.controller_id, "controller_id")
        _validate_integer(self.zone_number, "zone_number", minimum=1)

    def __str__(self) -> str:
        return f"{self.controller_id}:{self.zone_number}"


def _validate_identifier(value: str, field_name: str) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a str, got {type(value).__name__}")
    if value == "":
        raise ValueError(f"{field_name} must not be empty")
    if value.isspace():
        raise ValueError(f"{field_name} must not be whitespace-only")
    if value != value.strip():
        raise ValueError(f"{field_name} must not have leading or trailing whitespace")
    if ":" in value:
        raise ValueError(f"{field_name} must not contain ':'")


def _validate_integer(
    value: int,
    field_name: str,
    minimum: int,
) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{field_name} must be an int (not bool), got {type(value).__name__}")
    if value < minimum:
        raise ValueError(f"{field_name} must be >= {minimum}, got {value}")
