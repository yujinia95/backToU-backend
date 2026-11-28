from datetime import datetime
from pydantic import BaseModel
    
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

class MessageResponse(BaseModel):
    """A saved chat message, as sent to clients."""
    id: int
    conversation_id: int
    sender_id: int
    content: str
    created_at: datetime
