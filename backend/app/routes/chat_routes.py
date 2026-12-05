
from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId

from app.database.connection import db
from app.dependencies import get_current_user

router = APIRouter(
    prefix="/chat-history",
    tags=["Chat History"]
)


# Get all logged-in student's chat history
@router.get("/")
def get_chat_history(
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    chats = list(
        db.chat_history.find(
            {"user_id": user_id}
        ).sort("created_at", -1)
    )

    history = []

    for chat in chats:
        history.append({
            "chat_id": str(chat["_id"]),
            "conversation_id": chat.get("conversation_id"),
            "question": chat.get("question"),
            "answer": chat.get("answer"),
            "class_id": chat.get("class_id"),
            "subject": chat.get("subject"),
            "language": chat.get("language"),
            "created_at": (
                chat["created_at"].isoformat()
                if chat.get("created_at")
                else None
            )
        })

    return {
        "message": "Chat history loaded successfully",
        "total_chats": len(history),
        "history": history
    }


# Get one particular chat message
@router.get("/{chat_id}")
def get_single_chat(
    chat_id: str,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(chat_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid chat ID"
        )

    chat = db.chat_history.find_one({
        "_id": ObjectId(chat_id),
        "user_id": str(current_user["_id"])
    })

    if not chat:
        raise HTTPException(
            status_code=404,
            detail="Chat not found"
        )

    return {
        "chat_id": str(chat["_id"]),
        "conversation_id": chat.get("conversation_id"),
        "question": chat.get("question"),
        "answer": chat.get("answer"),
        "class_id": chat.get("class_id"),
        "subject": chat.get("subject"),
        "language": chat.get("language"),
        "created_at": (
            chat["created_at"].isoformat()
            if chat.get("created_at")
            else None
        )
    }


# Delete one particular chat message
@router.delete("/{chat_id}")
def delete_chat(
    chat_id: str,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(chat_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid chat ID"
        )

    result = db.chat_history.delete_one({
        "_id": ObjectId(chat_id),
        "user_id": str(current_user["_id"])
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Chat not found"
        )

    return {
        "message": "Chat deleted successfully"
    }


# Get one complete conversation
@router.get("/conversation/{conversation_id}")
def get_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    chats = list(
        db.chat_history.find({
            "conversation_id": conversation_id,
            "user_id": str(current_user["_id"])
        }).sort("created_at", 1)
    )

    if not chats:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    messages = []

    for chat in chats:
        messages.append({
            "chat_id": str(chat["_id"]),
            "question": chat.get("question"),
            "answer": chat.get("answer"),
            "created_at": (
                chat["created_at"].isoformat()
                if chat.get("created_at")
                else None
            )
        })

    return {
        "conversation_id": conversation_id,
        "total_messages": len(messages),
        "messages": messages
    }


# Delete an entire conversation
@router.delete("/conversation/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    result = db.chat_history.delete_many({
        "conversation_id": conversation_id,
        "user_id": str(current_user["_id"])
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Conversation deleted successfully",
        "deleted_messages": result.deleted_count
    }
