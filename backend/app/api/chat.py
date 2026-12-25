
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.agent.genie import run_genie
from app.core.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.conversation_service import (
    create_conversation,
    get_user_conversation,
    get_conversation_history,
    save_conversation_messages,
)

router = APIRouter(prefix="/chat", tags=["Chat"])
bearer_scheme = HTTPBearer()


@router.post("", response_model=ChatResponse)
async def chat_with_genie(
    payload: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        # Create a new conversation or retrieve an existing one.
        if payload.conversation_id is None:
            conversation = create_conversation(
                db=db,
                user_id=current_user.id,
                first_message=payload.message,
            )
        else:
            conversation = get_user_conversation(
                db=db,
                conversation_id=payload.conversation_id,
                user_id=current_user.id,
            )

            if conversation is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found.",
                )

        # Retrieve previous messages for Gemini.
        history = get_conversation_history(
            db=db,
            conversation_id=conversation.id,
            limit=20,
        )

        # Generate a response using conversation context.
        answer = await run_genie(
            message=payload.message,
            access_token=credentials.credentials,
            history=history,
        )

        # Persist both sides of the conversation.
        save_conversation_messages(
            db=db,
            conversation=conversation,
            user_message=payload.message,
            assistant_message=answer,
        )

        return ChatResponse(
            conversation_id=conversation.id,
            response=answer,
        )

    except HTTPException:
        raise

    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Genie is temporarily unable to process your request.",
        ) from exc
