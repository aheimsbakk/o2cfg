---
topic: "opencode deprecated provider key needs variants as an object"
importance: high
category: warning
tags: [opencode, schema, variants, provider, config]
created: 2026-12-06T10:16:31Z
model: deepseek/deepseek-v4.1-flash
---

o2cfg emits the deprecated top-level `provider` key. Its model `variants`
field MUST be an object keyed by variant id with settings inline
(`{"high": {"reasoningEffort": "high"}}`). The current array form
(`[{"id": "high", "settings": {...}}]`, documented under the newer
`providers` key) fails schema validation and makes opencode drop the whole
provider, producing an empty `providers` map. Verify generation against
`https://opencode.ai/config.json` and `opencode debug config` in a scratch
project. Migrating o2cfg to the `providers` (plural, `package`/`settings`,
`capabilities`) shape would remove this quirk but also requires rewriting the
vision stanza.
