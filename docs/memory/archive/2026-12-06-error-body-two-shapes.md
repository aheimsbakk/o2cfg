---
topic: "OpenAI-compatible error bodies come in two shapes"
importance: medium
category: warning
tags: [http-errors, openai-compatible, defensive-parsing, client]
created: 2026-12-06T20:14:14Z
model: kompis/qwen3.8-flash-next-iq3_s
---

Servers return error bodies as `{"error": {"message": "..."}}`, as
`{"error": "<text>"}`, and occasionally as non-object JSON. Naive chained
`.get("error", {}).get("message")` raised AttributeError, turning 401s that
must exit 0 with an empty models map into exit-1 crashes (fixed 2026-12-06
in `o2cfg/client.py:_extract_error_message`).
