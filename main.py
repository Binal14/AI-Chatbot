from __future__ import annotations

import json
import mimetypes
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from google import genai

client = genai.Client()


ROOT = Path(__file__).resolve().parent
PUBLIC_DIR = ROOT / "public"
HOST = "127.0.0.1"
PORT = 8000


@dataclass
class ChatMessage:
    role: str
    content: str


def generate_ai_reply(messages: list[ChatMessage]) -> str:
    """Replace this function with your model/API call."""

    latest_user_message = next(
        (message.content for message in reversed(messages) if message.role == "user"),
        "",
    )
    interaction = client.interactions.create(
        model="gemini-3.5-flash",
        input=latest_user_message
    )
    if not latest_user_message:
        return "Send me a message and I will respond here."

    return (
        f'"{interaction.output_text}"'
    )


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
            reply = generate_ai_reply(messages)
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
