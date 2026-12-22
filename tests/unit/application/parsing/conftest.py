import pytest

from consumer.application.parsing.measurement_parser import MeasurementParser
from consumer.application.parsing.zone_parser import ZoneParser


@pytest.fixture
def measurement_parser() -> MeasurementParser:
    return MeasurementParser()


@pytest.fixture
def zone_parser(measurement_parser: MeasurementParser) -> ZoneParser:
    return ZoneParser(measurement_parser=measurement_parser)


@pytest.fixture
def controller_fields() -> dict[str, object]:
    return {
        "ID": "5300343232510b37353341",
        "T": 1,
        "ETH": 1,
        "GSQ": 85,
        "CR": 15000,
        "AC": 1,
        "BAT": 100,
        "D_LB": "Second Hall",
        "SV": "2.2.14",
    }


@pytest.fixture
def temperature_payload(controller_fields: dict[str, object]) -> dict[str, object]:
    return controller_fields | {
        "Z15_T_N": 64,
        "Z15_T_H": 50,
        "Z15_T_L": 43,
        "Z15_H_N": 38,
        "Z15_H_H": 40,
        "Z15_H_L": 20,
        "Z15_LB": "Zone 15",
        "Z15_ER": 0,
    }


@pytest.fixture
def light_payload(controller_fields: dict[str, object]) -> dict[str, object]:
    return controller_fields | {
        "Z18_L_N": 40,
        "Z18_L_H": 60,
        "Z18_L_L": 20,
        "Z18_LB": "Zone 18",
        "Z18_ER": 0,
    }


@pytest.fixture
def co2_tvoc_payload(controller_fields: dict[str, object]) -> dict[str, object]:
    return controller_fields | {
        "Z26_C_N": 17,
        "Z26_C_H": 25,
        "Z26_C_L": 10,
        "Z26_V_N": 28,
        "Z26_V_H": 35,
        "Z26_V_L": 15,
        "Z26_LB": "Zone 26",
        "Z26_ER": 0,
    }


@pytest.fixture
def p100_payload(controller_fields: dict[str, object]) -> dict[str, object]:
    return controller_fields | {
        "Z10_P_N": 98,
        "Z10_P_H": 110,
        "Z10_P_L": 70,
        "Z10_LB": "Zone 10",
        "Z10_ER": 0,
    }
