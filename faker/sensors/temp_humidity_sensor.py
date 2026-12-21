import asyncio
import random
from controller.base_controller import BaseController
from sensors.sensor_interface import Sensor
from config.logger import getLogger
from async_kafka_client import KafkaClient


class TempHumiditySensor(Sensor):
    logger = getLogger("Temp and Humidity Sensor")
    SENSOR_WAIT_TIME = 10
    SENSOR_MARGIN_TIME = 10

    def __init__(self, data: BaseController, zone_number, zone_name=None) -> None:
        self.kafka_client = KafkaClient.get_instance()
        self.controller_data = data
        self.zone_number = zone_number
        self.lb = zone_name or f"Zone {zone_number}"
        self.t_n = 50
        self.t_h = 50
        self.t_l = 50
        self.h_n = 20
        self.h_h = 20
        self.h_l = 0
        self.er = 0

    async def generate_data(self):
        while True:
            wait_time = random.randint(self.SENSOR_WAIT_TIME, self.SENSOR_WAIT_TIME+self.SENSOR_MARGIN_TIME)
            await asyncio.sleep(wait_time)
            self.t_n = round(random.gauss(mu=self.t_n, sigma=6))
            self.t_h = self.t_n if self.t_n > self.t_n else self.t_h
            self.t_l = self.t_n if self.t_n < self.t_l else self.t_l
            self.h_n = round(random.gauss(mu=self.h_n, sigma=6))
            self.h_h = self.h_n if self.h_n > self.h_h else self.h_h
            self.h_l = self.h_n if self.h_n < self.h_l else self.h_l
            data = self.get_dict()
            self.logger.info(data)
            self.kafka_client.publish("sensor", data)

    def get_dict(self):
        zone = f"Z{str(self.zone_number)}_"
        sensor_dict = {
            zone+"T_N": self.t_n,
            zone+"T_H": self.t_h,
            zone+"T_L": self.t_l,
            zone+"H_N": self.h_n,
            zone+"H_H": self.h_h,
            zone+"H_L": self.h_l,
            zone+"LB": self.lb,
            zone+"ER": self.er
        }
        ret_data = self.controller_data.json() | sensor_dict
        return ret_data