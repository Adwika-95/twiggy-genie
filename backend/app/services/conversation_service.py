
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import ChatMessage, Conversation


def create_conversation(
    db: Session,
    user_id: int,
    first_message: str,
) -> Conversation:
    conversation = Conversation(
        user_id=user_id,
        title=first_message.strip()[:60],
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


def get_user_conversation(
    db: Session,
    conversation_id: int,
    user_id: int,
) -> Conversation | None:
    return (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
        .first()
    )


def get_conversation_history(
    db: Session,
    conversation_id: int,
    limit: int = 20,
) -> list[dict[str, str]]:
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
        .limit(limit)
        .all()
    )

    messages.reverse()

    return [
        {"role": message.role, "content": message.content}
        for message in messages
    ]


def save_conversation_messages(
    db: Session,
    conversation: Conversation,
    user_message: str,
    assistant_message: str,
) -> None:
    db.add_all(
        [
            ChatMessage(
                conversation_id=conversation.id,
                role="user",
                content=user_message,
            ),
            ChatMessage(
                conversation_id=conversation.id,
                role="assistant",
                content=assistant_message,
            ),
        ]
    )

    conversation.updated_at = datetime.now(timezone.utc)

    db.commit()
