"""Exception hierarchy for the parsing layer.

These exceptions distinguish expected parsing failures so that the
normalizer can later decide whether a message should be processed,
rejected, or quarantined.

All expected parsing failures inherit from :class:`ParsingError`,
which itself inherits from :class:`ValueError`. This allows callers to
catch every expected failure through a single base class::

    try:
        result = parser.parse(payload)
    except ParsingError as exc:
        print(exc)
"""


class ParsingError(ValueError):
    """Base exception for all expected parsing failures.

    Inherits from :class:`ValueError` so that callers who treat malformed
    input as a value error continue to work, while still allowing
    parsing-specific handling via this base class.
    """


class InvalidPayloadError(ParsingError):
    """Raised when the payload itself is structurally invalid.

    Use when:
    - The payload is not a mapping.
    - The payload is empty.
    - A dictionary key is not a string.
    """


class InvalidZoneError(ParsingError):
    """Raised when zone-related fields are missing, ambiguous, or invalid.

    Use when:
    - No zone fields are present.
    - Multiple zones are present.
    - A zone number is invalid.
    - A zone field name is malformed.
    - The zone label is missing or invalid.
    - The error code is missing or invalid.
    """


class InvalidMeasurementError(ParsingError):
    """Raised when measurement-related fields are missing, malformed, or invalid.

    Use when:
    - A metric prefix is unknown.
    - A measurement suffix is unknown.
    - A measurement field has an invalid format.
    - A current value is missing.
    - A measurement contains an invalid numeric value.
    - No measurements are present.
    """


class UnsupportedSensorFamilyError(ParsingError):
    """Raised when valid metrics do not match any supported sensor family.

    Use when the supplied set of otherwise valid metrics doesn't correspond
    to a supported sensor family. For example:
    - Temperature + Light
    - Humidity + TVOC
    - Temperature alone
    - CO₂ alone
    """
