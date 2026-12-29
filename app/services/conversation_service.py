from psycopg import Connection
from typing import Any

from app.schemas.item import ItemType, ItemStatus
from app.exceptions.conversation import ConversationNotFoundError, NotConversationMemberError, CannotContactOwnItemError, ItemReturnedError
from app.exceptions.item import ItemNotFoundError
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.item_repository import ItemRepository


class ConversationService:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn
        self.conversation_repository = ConversationRepository(self.conn)
        self.item_repository = ItemRepository(self.conn)

    def check_membership(self, conversation_id: int, user_id: int) -> dict[str, Any]:
        """Raise if the conversation does not exist or the user is not in it."""
        conversation = self.conversation_repository.get_by_id(conversation_id)

        # no such conversation
        if conversation is None:
            raise ConversationNotFoundError("Conversation not found.")

        # the user is neither the founder nor the claimant
        if user_id != conversation["founder_id"] and user_id != conversation["claimant_id"]:
            raise NotConversationMemberError("You are not a member of this conversation.")
        
        return conversation
        
    def create_conversation(self, item_id: int, user_id: int) -> dict[str, Any]:
        """Return the conversation for this item and user, creating it if none exists."""
        
        post = self.item_repository.get_by_id(item_id)
        if post is None:
            raise ItemNotFoundError("Item not found.")
        if post["user_id"] == user_id:
            raise CannotContactOwnItemError("You cannot start a conversation about your own item.")
        if post["type"] == ItemType.LOST:
            claimant_id = post["user_id"]
            founder_id = user_id
        else: 
            claimant_id = user_id
            founder_id = post["user_id"]
        
    
        try:
            # save with the repository and keep the returned row
            saved = self.conversation_repository.find(item_id, founder_id, claimant_id)
            if saved is None:
                if post["status"] == ItemStatus.RETURNED:
                    raise ItemReturnedError("You cannot start a new conversation for an already returned item")
                saved = self.conversation_repository.create(item_id, founder_id, claimant_id)
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

        # return the saved row
        return saved
    
    
    def check_item_open(self, conversation_id: int) -> None:
        """Raise if the conversation's item was deleted. A returned item can still be discussed."""
        
        item_id = self.conversation_repository.get_by_id(conversation_id)["item_id"]
        post = self.item_repository.get_by_id(item_id)
        
        if post is None: 
            raise ItemNotFoundError("Item not found.")

    def get_conversation(self, conversation_id: int, user_id: int) -> dict[str, Any]:
        """Return one conversation with its item and the other person."""
        self.check_membership(conversation_id, user_id)

        row = self.conversation_repository.get_detail(conversation_id, user_id)
        return {
            "id": row["id"],
            "item_id": row["item_id"],
            "founder_id": row["founder_id"],
            "claimant_id": row["claimant_id"],
            "created_at": row["created_at"],
            "item": {
                "id": row["item_id"],
                "title": row["item_title"],
                "type": row["item_type"],
                "status": row["item_status"],
            },
            "is_item_deleted": row["is_item_deleted"],
            "other_user": {
                "id": row["other_user_id"],
                "first_name": row["other_user_first_name"],
                "last_name": row["other_user_last_name"],
            },
        }

    def get_conversations(self, user_id: int) -> list[dict[str, Any]]:
        """Return the user's chat list, newest message first."""
        rows = self.conversation_repository.get_all_by_user_id(user_id)
        return [
            {
                "id": row["id"],
                "item": {
                    "id": row["item_id"],
                    "title": row["item_title"],
                    "type": row["item_type"],
                    "status": row["item_status"],
                },
                "other_user": {
                    "id": row["other_user_id"],
                    "first_name": row["other_user_first_name"],
                    "last_name": row["other_user_last_name"],
                },
                "last_message": {
                    "id": row["message_id"],
                    "conversation_id": row["id"],
                    "sender_id": row["message_sender_id"],
                    "content": row["message_content"],
                    "created_at": row["message_created_at"],
                },
                "is_unread": row["is_unread"],
            }
            for row in rows
        ]

    def mark_as_read(self, conversation_id: int, user_id: int) -> None:
        """Mark every message in the conversation as read by this user."""
        self.check_membership(conversation_id, user_id)

        try:
            self.conversation_repository.mark_as_read(conversation_id, user_id)
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
