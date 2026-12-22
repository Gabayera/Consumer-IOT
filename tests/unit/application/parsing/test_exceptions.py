import pytest

from consumer.application.parsing.exceptions import (
    InvalidMeasurementError,
    InvalidPayloadError,
    InvalidZoneError,
    ParsingError,
    UnsupportedSensorFamilyError,
)


@pytest.mark.parametrize(
    "error",
    [InvalidMeasurementError, InvalidPayloadError, InvalidZoneError, UnsupportedSensorFamilyError],
)
def test_expected_parsing_errors(error: type[ParsingError]) -> None:
    assert issubclass(ParsingError, ValueError)
    with pytest.raises(ParsingError, match="Malformed reading"):
        raise error("Malformed reading")
