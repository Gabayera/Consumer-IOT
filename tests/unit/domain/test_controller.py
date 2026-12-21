from dataclasses import FrozenInstanceError, replace

import pytest

from consumer.domain.controller import ControllerMetadata


@pytest.fixture
def controller() -> ControllerMetadata:
    return ControllerMetadata(
        label="Second Hall",
        controller_type=1,
        ethernet=1,
        signal_quality=85,
        credit=15000,
        ac=1,
        battery=100,
        software_version="2.2.14",
    )


def test_controller_snapshot(controller: ControllerMetadata) -> None:
    assert controller.credit == 15000
    assert controller == replace(controller)
    assert controller != replace(controller, battery=50)
    assert replace(controller, label="Building A: Hall 1").label == "Building A: Hall 1"
    with pytest.raises(FrozenInstanceError):
        controller.battery = 20


@pytest.mark.parametrize("field", ["label", "software_version"])
@pytest.mark.parametrize("value", ["", " ", "\n", " abc", "abc ", None, 42, True, 1.5])
def test_invalid_text(controller: ControllerMetadata, field: str, value: object) -> None:
    with pytest.raises(ValueError if isinstance(value, str) else TypeError, match=field):
        replace(controller, **{field: value})


@pytest.mark.parametrize(
    "field", ["controller_type", "ethernet", "signal_quality", "credit", "ac", "battery"]
)
@pytest.mark.parametrize("value", [True, False, None, "1", 1.5])
def test_integer_types(controller: ControllerMetadata, field: str, value: object) -> None:
    with pytest.raises(TypeError, match=field):
        replace(controller, **{field: value})


@pytest.mark.parametrize(
    ("field", "upper"),
    [
        ("controller_type", None),
        ("ethernet", 1),
        ("signal_quality", 100),
        ("credit", None),
        ("ac", 1),
        ("battery", 100),
    ],
)
def test_integer_limits(controller: ControllerMetadata, field: str, upper: int | None) -> None:
    with pytest.raises(ValueError, match=field):
        replace(controller, **{field: -1})
    for value in (0, upper if upper is not None else 20000):
        assert getattr(replace(controller, **{field: value}), field) == value
    if upper is not None:
        with pytest.raises(ValueError, match=field):
            replace(controller, **{field: upper + 1})


def test_independent_flags(controller: ControllerMetadata) -> None:
    assert controller.has_ethernet is True
    assert controller.is_on_battery is False
    assert replace(controller, ethernet=0).has_ethernet is False
    assert replace(controller, ac=0).is_on_battery is True
