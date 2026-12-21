import asyncio
import random
from controller.base_controller import BaseController
from sensors.sensor_interface import Sensor
from config.logger import getLogger
from async_kafka_client import KafkaClient

class lightSensor(Sensor):
    logger = getLogger("Light Sensor")
    SENSOR_WAIT_TIME = 120
    SENSOR_MARGIN_TIME = 10

    def __init__(self, data: BaseController, zone_number, zone_name=None) -> None:
        self.kafka_client = KafkaClient.get_instance()
        self.controller_data = data
        self.zone_number = zone_number
        self.lb = zone_name or f"Zone {zone_number}"
        self.l_n = 40
        self.l_h = 40
        self.l_l = 40
        self.er = 0

    async def generate_data(self):
        while True:
            wait_time = random.randint(self.SENSOR_WAIT_TIME, self.SENSOR_WAIT_TIME+self.SENSOR_MARGIN_TIME)
            await asyncio.sleep(wait_time)
            self.l_n = round(random.gauss(mu=self.l_n, sigma=3))
            self.l_h = self.l_n if self.l_n > self.l_h else self.l_h
            self.l_l = self.l_n if self.l_n < self.l_l else self.l_l
            data = self.get_dict()
            self.logger.info(data)
            self.kafka_client.publish("sensor", data)

    def get_dict(self):
        zone = f"Z{str(self.zone_number)}_"
        sensor_dict = {
            zone+"L_N": self.l_n,
            zone+"L_H": self.l_h,
            zone+"L_L": self.l_l,
            zone+"LB": self.lb,
            zone+"ER": self.er
        }
        ret_data = self.controller_data.json() | sensor_dict
        return ret_data