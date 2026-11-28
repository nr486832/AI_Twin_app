
from typing import List, Optional

from app.services.repository import repository


class ConversationEngine:

    def create_conversation(
        self,
        contact_name: str,
        contact_id: Optional[str] = None
    ) -> dict:

        if not contact_name or not contact_name.strip():
            raise ValueError("Contact name is required")

        return repository.create_conversation(
            contact_name=contact_name.strip(),
            contact_id=contact_id
        )

    def get_conversation(
        self,
        conversation_id: str
    ) -> Optional[dict]:

        return repository.get_conversation(conversation_id)

    def list_conversations(self) -> List[dict]:

        return repository.list_conversations()

    def send_message(
        self,
        conversation_id: str,
        content: str,
        role: str = "user"
    ) -> dict:

        if role not in ("user", "assistant"):
            raise ValueError("Invalid message role")

        if not content or not content.strip():
            raise ValueError("Message content is required")

        return repository.add_message(
            conversation_id=conversation_id,
            role=role,
            content=content.strip()
        )

    def get_history(
        self,
        conversation_id: str
    ) -> List[dict]:

        return repository.get_messages(conversation_id)

    def build_context(
        self,
        conversation_id: str,
        max_messages: int = 20
    ) -> List[dict]:

        history = self.get_history(conversation_id)

        recent_messages = history[-max_messages:]

        return [
            {
                "role": message["role"],
                "content": message["content"]
            }
            for message in recent_messages
        ]

    def delete_conversation(
        self,
        conversation_id: str
    ) -> bool:

        return repository.delete_conversation(conversation_id)


conversation_engine = ConversationEngine()