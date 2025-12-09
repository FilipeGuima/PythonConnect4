from connect_four.backend.app.events.rabbitmq_publisher import rabbitmq_publisher

class AchievementService:
    # hardcode UUIDs from SQL
    FIRST_CONNECT = "00000000-0000-0000-0000-000000000011"
    VERTICAL_MASTER = "00000000-0000-0000-0000-000000000012"
    DIAGONAL_GENIUS = "00000000-0000-0000-0000-000000000013"
    HORIZONTAL_HERO = "00000000-0000-0000-0000-000000000014"
    SPEEDSTER = "00000000-0000-0000-0000-000000000015"
    LATE_GAME_LEGEND = "00000000-0000-0000-0000-000000000016"

    def check_achievements(self, session, winner_id, win_type):
        """
        win_type: 'vertical', 'horizontal', 'diagonal'
        session: GameSession
        winner_id: str
        """

        move_count = session.engine.total_moves
        disc_count = sum(cell != 0 for row in session.engine.board.grid for cell in row)

        # First Connect – always true for now (no historic tracking)
        self.unlock(session, winner_id, self.FIRST_CONNECT)

        if win_type == "vertical":
            self.unlock(session, winner_id, self.VERTICAL_MASTER)

        if win_type == "horizontal":
            self.unlock(session, winner_id, self.HORIZONTAL_HERO)

        if win_type == "diagonal":
            self.unlock(session, winner_id, self.DIAGONAL_GENIUS)

        if move_count < 10:
            self.unlock(session, winner_id, self.SPEEDSTER)

        if disc_count >= 38:
            self.unlock(session, winner_id, self.LATE_GAME_LEGEND)

    def unlock(self, session, player_id, achievement_id):
        payload = {
            "sessionId": session.session_id,
            "playerId": player_id,
            "achievementId": achievement_id
        }

        # send to RabbitMQ
        print("Publishing achievement unlocked: ",payload)
        rabbitmq_publisher.publish_achievement_unlocked(payload)


achievement_service = AchievementService()
