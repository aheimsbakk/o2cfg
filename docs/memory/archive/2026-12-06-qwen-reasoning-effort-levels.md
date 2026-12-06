---
topic: "Qwen reasoning effort levels and o2cfg custom ladders"
importance: medium
category: fact
tags: [qwen, reasoning-effort, variants, models, o2cfg]
created: 2026-12-06T18:54:59Z
model: qwen4-35b-a3b-ud-q6_k_xl
---

Qwen3.8-Flash-Next supports `reasoning_effort` levels `low`, `medium`, `xhigh`
(default `xhigh`); Qwen4-35B-A3B supports `off`, `low`, `high`, `xhigh`
(default `high`). o2cfg's `-r/--reasoning-effort` flag emits the fixed
superset ladder none/low/medium/high/xhigh; the repeatable `-e/--effort-levels`
flag (`GLOB:LEVELS`, first match wins) overrides the ladder per model group.
Parsing, validation, and resolution live in `o2cfg/effort.py`.
