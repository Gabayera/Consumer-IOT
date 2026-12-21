from dataclasses import FrozenInstanceError, replace

import pytest

from consumer.domain.identities import EventId, ZoneId


class TestEventId:
    def test_create_valid_event_id(self) -> None:
        event_id = EventId(
            topic="sensor",
            partition=2,
            offset=1458,
        )

        assert event_id.topic == "sensor"
        assert event_id.partition == 2
        assert event_id.offset == 1458

    def test_accept_zero_partition_and_offset(self) -> None:
        event_id = EventId(
            topic="sensor",
            partition=0,
            offset=0,
        )

        assert event_id.partition == 0
        assert event_id.offset == 0

    def test_string_representation(self) -> None:
        event_id = EventId("sensor", 2, 1458)

        assert str(event_id) == "sensor:2:1458"

    def test_accept_topic_with_version(self) -> None:
        event_id = EventId("readings.v1", 1, 200)

        assert str(event_id) == "readings.v1:1:200"

    def test_same_source_records_are_equal(self) -> None:
        first = EventId("sensor", 0, 100)
        second = EventId("sensor", 0, 100)

        assert first == second

    @pytest.mark.parametrize(
        ("topic", "partition", "offset"),
        [
            ("another-topic", 0, 100),
            ("sensor", 1, 100),
            ("sensor", 0, 101),
        ],
    )
    def test_different_source_records_are_not_equal(
        self,
        topic: str,
        partition: int,
        offset: int,
    ) -> None:
        original = EventId("sensor", 0, 100)
        different = EventId(topic, partition, offset)

        assert original != different

    def test_event_id_is_hashable(self) -> None:
        first = EventId("sensor", 0, 100)
        second = EventId("sensor", 0, 100)
        third = EventId("sensor", 0, 101)

        identities = {first, second, third}

        assert len(identities) == 2

    def test_event_id_is_immutable(self) -> None:
        event_id = EventId("sensor", 0, 100)

        with pytest.raises(FrozenInstanceError):
            event_id.offset = 200

    @pytest.mark.parametrize(
        "topic",
        ["", " ", "\t", "\n", " sensor", "sensor ", "sensor:raw"],
    )
    def test_reject_invalid_topic(self, topic: str) -> None:
        with pytest.raises(ValueError, match="topic"):
            EventId(topic, 0, 100)

    @pytest.mark.parametrize("topic", [None, 123, True, 1.5, b"sensor"])
    def test_reject_invalid_topic_type(self, topic: object) -> None:
        with pytest.raises(TypeError, match="topic"):
            EventId(topic, 0, 100)

    @pytest.mark.parametrize("partition", [-1, -10])
    def test_reject_negative_partition(self, partition: int) -> None:
        with pytest.raises(ValueError, match="partition"):
            EventId("sensor", partition, 100)

    @pytest.mark.parametrize("partition", [None, "0", 1.5, True, False])
    def test_reject_invalid_partition_type(self, partition: object) -> None:
        with pytest.raises(TypeError, match="partition"):
            EventId("sensor", partition, 100)

    @pytest.mark.parametrize("offset", [-1, -100])
    def test_reject_negative_offset(self, offset: int) -> None:
        with pytest.raises(ValueError, match="offset"):
            EventId("sensor", 0, offset)

    @pytest.mark.parametrize("offset", [None, "100", 1.5, True, False])
    def test_reject_invalid_offset_type(self, offset: object) -> None:
        with pytest.raises(TypeError, match="offset"):
            EventId("sensor", 0, offset)

    def test_accept_large_offset(self) -> None:
        offset = 2**63 - 1
        event_id = EventId("sensor", 0, offset)

        assert event_id.offset == offset

    def test_replayed_event_has_stable_identity(self) -> None:
        original = EventId("sensor", 2, 1050)
        replayed = EventId("sensor", 2, 1050)

        assert original == replayed
        assert str(original) == str(replayed)
        assert hash(original) == hash(replayed)


