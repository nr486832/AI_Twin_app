
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import uuid4


class Repository:

    def __init__(self):
        self.conversations: Dict[str, dict] = {}
        self.messages: Dict[str, List[dict]] = {}

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def create_conversation(
        self,
        contact_name: str,
        contact_id: Optional[str] = None
    ) -> dict:

        conversation_id = str(uuid4())

        conversation = {
            "conversation_id": conversation_id,
            "contact_name": contact_name,
            "contact_id": contact_id,
            "created_at": self._now()
        }

        self.conversations[conversation_id] = conversation
        self.messages[conversation_id] = []

        return conversation

    def get_conversation(
        self,
        conversation_id: str
    ) -> Optional[dict]:

        return self.conversations.get(conversation_id)

    def list_conversations(self) -> List[dict]:

        return list(self.conversations.values())

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ) -> dict:

        if conversation_id not in self.conversations:
            raise ValueError("Conversation not found")

        message = {
            "message_id": str(uuid4()),
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "created_at": self._now()
        }

        self.messages[conversation_id].append(message)

        return message

    def get_messages(
        self,
        conversation_id: str
    ) -> List[dict]:

        if conversation_id not in self.conversations:
            raise ValueError("Conversation not found")

        return self.messages[conversation_id]

    def delete_conversation(
        self,
        conversation_id: str
    ) -> bool:

        if conversation_id not in self.conversations:
            return False

        del self.conversations[conversation_id]
        del self.messages[conversation_id]

        return True


repository = Repository()