import asyncio
import json
from aiokafka import AIOKafkaProducer
from config.config import KafkaConfig
from config.logger import getLogger

logger = getLogger(__name__)

class KafkaClient:
    _instance = None

    @staticmethod
    def get_instance():
        if KafkaClient._instance is None:
            KafkaClient._instance = KafkaClient()
        return KafkaClient._instance

    def __init__(self):
        if KafkaClient._instance is not None:
            raise Exception("This class is a singleton!")
        else:
            self.producer = None
            self.queue = asyncio.Queue()

    async def connect(self):
        logger.info("Connecting to Kafka broker")
        self.producer = AIOKafkaProducer(
            bootstrap_servers=KafkaConfig.bootstrap_servers
        )
        await self.producer.start()
        logger.info("Connected to Kafka broker")
        asyncio.create_task(self._send_messages())

    async def _send_messages(self):
        while True:
            try:
                topic, message = await self.queue.get()
                logger.debug(f"Sending message to topic {topic}: {message}")
                await self.producer.send_and_wait(topic, json.dumps(message).encode('utf-8'))
                self.queue.task_done()
            except Exception as e:
                logger.error(f"Error sending message to Kafka: {e}")

    def publish(self, topic, message):
        self.queue.put_nowait((topic, message))

    async def close(self):
        await self.producer.stop()
        logger.info("Kafka producer stopped")

