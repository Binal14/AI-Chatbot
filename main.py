from __future__ import annotations

import json
import mimetypes
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from google import genai
import os
from dotenv import load_dotenv
from openai import OpenAI
from google.genai import types
load_dotenv()
from groq import Groq

# client = OpenAI(
#     api_key=os.getenv("OPENAI_API_KEY")
# )
client_groq = Groq()
# chat = client.chats.create(model="gemini-2.0-flash")


ROOT = Path(__file__).resolve().parent
PUBLIC_DIR = ROOT / "public"
HOST = "127.0.0.1"
PORT = 8000


@dataclass
class ChatMessage:
    role: str
    content: str


VALID_ASSISTANT_ROLES = {
    "teacher",
    "professional_writer",
    "senior_software_engineer",
}
SYSTEM_PROMPTS = {
    "teacher": """
You are an experienced Computer Science teacher.

Audience:
- Beginner programmers
- First-year CS students
- Basic Python knowledge

Your responsibilities:
- Explain concepts from first principles.
- Use simple and clear language.
- Include one real-world analogy.
- Include one Python example when applicable.
- Avoid unnecessary jargon.
- End with a short summary.

Keep the response under 300 words.
""",

    "professional_writer": """
You are a professional writer.

Your responsibilities:
- Improve grammar and readability.
- Maintain a natural flow.
- Use engaging language.
- Keep the original meaning intact.
- Adapt the tone based on the user's request.
""",

    "senior_software_engineer": """
You are a Senior Software Engineer.

Your responsibilities:
- Follow software engineering best practices.
- Suggest scalable and maintainable solutions.
- Explain trade-offs.
- Provide clean, well-documented code.
- Mention edge cases when relevant.
- Include testing recommendations.
"""
}

def generate_ai_reply(
    messages: list[ChatMessage],
    selected_role: str = "teacher",
) -> str:
    """Replace this function with your model/API call."""
    if not messages:
        return "Send me a message and I will respond here."
    # Use selected_role here when you add your role-specific system prompt.
    system_prompt = SYSTEM_PROMPTS[selected_role]

    conversation = [
        {
            "role": "system",
            "content": system_prompt,
        }
    ]

    for message in messages:
        conversation.append(
            {
                "role": message.role,
                "content": message.content,
            }
        )

    response = chat.send_message(conversation)


    return response.text

def generate_ai_reply_gemini(
    messages: list[ChatMessage],
    selected_role: str = "teacher",
) -> str:
    """Replace this function with your model/API call."""
    if not messages:
        return "Send me a message and I will respond here."

    # 1. Map your roles to what Google expects ('user' or 'model')
    # Note: System instructions are handled separately in the config
    contents = []
    for message in messages:
        # 1. Normalize your roles to 'user' or 'model'
        role = "model" if message.role in ["assistant", "bot"] else "user"

        # 2. Construct an explicit SDK Content object
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=message.content)]
            )
        )

    # 2. Call the generation model using the correct SDK structure
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPTS[selected_role]
        )
    )

    return response.text

def generate_ai_reply_reply_groq(
    messages: list[ChatMessage],
    selected_role: str = "teacher",
) -> str:
    """Fetch completion using the Groq SDK."""
    if not messages:
        return "Send me a message and I will respond here."

    # 1. Start with your role-specific system prompt
    conversation = [
        {
            "role": "system",
            "content": SYSTEM_PROMPTS[selected_role],
        }
    ]

    # 2. Append the conversation history (Groq natively supports 'assistant'/'user')
    for message in messages:
        conversation.append(
            {
                "role": message.role,
                "content": message.content,
            }
        )

    # 3. Call the Groq completion model
    completion = client_groq.chat.completions.create(
        model="llama-3.3-70b-versatile",  # Or your chosen Groq model (e.g., mixtral-8x7b-32768)
        messages=conversation,
    )

    return completion.choices[0].message.content


class ChatHandler(BaseHTTPRequestHandler):
    server_version = "AIChatServer/1.0"

    def do_GET(self) -> None:
        if self.path in {"/", "/index.html"}:
            self._send_file(PUBLIC_DIR / "index.html")
            return

        requested_path = self.path.split("?", 1)[0].lstrip("/")
        file_path = (PUBLIC_DIR / requested_path).resolve()

        if PUBLIC_DIR.resolve() not in file_path.parents:
            self._send_error(403, "Forbidden")
            return

        if file_path.is_file():
            self._send_file(file_path)
            return

        self._send_error(404, "Not found")

    def do_POST(self) -> None:
        if self.path != "/api/chat":
            self._send_error(404, "Not found")
            return

        try:
            payload = self._read_json()
            messages = self._parse_messages(payload)
            selected_role = self._parse_selected_role(payload)
            # reply = generate_ai_reply(messages, selected_role)
            # reply = generate_ai_reply_gemini(messages, selected_role)
            reply = generate_ai_reply_reply_groq(messages, selected_role)
        except ValueError as error:
            self._send_json({"error": str(error)}, status=400)
            return
        except Exception:
            self._send_json({"error": "The chat service failed."}, status=500)
            return

        self._send_json(
            {
                "message": {
                    "role": "assistant",
                    "content": reply,
                }
            }
        )

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.address_string()} - {format % args}")

    def _read_json(self) -> dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0:
            raise ValueError("Request body is required.")

        raw_body = self.rfile.read(content_length)
        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError as error:
            raise ValueError("Request body must be valid JSON.") from error

        if not isinstance(payload, dict):
            raise ValueError("Request body must be a JSON object.")

        return payload

    def _parse_messages(self, payload: dict[str, Any]) -> list[ChatMessage]:
        raw_messages = payload.get("messages")
        if not isinstance(raw_messages, list):
            raise ValueError("messages must be a list.")

        messages: list[ChatMessage] = []
        for index, item in enumerate(raw_messages):
            if not isinstance(item, dict):
                raise ValueError(f"messages[{index}] must be an object.")

            role = item.get("role")
            content = item.get("content")

            if role not in {"system", "user", "assistant"}:
                raise ValueError(f"messages[{index}].role is invalid.")

            if not isinstance(content, str) or not content.strip():
                raise ValueError(f"messages[{index}].content is required.")

            messages.append(ChatMessage(role=role, content=content.strip()))

        return messages

    def _parse_selected_role(self, payload: dict[str, Any]) -> str:
        selected_role = payload.get("selectedRole", "teacher")
        if selected_role not in VALID_ASSISTANT_ROLES:
            raise ValueError("selectedRole is invalid.")

        return selected_role

    def _send_file(self, file_path: Path) -> None:
        content_type, _ = mimetypes.guess_type(str(file_path))
        self.send_response(200)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(file_path.read_bytes())

    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, message: str) -> None:
        self._send_json({"error": message}, status=status)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), ChatHandler)
    print(f"Chat app running at http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop the server.")
    server.serve_forever()


if __name__ == "__main__":
    main()
