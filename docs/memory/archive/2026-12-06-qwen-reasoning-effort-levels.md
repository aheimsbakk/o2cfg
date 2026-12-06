---
topic: "Qwen reasoning effort levels supported by Qwen3.8-Flash-Next and Qwen4-35B"
importance: medium
category: fact
tags: [qwen, reasoning-effort, variants, models]
created: 2026-12-06T10:06:25Z
model: qwen3.8-flash-next-unsloth-ud-iq4_xs
---

Qwen3.8-Flash-Next supports `reasoning_effort` levels `low`, `medium`, `xhigh`
(default `xhigh`); Qwen4-35B-A3B supports `off`, `low`, `high`, `xhigh`
(default `high`, `enable_thinking=false` equals `off`). o2cfg's
`--reasoning-effort` flag deliberately emits the fixed superset ladder
none/low/medium/high/xhigh as opencode variants and relies on the serving
backend to clamp or reject levels a model lacks. If per-model ladders are ever
requested, map model glob to level list in `o2cfg/mapper.py`.
