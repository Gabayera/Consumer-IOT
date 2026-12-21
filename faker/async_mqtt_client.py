import random
import asyncio
import aiomqtt
import json
from queue import Queue
from config.logger import getLogger
from config.config import MQTTConfig


class MqttClient():
    __instance = None
    RECONNECT_INTERVAL = 1
    logger = getLogger("MQTT Client")

    @staticmethod
    def getInstance() -> "MqttClient":
        """ Static access method. """
        if MqttClient.__instance == None:
            MqttClient()
        return MqttClient.__instance

    def __init__(self):
        if self.__instance != None:
            raise Exception("This class is a singleton!")
        else:
            MqttClient.__instance = self
            self.broker = MQTTConfig.broker
            self.port = int(MQTTConfig.port)
            self.topic = "sensor"
            self.client_id = f'publish-{random.randint(0, 1000)}'
            self.username = MQTTConfig.user
            self.password = MQTTConfig.password
            self.background_tasks = set()
            self.publish_queue = Queue(maxsize=1000)

    async def connect(self):
        while True:
            try:
                async with aiomqtt.Client(hostname=self.broker, port=self.port, username=self.username, password=self.password) as client:
                    while True:
                        while not self.publish_queue.empty():
                            await client.publish(self.topic, payload=self.publish_queue.get())
                        await asyncio.sleep(1)
            except aiomqtt.MqttError as error:
                self.logger.warning(f'Error Publish message "{error}"')
                await asyncio.sleep(self.RECONNECT_INTERVAL)

    def publish(self, data):
        if not self.publish_queue.full():
            self.publish_queue.put(json.dumps(data))
        else:
            self.logger.warning(f"mqtt publish queue is full")

    async def run(self):
        loop = asyncio.get_event_loop()
        # Listen for mqtt messages in an (unawaited) asyncio task
        task = loop.create_task(self.connect())
        # Save a reference to the task so it doesn't get garbage collected
        self.background_tasks.add(task)
        task.add_done_callback(self.background_tasks.remove)
        # Infinitely do something else (e.g. handling HTTP requests)
        while True:
            await asyncio.sleep(1)

# asyncio.run(main())
if __name__ == "__main__":
    client = MqttClient.getInstance()
    for i in range(100):
        asyncio.run(client.publish("data"))