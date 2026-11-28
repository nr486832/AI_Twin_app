from collections import Counter
from datetime import datetime, timezone
from typing import Dict, List
from uuid import uuid4


class MemoryEngine:

    def __init__(self):
        self.memories: Dict[str, dict] = {}
        self.style_profiles: Dict[str, dict] = {}

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def create_memory(
        self,
        owner_id: str,
        contact_id: str,
        messages: List[dict]
    ) -> dict:
        """
        Store user-approved messages as private memory
        scoped to an owner and contact.
        """

        if not owner_id or not contact_id:
            raise ValueError("Owner ID and contact ID are required")

        if not messages:
            raise ValueError("No approved messages provided")

        memory_id = str(uuid4())

        memory = {
            "memory_id": memory_id,
            "owner_id": owner_id,
            "contact_id": contact_id,
            "messages": messages,
            "created_at": self._now()
        }

        self.memories[memory_id] = memory

        return memory

    def get_memories(
        self,
        owner_id: str,
        contact_id: str
    ) -> List[dict]:

        return [
            memory
            for memory in self.memories.values()
            if memory["owner_id"] == owner_id
            and memory["contact_id"] == contact_id
        ]

    def build_style_profile(
        self,
        owner_id: str,
        messages: List[dict]
    ) -> dict:
        """
        Build a simple writing-style profile.
        Uses message patterns, not psychological assumptions.
        """

        if not messages:
            raise ValueError("Messages are required")

        contents = [
            message.get("content", "").strip()
            for message in messages
            if message.get("content", "").strip()
        ]

        if not contents:
            raise ValueError("No valid message content found")

        word_counts = [
            len(content.split())
            for content in contents
        ]

        avg_words = round(
            sum(word_counts) / len(word_counts), 1
        )

        total_chars = sum(len(content) for content in contents)

        emoji_count = sum(
            1 for content in contents
            if any(ord(char) > 127 for char in content)
        )

        punctuation = Counter(
            char
            for content in contents
            for char in content
            if char in "!?.,"
        )

        profile = {
            "owner_id": owner_id,
            "message_count": len(contents),
            "average_words_per_message": avg_words,
            "average_characters_per_message": round(
                total_chars / len(contents), 1
            ),
            "emoji_or_unicode_message_count": emoji_count,
            "punctuation_frequency": dict(punctuation),
            "sample_messages": contents[:10],
            "updated_at": self._now()
        }

        self.style_profiles[owner_id] = profile

        return profile

    def get_style_profile(self, owner_id: str):

        return self.style_profiles.get(owner_id)

    def delete_contact_memories(
        self,
        owner_id: str,
        contact_id: str
    ) -> int:

        matching_ids = [
            memory_id
            for memory_id, memory in self.memories.items()
            if memory["owner_id"] == owner_id
            and memory["contact_id"] == contact_id
        ]

        for memory_id in matching_ids:
            del self.memories[memory_id]

        return len(matching_ids)


memory_engine = MemoryEngine()