from abc import ABCMeta, abstractmethod
from controller.base_controller import BaseController

class Sensor(metaclass=ABCMeta):

    @abstractmethod
    def __init__(self, data: BaseController, zone_number: int, zone_name: str | None = None) -> None:
        """Init sensor class with base controller data"""
        raise NotImplementedError

    @abstractmethod
    async def generate_data(self):
        """Generate sensor's data for data faker"""
        raise NotImplementedError