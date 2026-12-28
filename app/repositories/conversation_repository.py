from typing import Any
from psycopg import Connection

class ConversationRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def get_by_id(self, conversation_id: int) -> dict[str, Any] | None:
        with self.conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, item_id, founder_id, claimant_id, created_at
                FROM conversations AS c
                WHERE c.id = %s
                """,
                (conversation_id,),
            )
            return cursor.fetchone()
        
    def find(self, item_id: int, founder_id: int, claimant_id: int) -> dict[str,Any] | None:
        """Fetch the conversation for this item and pair of users, or return None."""
        with self.conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, item_id, founder_id, claimant_id, created_at
                FROM conversations
                WHERE item_id = %s
                  AND founder_id = %s
                  AND claimant_id = %s
                """,
                (item_id, founder_id, claimant_id),
            )
            return cursor.fetchone()       
        
    def create(self, item_id: int, founder_id: int, claimant_id: int) -> dict[str,Any] | None:
        """Insert a conversation and return the saved row."""
        with self.conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO conversations (item_id, founder_id, claimant_id)
                VALUES (%s, %s, %s)
                RETURNING id, item_id, founder_id, claimant_id, created_at
                """,
                (item_id, founder_id, claimant_id),
            )
            return cursor.fetchone()
