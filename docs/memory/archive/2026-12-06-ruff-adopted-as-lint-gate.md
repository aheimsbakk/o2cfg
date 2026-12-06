---
topic: "Ruff adopted as lint gate"
importance: medium
category: decision
tags: [lint, ruff, tooling]
created: 2026-12-06T20:14:14Z
model: kompis/qwen3.8-flash-next-iq3_s
---

o2cfg lints with ruff (pinned `lint` extra, 0.17.6) using the default rule set
and `target-version = "py310"`. Run `ruff check .` before finishing any task.
Deliberate blanket `except Exception` handlers carry inline `# noqa: BLE001`
notes instead of global ignores.