class TestZoneId:
    def test_create_valid_zone_id(self) -> None:
        zone_id = ZoneId(
            controller_id="5300343232510b37353341",
            zone_number=15,
        )

        assert zone_id.controller_id == "5300343232510b37353341"
        assert zone_id.zone_number == 15

    def test_string_representation(self) -> None:
        zone_id = ZoneId("5300343232510b37353341", 15)

        assert str(zone_id) == "5300343232510b37353341:15"

    def test_preserve_leading_zeros(self) -> None:
        zone_id = ZoneId("0000123", 1)

        assert zone_id.controller_id == "0000123"
        assert str(zone_id) == "0000123:1"

    def test_preserve_controller_id_capitalization(self) -> None:
        zone_id = ZoneId("ABC123def", 1)

        assert zone_id.controller_id == "ABC123def"

    @pytest.mark.parametrize("zone_number", [1, 9, 10, 15, 26, 100])
    def test_accept_positive_zone_numbers(self, zone_number: int) -> None:
        zone_id = ZoneId("controller-1", zone_number)

        assert zone_id.zone_number == zone_number

    def test_same_zones_are_equal(self) -> None:
        first = ZoneId("controller-1", 15)
        second = ZoneId("controller-1", 15)

        assert first == second

    def test_same_zone_number_on_different_controllers(self) -> None:
        first = ZoneId("controller-1", 1)
        second = ZoneId("controller-2", 1)

        assert first != second
        assert str(first) != str(second)

    def test_different_zones_on_same_controller(self) -> None:
        first = ZoneId("controller-1", 1)
        second = ZoneId("controller-1", 2)

        assert first != second
        assert str(first) != str(second)

    def test_zone_id_is_hashable(self) -> None:
        first = ZoneId("controller-1", 1)
        second = ZoneId("controller-1", 1)
        third = ZoneId("controller-1", 2)

        identities = {first, second, third}

        assert len(identities) == 2

    def test_zone_id_can_be_used_as_dictionary_key(self) -> None:
        original = ZoneId("controller-1", 15)
        equivalent = ZoneId("controller-1", 15)

        readings = {original: 64}

        assert readings[equivalent] == 64

    def test_zone_id_is_immutable(self) -> None:
        zone_id = ZoneId("controller-1", 1)

        with pytest.raises(FrozenInstanceError):
            zone_id.zone_number = 2

    @pytest.mark.parametrize(
        "controller_id",
        ["", " ", "\t", "\n", " abc", "abc ", "abc:123"],
    )
    def test_reject_invalid_controller_id(
        self,
        controller_id: str,
    ) -> None:
        with pytest.raises(ValueError, match="controller_id"):
            ZoneId(controller_id, 1)

    @pytest.mark.parametrize(
        "controller_id",
        [None, 123, 1.5, True, b"controller"],
    )
    def test_reject_invalid_controller_id_type(
        self,
        controller_id: object,
    ) -> None:
        with pytest.raises(TypeError, match="controller_id"):
            ZoneId(controller_id, 1)

    @pytest.mark.parametrize("zone_number", [0, -1, -15])
    def test_reject_non_positive_zone_number(
        self,
        zone_number: int,
    ) -> None:
        with pytest.raises(ValueError, match="zone_number"):
            ZoneId("controller-1", zone_number)

    @pytest.mark.parametrize("zone_number", [None, "1", 1.5, True, False])
    def test_reject_invalid_zone_number_type(
        self,
        zone_number: object,
    ) -> None:
        with pytest.raises(TypeError, match="zone_number"):
            ZoneId("controller-1", zone_number)

    def test_replacement_creates_independent_zone_id(self) -> None:
        original = ZoneId("controller-1", 1)
        updated = replace(original, zone_number=2)

        assert original.zone_number == 1
        assert updated.zone_number == 2
        assert original != updated
