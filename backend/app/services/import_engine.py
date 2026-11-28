import re
from datetime import datetime
from typing import Dict, List
from uuid import uuid4


class ImportEngine:

    def __init__(self):
        self.pending_imports: Dict[str, dict] = {}

    def parse_whatsapp_txt(self, text: str) -> List[dict]:
        """
        Parse common WhatsApp TXT export formats.

        Example:
        10/11/26, 9:30 PM - Narendra: Hello
        """

        messages = []

        pattern = re.compile(
            r"^(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}),\s*"
            r"(\d{1,2}:\d{2}(?:\s*[APap][Mm])?)\s*-\s*"
            r"([^:]+):\s*(.*)$"
        )

        current_message = None

        for line in text.splitlines():

            match = pattern.match(line)

            if match:
                if current_message:
                    messages.append(current_message)

                date_text, time_text, sender, content = match.groups()

                current_message = {
                    "date": date_text,
                    "time": time_text,
                    "sender": sender.strip(),
                    "content": content.strip()
                }

            elif current_message:
                current_message["content"] += "\n" + line

        if current_message:
            messages.append(current_message)

        return messages

    def preview(self, text: str) -> dict:

        if not text or not text.strip():
            raise ValueError("Chat file is empty")

        messages = self.parse_whatsapp_txt(text)

        if not messages:
            raise ValueError(
                "No messages found. Check the WhatsApp TXT format."
            )

        import_id = str(uuid4())

        preview = {
            "import_id": import_id,
            "total_messages": len(messages),
            "senders": sorted({
                message["sender"] for message in messages
            }),
            "messages": messages
        }

        self.pending_imports[import_id] = {
            "messages": messages,
            "approved": False
        }

        return preview

    def get_pending_messages(self, import_id: str) -> List[dict]:

        pending = self.pending_imports.get(import_id)

        if not pending:
            raise ValueError("Import not found")

        return pending["messages"]

    def approve(
        self,
        import_id: str,
        selected_sender: str
    ) -> List[dict]:

        pending = self.pending_imports.get(import_id)

        if not pending:
            raise ValueError("Import not found")

        messages = pending["messages"]

        available_senders = {
            message["sender"] for message in messages
        }

        if selected_sender not in available_senders:
            raise ValueError("Selected sender not found in import")

        approved_messages = [
            message for message in messages
            if message["sender"] == selected_sender
        ]

        if not approved_messages:
            raise ValueError("No messages available for selected sender")

        pending["approved"] = True
        pending["selected_sender"] = selected_sender

        return approved_messages

    def delete_import(self, import_id: str) -> bool:

        if import_id not in self.pending_imports:
            return False

        del self.pending_imports[import_id]
        return True


import_engine = ImportEngine()