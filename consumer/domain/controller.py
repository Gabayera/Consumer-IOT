from dataclasses import dataclass

_INT_CONSTRAINTS: dict[str, tuple[int, int | None]] = {
    "controller_type": (0, None),
    "ethernet": (0, 1),
    "signal_quality": (0, 100),
    "credit": (0, None),
    "ac": (0, 1),
    "battery": (0, 100),
}


@dataclass(frozen=True, slots=True, kw_only=True)
class ControllerMetadata:
    label: str
    controller_type: int
    ethernet: int
    signal_quality: int
    credit: int
    ac: int
    battery: int
    software_version: str

    def __post_init__(self) -> None:
        for field_name in ("label", "software_version"):
            value = getattr(self, field_name)
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")
            if not value or value != value.strip():
                raise ValueError(f"{field_name} must be nonempty without surrounding whitespace")

        for field_name, (lower, upper) in _INT_CONSTRAINTS.items():
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{field_name} must be an integer")
            if value < lower:
                raise ValueError(f"{field_name} must be at least {lower}")
            if upper is not None and value > upper:
                raise ValueError(f"{field_name} must be at most {upper}")

    @property
    def has_ethernet(self) -> bool:
        return self.ethernet == 1

    @property
    def is_on_battery(self) -> bool:
        return self.ac == 0
