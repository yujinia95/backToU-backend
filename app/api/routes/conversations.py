from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from psycopg import Connection

from app.core.database import get_db
from app.api.dependencies import get_current_user

from app.schemas.conversation import ConversationRequest, ConversationResponse
from app.schemas.message import MessageResponse
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.exceptions.conversation import CannotContactOwnItemError, ConversationNotFoundError, NotConversationMemberError, ItemReturnedError
from app.exceptions.item import ItemNotFoundError

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])

@router.post("", status_code=status.HTTP_200_OK)
def create_conversation(
    data: ConversationRequest,
    conn: Annotated[Connection, Depends(get_db)],
    current_user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> ConversationResponse:
    """
    Handles conversation creation request 
    """
    service = ConversationService(conn)
    try:
        saved = service.create_conversation(data.item_id, current_user["id"])
    except ItemNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error
    except CannotContactOwnItemError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error
    except ItemReturnedError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error        
        
    return ConversationResponse(**saved)

@router.get("/{conversation_id}/messages", status_code=status.HTTP_200_OK)
def message_history(
    conversation_id: int,
    conn: Annotated[Connection, Depends(get_db)],
    current_user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> list[MessageResponse]:
    """
    Return the messages of a conversation, oldest first. Only its founder and claimant can read them.
    """
    
    conversation_service = ConversationService(conn)
    try: 
        conversation_service.check_membership(conversation_id, current_user["id"])
    except ConversationNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error 
    except NotConversationMemberError as error:
        raise HTTPException(
            status_code=403,
            detail=str(error),
        ) from error 
        
    message_service = MessageService(conn)
    messages = message_service.get_messages(conversation_id)
    
    return [MessageResponse(**message) for message in messages]

@router.get("/{conversation_id}", status_code=status.HTTP_200_OK)
def get_conversation(
    conversation_id: int,
    conn: Annotated[Connection, Depends(get_db)],
    current_user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> ConversationResponse:
    """Return one conversation. Only its founder and claimant can see it."""
    try:
        conversation = ConversationService(conn).check_membership(conversation_id, current_user["id"])
    except ConversationNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except NotConversationMemberError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error

    return ConversationResponse(**conversation)
