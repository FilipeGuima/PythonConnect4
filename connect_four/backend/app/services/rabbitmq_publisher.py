# connect_four/backend/app/services/rabbitmq_publisher.py
import json
import uuid
from datetime import datetime
import pika


EXCHANGE_NAME = "connect4.events"

class RabbitMQPublisher:
    def __init__(self):
        self.connection = pika.BlockingConnection(
            pika.ConnectionParameters(host="localhost")
        )
        self.channel = self.connection.channel()

        self.channel.exchange_declare(
            exchange=EXCHANGE_NAME,
            exchange_type="topic",
            durable=True
        )

    def publish(self, routing_key: str, payload: dict):
        """
        Publish JSON to RabbitMQ exchange with given routing key.
        """
        self.channel.basic_publish(
            exchange=EXCHANGE_NAME,
            routing_key=routing_key,
            body=json.dumps(payload),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2  # make message persistent
            )
        )

    def close(self):
        self.connection.close()


rabbitmq = RabbitMQPublisher()
