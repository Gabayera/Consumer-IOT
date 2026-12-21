import asyncio
from controller.controller import Controller
from config.logger import getLogger
from async_kafka_client import KafkaClient

logger = getLogger("App")


async def run_controller():
    client = KafkaClient.get_instance()
    logger.info("App STARTED")
    logger.info("Creating Consumers")
    c1 = Controller("Main Hall", "5300343232510b37353339", 6, 2, 1)
    c2 = Controller("First Hall", "5300343232510b37353340", 1, 2, 1, 10)
    c3 = Controller("Second Hall", "5300343232510b37353341", 15, 10, 1)
    logger.info("Start Generating data ...")
    await asyncio.gather(
        client.connect(),
        c1.generate_data(), c1.change_base_data(),
        c2.generate_data(), c2.change_base_data(),
        c3.generate_data(), c3.change_base_data()
    )


if __name__ == "__main__":
    asyncio.run(run_controller())
    