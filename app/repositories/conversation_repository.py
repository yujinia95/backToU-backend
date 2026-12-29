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
        
    def get_detail(self, conversation_id: int, user_id: int) -> dict[str, Any] | None:
        """Fetch a conversation with its item, even a deleted one, and the other person."""
        with self.conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    c.id,
                    c.item_id,
                    c.founder_id,
                    c.claimant_id,
                    c.created_at,
                    i.title AS item_title,
                    i.type AS item_type,
                    i.status AS item_status,
                    i.deleted_at IS NOT NULL AS is_item_deleted,
                    u.id AS other_user_id,
                    u.first_name AS other_user_first_name,
                    u.last_name AS other_user_last_name
                FROM conversations AS c
                JOIN items AS i ON i.id = c.item_id
                JOIN users AS u ON u.id = CASE WHEN c.founder_id = %(user_id)s
                    THEN c.claimant_id
                    ELSE c.founder_id
                END
                WHERE c.id = %(conversation_id)s
                """,
                {"conversation_id": conversation_id, "user_id": user_id},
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

    def get_all_by_user_id(self, user_id: int) -> list[dict[str, Any]]:
        """Fetch the user's conversations that have a message, newest message first.

        Unread means the last message is from the other person and is newer than
        the last one this user has read.
        """
        with self.conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    c.id,
                    i.id AS item_id,
                    i.title AS item_title,
                    i.type AS item_type,
                    i.status AS item_status,
                    u.id AS other_user_id,
                    u.first_name AS other_user_first_name,
                    u.last_name AS other_user_last_name,
                    m.id AS message_id,
                    m.sender_id AS message_sender_id,
                    m.content AS message_content,
                    m.created_at AS message_created_at,
                    m.sender_id <> %(user_id)s
                        AND m.id > COALESCE(
                            CASE WHEN c.founder_id = %(user_id)s
                                THEN c.founder_last_read_id
                                ELSE c.claimant_last_read_id
                            END, 0) AS is_unread
                FROM conversations AS c
                JOIN items AS i ON i.id = c.item_id
                JOIN users AS u ON u.id = CASE WHEN c.founder_id = %(user_id)s
                    THEN c.claimant_id
                    ELSE c.founder_id
                END
                -- Only the last message. Conversations with no messages drop out here.
                JOIN LATERAL (
                    SELECT id, sender_id, content, created_at
                    FROM messages
                    WHERE conversation_id = c.id
                    ORDER BY id DESC
                    LIMIT 1
                ) AS m ON TRUE
                WHERE %(user_id)s IN (c.founder_id, c.claimant_id)
                ORDER BY m.id DESC
                """,
                {"user_id": user_id},
            )
            return cursor.fetchall()

    def mark_as_read(self, conversation_id: int, user_id: int) -> None:
        """Save the conversation's latest message as the last one this user has read."""
        with self.conn.cursor() as cursor:
            # Only this user's column changes. GREATEST keeps it from moving backwards.
            cursor.execute(
                """
                UPDATE conversations AS c
                SET founder_last_read_id = CASE WHEN c.founder_id = %(user_id)s
                        THEN GREATEST(c.founder_last_read_id, latest.id)
                        ELSE c.founder_last_read_id
                    END,
                    claimant_last_read_id = CASE WHEN c.claimant_id = %(user_id)s
                        THEN GREATEST(c.claimant_last_read_id, latest.id)
                        ELSE c.claimant_last_read_id
                    END
                FROM (
                    SELECT MAX(id) AS id
                    FROM messages
                    WHERE conversation_id = %(conversation_id)s
                ) AS latest
                WHERE c.id = %(conversation_id)s
                """,
                {"conversation_id": conversation_id, "user_id": user_id},
            )
