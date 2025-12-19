import json
import pika
import time


class RabbitMQPublisher:
    CONNECT4_EXCHANGE = "connect4.events"
    PLATFORM_EXCHANGE = "platform.events"

    def __init__(
        self,
        host="localhost",
        port=5672,
        username="user",
        password="password",
        max_retries=5
    ):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.max_retries = max_retries

        self.connection = None
        self.channel = None
        self.connect()

    # --------------------------
    #  Connection Handling
    # --------------------------
    def connect(self):
        credentials = pika.PlainCredentials(self.username, self.password)

        for attempt in range(1, self.max_retries + 1):
            try:
                self.connection = pika.BlockingConnection(
                    pika.ConnectionParameters(
                        host=self.host,
                        port=self.port,
                        credentials=credentials,
                        heartbeat=30,
                        blocked_connection_timeout=5
                    )
                )
                self.channel = self.connection.channel()

                # Declare BOTH exchanges (idempotent operation)
                self.channel.exchange_declare(
                    exchange=self.CONNECT4_EXCHANGE,
                    exchange_type="topic",
                    durable=True
                )

                self.channel.exchange_declare(
                    exchange=self.PLATFORM_EXCHANGE,
                    exchange_type="topic",
                    durable=True
                )

                print("RabbitMQ: connection established")
                return

            except Exception as e:
                print(f"[RabbitMQ] Connection attempt {attempt} failed: {e}")
                time.sleep(2)

        raise RuntimeError("Could not connect to RabbitMQ after multiple attempts")

    def ensure_connection(self):
        if not self.connection or self.connection.is_closed:
            print("RabbitMQ connection lost → reconnecting...")
            self.connect()

        if not self.channel or self.channel.is_closed:
            print("RabbitMQ channel lost → reconnecting...")
            self.connect()

    # --------------------------
    #  Generic Publish Helper
    # --------------------------
    def safe_publish(
        self,
        exchange: str,
        routing_key: str,
        payload: dict,
        event_type: str
    ):
        body = json.dumps(payload)

        properties = pika.BasicProperties(
            content_type="application/json",
            headers={"__TypeId__": event_type}
        )

        for attempt in range(1, self.max_retries + 1):
            try:
                self.ensure_connection()
                self.channel.basic_publish(
                    exchange=exchange,
                    routing_key=routing_key,
                    body=body,
                    properties=properties
                )
                return
            except Exception as e:
                print(f"[RabbitMQ] Error publishing message (attempt {attempt}): {e}")
                self.connect()
                time.sleep(0.2)

        raise RuntimeError("Failed to publish after retries")

    # --------------------------
    #  Connect4 Domain Events
    # --------------------------
    def publish_game_created(self, payload: dict):
        self.safe_publish(
            exchange=self.CONNECT4_EXCHANGE,
            routing_key="connect4.game.created.event",
            payload=payload,
            event_type="be.kdg.banditgames.common.events.connect4.Connect4GameCreatedEvent"
        )

    def publish_move_made(self, payload: dict):
        self.safe_publish(
            exchange=self.CONNECT4_EXCHANGE,
            routing_key="connect4.move.made.event",
            payload=payload,
            event_type="be.kdg.banditgames.common.events.connect4.Connect4MoveMadeEvent"
        )

    def publish_game_result(self, payload: dict):
        self.safe_publish(
            exchange=self.CONNECT4_EXCHANGE,
            routing_key="connect4.game.result.event",
            payload=payload,
            event_type="be.kdg.banditgames.common.events.connect4.Connect4GameResultEvent"
        )

    # --------------------------
    #  Platform Events
    # --------------------------
    def publish_achievement_unlocked(self, payload: dict):
        self.safe_publish(
            exchange=self.PLATFORM_EXCHANGE,
            routing_key="achievement.unlocked.connect4",
            payload=payload,
            event_type="be.kdg.banditgames.common.events.generic.GenericAchievementEvent"
        )

    # --------------------------
    #  Shutdown
    # --------------------------
    def close(self):
        if self.connection and self.connection.is_open:
            self.connection.close()


# Global instance
rabbitmq_publisher = RabbitMQPublisher()
