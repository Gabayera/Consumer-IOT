import os
import logging
import sys
from logging.handlers import TimedRotatingFileHandler
from config.config import LoggerConfig


LOG_FILE = LoggerConfig.file
if not os.path.exists(os.path.dirname(LOG_FILE)):
    os.makedirs(os.path.dirname(LOG_FILE))


formatter = logging.Formatter(LoggerConfig.formatter)
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(formatter)
file_handler = TimedRotatingFileHandler(LOG_FILE, when="midnight", interval=1)
file_handler.setFormatter(formatter)
logging.basicConfig(level=logging.INFO,
                    format=LoggerConfig.formatter,
                    handlers=[console_handler ,file_handler])


def get_console_handler():
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)
    return console_handler


def get_file_handler():
    global file_handler
    file_handler.setLevel(logging.INFO)
    return file_handler


def getLogger(logger_name):
    logger = logging.getLogger(logger_name)
    logger.addHandler(get_console_handler())
    logger.addHandler(get_file_handler())
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


__all__ = ["getLogger", ]