import asyncio
import random
from sensors.sensor_interface import Sensor
from controller.base_controller import BaseController
from config.logger import getLogger
from async_kafka_client import KafkaClient

class Co2TvocSensor(Sensor):
    logger = getLogger("CO2 TVOC Sensor")
    SENSOR_WAIT_TIME = 120
    SENSOR_MARGIN_TIME = 10

    def __init__(self, data: BaseController, zone_number, zone_name=None) -> None:
        self.kafka_client = KafkaClient.get_instance()
        self.controller_data = data
        self.zone_number = zone_number
        self.lb = zone_name or f"Zone {zone_number}"
        self.c_n = 17
        self.c_h = 17
        self.c_l = 17
        self.v_n = 28
        self.v_h = 28
        self.v_l = 28
        self.er = 0

    async def generate_data(self):
        while True:
            wait_time = random.randint(self.SENSOR_WAIT_TIME, self.SENSOR_WAIT_TIME+self.SENSOR_MARGIN_TIME)
            await asyncio.sleep(wait_time)
            self.c_n = round(random.gauss(mu=self.c_n, sigma=3))
            self.c_h = self.c_n if self.c_n > self.c_h else self.c_h
            self.c_l = self.c_n if self.c_n < self.c_l else self.c_l
            self.v_n = round(random.gauss(mu=self.v_n, sigma=2))
            self.v_h = self.v_n if self.v_n > self.v_h else self.v_h
            self.v_l = self.v_n if self.v_n < self.v_l else self.v_l
            data = self.get_dict()
            self.logger.info(data)
            self.kafka_client.publish("sensor", data)

    def get_dict(self):
        zone = f"Z{str(self.zone_number)}_"
        sensor_dict = {
            zone+"C_N": self.c_n,
            zone+"C_H": self.c_h,
            zone+"C_L": self.c_l,
            zone+"V_N": self.v_n,
            zone+"V_H": self.v_h,
            zone+"V_L": self.v_l,
            zone+"LB": self.lb,
            zone+"ER": self.er
        }
        ret_data = self.controller_data.json() | sensor_dict
        return ret_data