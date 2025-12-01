import json
import pika
import time


class RabbitMQPublisher:
    EXCHANGE = "connect4.events"
    ROUTING_KEY = "connect4.game.created.event"

    def __init__(self, host="localhost", port=5672, username="user", password="password", max_retries=5):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.connection = None
        self.channel = None
        self.max_retries = max_retries
        self.connect()

    def connect(self):
        """Connects to RabbitMQ with retry and declares the exchange."""
        credentials = pika.PlainCredentials(self.username, self.password)
        attempts = 0
        while attempts < self.max_retries:
            try:
                self.connection = pika.BlockingConnection(
                    pika.ConnectionParameters(host=self.host, port=self.port, credentials=credentials)
                )
                self.channel = self.connection.channel()
                # Declare exchange to ensure it exists
                self.channel.exchange_declare(exchange=self.EXCHANGE, exchange_type="topic", durable=True)
                return
            except pika.exceptions.AMQPConnectionError:
                attempts += 1
                print(f"RabbitMQ not ready, retrying ({attempts}/{self.max_retries})...")
                time.sleep(2)
        raise ConnectionError("Could not connect to RabbitMQ after multiple attempts")


    def publish_game_created(self, payload: dict):
        properties = pika.BasicProperties(
            content_type='application/json',
            headers={'__TypeId__': 'be.kdg.banditgames.common.events.GameCreatedEvent'}
        )
        self.channel.basic_publish(
            exchange='connect4.events',
            routing_key='connect4.game.created.event',
            body=json.dumps(payload),
            properties=properties
        )

    def publish_move_made(self, payload: dict):
        properties = pika.BasicProperties(
            content_type='application/json',
            headers={'__TypeId__': 'be.kdg.banditgames.common.events.MoveMadeEvent'}
        )
        self.channel.basic_publish(
            exchange='connect4.events',
            routing_key='connect4.move.made.event',
            body=json.dumps(payload),
            properties=properties
        )

    def publish_game_result(self, payload: dict):
        properties = pika.BasicProperties(
            content_type='application/json',
            headers={'__TypeId__': 'be.kdg.banditgames.common.events.GameResultEvent'}
        )
        self.channel.basic_publish(
            exchange='connect4.events',
            routing_key='connect4.game.result.event',
            body=json.dumps(payload),
            properties=properties
        )

    def close(self):
        if self.connection and self.connection.is_open:
            self.connection.close()


# Global publisher instance
rabbitmq_publisher = RabbitMQPublisher()
