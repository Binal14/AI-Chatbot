# AI Chatbot Starter

Run the app:

```bash
python3 main.py
```

Open `http://127.0.0.1:8000`.

The frontend sends this shape to `/api/chat`:

```json
{
  "selectedRole": "teacher",
  "messages": [
    { "role": "user", "content": "Your message" }
  ]
}
```

Supported role values:

- `teacher`
- `professional_writer`
- `senior_software_engineer`

Use `selected_role` inside `generate_ai_reply()` in `main.py` when you add your role-specific prompts.
