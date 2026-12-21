import asyncio
import random
from controller.base_controller import BaseController
from sensors.sensor_interface import Sensor
from config.logger import getLogger
from async_kafka_client import KafkaClient

class P100Sensor(Sensor):
    logger = getLogger("P100 Sensor")
    SENSOR_WAIT_TIME = 120
    SENSOR_MARGIN_TIME = 10

    def __init__(self, data: BaseController, zone_number, zone_name=None) -> None:
        self.kafka_client = KafkaClient.get_instance()
        self.controller_data = data
        self.zone_number = zone_number
        self.lb = zone_name or f"Zone {zone_number}"
        self.p_n = 98
        self.p_h = 98
        self.p_l = 98
        self.er = 0

    async def generate_data(self):
        while True:
            wait_time = random.randint(self.SENSOR_WAIT_TIME, self.SENSOR_WAIT_TIME+self.SENSOR_MARGIN_TIME)
            await asyncio.sleep(wait_time)
            self.p_n = round(random.gauss(mu=self.p_n, sigma=10))
            self.p_h = self.p_n if self.p_n > self.p_h else self.p_h
            self.p_l = self.p_n if self.p_n < self.p_l else self.p_l
            data = self.get_dict()
            self.logger.info(data)
            self.kafka_client.publish("sensor", data)

    def get_dict(self):
        zone = f"Z{str(self.zone_number)}_"
        sensor_dict = {
            zone+"P_N": self.p_n,
            zone+"P_H": self.p_h,
            zone+"P_L": self.p_l,
            zone+"LB": self.lb,
            zone+"ER": self.er
        }
        ret_data = self.controller_data.json() | sensor_dict
        return ret_data