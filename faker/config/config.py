import yaml
import os


PATH = os.path.dirname(os.path.realpath(__file__))+"/"


with open(PATH+"config.yml") as file:
    config = yaml.load(file, Loader=yaml.Loader)


class Config(object):
    _config = config

    @classmethod
    def get_property(cls, element, property_name):
        if element not in cls._config.keys():
            return None
        if property_name not in cls._config[element].keys():
            return None
        return cls._config[element][property_name]


class LoggerConfig:
    __element = "logger"
    file : str = Config.get_property(__element, "file")
    formatter : str = Config.get_property(__element, "formatter")


class KafkaConfig:
    __element = "kafka"
    bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS") or Config.get_property(__element, "bootstrap_servers")