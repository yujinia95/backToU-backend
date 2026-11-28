from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from psycopg import Connection

from app.core.database import get_db
from app.api.dependencies import get_current_user

from app.schemas.conversation import ConversationRequest, ConversationResponse
from app.services.conversation_service import ConversationService
from app.exceptions.conversation import CannotContactOwnItemError
from app.exceptions.item import ItemNotFoundError

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])

@router.post("", status_code=status.HTTP_200_OK)
def create_conversation_endpoint(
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
        
    return ConversationResponse(**saved)
