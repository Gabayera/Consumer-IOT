import asyncio
import random
from controller.base_controller import BaseController
from sensors import Sensor, TempHumiditySensor, lightSensor, Co2TvocSensor, P100Sensor
from config.logger import getLogger
from typing import List


class Controller:
    logger = getLogger("Controller Logger")
    CONTROLLER_WAIT_TIME = 300
    CONTROLLER_MARGIN_TIME = 10

    def __init__(self, name: str, ID: str, s_t: int=0, s_l: int=0, s_c: int=0, s_p: int=0, T=1, ETH=None, GSQ=None, CR=None, AC=None, BAT=None, SV="2.2.14") -> None:
        self.data : BaseController = BaseController(ID, name, T, ETH, GSQ, CR, AC, BAT, SV)
        self.sensors: List[Sensor] = list()
        self.__add_sensors(s_t, s_l, s_c, s_p)

    def __add_sensors(self, s_t: int, s_l: int, s_c: int, s_p: int):
        zone = 0
        for _ in range(s_t):
            zone += 1
            self.sensors.append(TempHumiditySensor(self.data, zone))
        for _ in range(s_l):
            zone += 1
            self.sensors.append(lightSensor(self.data, zone))
        for _ in range(s_c):
            zone += 1
            self.sensors.append(Co2TvocSensor(self.data, zone))
        for _ in range(s_p):
            zone += 1
            self.sensors.append(P100Sensor(self.data, zone))

    async def change_base_data(self):
        while True:
            wait_time = random.randint(self.CONTROLLER_WAIT_TIME, self.CONTROLLER_WAIT_TIME+self.CONTROLLER_MARGIN_TIME)
            await asyncio.sleep(wait_time)
            self.logger.info(f"Change controller {self.data.d_lb} data")
            self.data.change_data()

    async def generate_data(self):
        self.logger.info(f"Start generating data from {self.data.d_lb}")
        await asyncio.gather(*[sensor.generate_data() for sensor in self.sensors])