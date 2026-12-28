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
        """Raise if the conversation's item can no longer be discussed."""
        
        item_id = self.conversation_repository.get_by_id(conversation_id)["item_id"]
        post = self.item_repository.get_by_id(item_id)
        
        if post is None: 
            raise ItemNotFoundError("Item not found.")
        if post["status"] == ItemStatus.RETURNED:
            raise ItemReturnedError("This item is already returned")
        
        
        
