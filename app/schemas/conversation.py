from datetime import datetime
from pydantic import BaseModel

from app.schemas.item import ItemStatus, ItemType
from app.schemas.message import MessageResponse
    
class ConversationRequest(BaseModel):
    """Request body for starting a conversation about an item."""
    item_id: int
    
class ConversationResponse(BaseModel):
    """A conversation, as sent to clients."""
    id: int  #conversation_id
    item_id: int
    founder_id: int
    claimant_id: int
    created_at: datetime


class ConversationItemResponse(BaseModel):
    """The item a conversation is about."""
    id: int
    title: str
    type: ItemType
    status: ItemStatus


class ConversationUserResponse(BaseModel):
    """The other person in a conversation."""
    id: int
    first_name: str
    last_name: str


class ConversationDetailResponse(ConversationResponse):
    """One conversation, with what the chat page shows even when the item was deleted."""
    item: ConversationItemResponse
    is_item_deleted: bool
    other_user: ConversationUserResponse


class ConversationSummaryResponse(BaseModel):
    """One row of the chat list."""
    id: int  #conversation_id
    item: ConversationItemResponse
    other_user: ConversationUserResponse
    last_message: MessageResponse
    is_unread: bool
