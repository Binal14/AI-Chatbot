# AI Chatbot Starter

Dependency-free Python backend with a static chatbot frontend. The AI call is intentionally left as a placeholder so you can connect any provider you prefer.

## Run

```bash
python3 main.py
```

Open `http://127.0.0.1:8000`.

## Add your AI implementation

Edit `generate_ai_reply()` in `main.py`.

The frontend sends:

```json
{
  "messages": [
    { "role": "assistant", "content": "Hello." },
    { "role": "user", "content": "Your message" }
  ]
}
```

The backend returns:

```json
{
  "message": {
    "role": "assistant",
    "content": "Your AI response"
  }
}
```
