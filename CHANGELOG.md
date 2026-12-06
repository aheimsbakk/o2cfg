# Changelog

## [0.6.1] - 2026-12-06

- **why:** Review found three error-handling bugs: a string-form 401 body crashed the client and broke the exit-0 contract, `-vvv` never printed fatal tracebacks, and internal errors were re-wrapped with lost detail
- **model:** kompis/qwen3.8-flash-next-iq3_s
- **tags:** client, error-handling, logging, ruff, tests

### Fixed

- `o2cfg/client.py` parses string-form (`{"error": "text"}`), messageless, and non-JSON HTTP error bodies without raising; a 401 in any shape now exits 0 with an empty models map
- `o2cfg/client.py` passes internal `DiscoveryError`s through unwrapped, reports read timeouts (`TimeoutError`) in the dedicated timeout branch, and rejects non-object JSON responses with a clear message
- `o2cfg/__main__.py` prints the fatal-error stack trace at `-vvv`; the guard now checks the effective log level instead of the module logger's NOTSET level

### Added

- `lint` extra pins `ruff==0.17.6`; `[tool.ruff]` sets `target-version = "py310"`; `ruff check .` passes repo-wide
- 17 regression tests for the fixed paths and remaining error branches (client, output cleanup, write failure, provider-name fallback); coverage rose from 94% to 98% (224 tests)

### Changed

- README documents that only auth failures degrade to exit 0; other discovery failures abort with exit 1 and write no config
- BLUEPRINT §3 drops the never-sent `?timeout=` query parameter; §13 documents that model objects without an `id` are skipped and logged

## [0.6.0] - 2026-12-06

- **why:** Backends implement different reasoning effort levels; the fixed ladder emitted levels some models reject
- **model:** kompis/qwen4-35b-a3b-ud-q6_k_xl
- **tags:** cli, reasoning-effort, variants, qwen

### Added

- `-e/--effort-levels` repeatable flag: per-model-group effort ladders as `GLOB:LEVELS`, first match wins; overrides only — `-r` still enables variants (`o2cfg/cli.py`, `o2cfg/config.py`, `o2cfg/mapper.py`, `o2cfg/__main__.py`)
- `o2cfg/effort.py`: spec parsing and validation (malformed specs exit 2), first-match ladder resolution, warnings for unused specs and unknown levels
- 47 tests for parsing, resolution, mapping, CLI parsing, and end-to-end runs (`tests/effort_test.py`, `tests/config_test.py`, `tests/mapper_test.py`, `tests/cli_test.py`, `tests/main_run_test.py`)
- README section "Custom levels per model" (also corrects a stale "variants array" mention); BLUEPRINT.md contract and CODEBASE.md map updated

## [0.5.2] - 2026-12-06

- **why:** The `--reasoning-effort` help text still said "variants array" after the output moved to an object
- **model:** kompis/qwen3.8-flash-next-unsloth-ud-iq4_xs
- **tags:** cli, help-text, docs

### Fixed

- `o2cfg/cli.py` help for `-r/--reasoning-effort` now says "variants object", matching the emitted config

## [0.5.1] - 2026-12-06

- **why:** opencode dropped the whole provider because the reasoning `variants` field used an array under the deprecated `provider` key
- **model:** kompis/qwen3.8-flash-next-unsloth-ud-iq4_xs
- **tags:** reasoning-effort, variants, schema, fix

### Fixed

- Emit `variants` as an object keyed by level with inline settings in `o2cfg/mapper.py`; the deprecated top-level `provider` schema rejects the array form and drops the provider. Verified against `https://opencode.ai/config.json` and `opencode debug config`.
- Updated reasoning mapper and run tests plus the BLUEPRINT/README examples to the object form

## [0.5.0] - 2026-12-06

- **why:** Let users pick reasoning effort per session in opencode for models like Qwen3.8-Flash-Next and Qwen4-35B
- **model:** kompis/qwen3.8-flash-next-unsloth-ud-iq4_xs
- **tags:** cli, reasoning-effort, variants, qwen

### Added

- `-r/--reasoning-effort` flag: matching model IDs get a `variants` array with `reasoningEffort` levels none through xhigh (`o2cfg/cli.py`, `o2cfg/config.py`, `o2cfg/mapper.py`, `o2cfg/__main__.py`)
- `REASONING_EFFORT_LEVELS` ladder constant; the variants stanza coexists with the vision stanza (`o2cfg/mapper.py`)
- 13 tests for flag parsing, config merging, mapper stanzas, and an end-to-end run (`tests/cli_test.py`, `tests/config_test.py`, `tests/mapper_test.py`, `tests/main_run_test.py`)
- README section "Adding reasoning effort variants"; BLUEPRINT.md contract and CODEBASE.md map updated

## [0.4.5] - 2026-11-27

- **why:** Close the RULES.md audit gaps: unpinned test dependencies, a tracked workflow file, and a stale codebase map
- **model:** kompis/qwen3.8-flash-next-iq3_s
- **tags:** dependencies, docs, sync, hygiene

### Changed

- Pinned the test extra to exact versions: `pytest==9.2.0`, `pytest-cov==7.1.0`, `coverage==7.17.5` (`pyproject.toml`)
- Rewrote `CODEBASE.md`: complete directory tree, mapping rows for the scripts and `references/README.md`, real `pyproject.toml` snippet, new Language Rationale section, corrected stdlib module table
- `CONTRIBUTING.md` now states the test dependencies are pinned and how to bump them
- `todo.txt` is no longer tracked; `todo.txt` and `done.txt` moved to `.gitignore`
- `.opencode/` agent and `opencode.json` settings migrated to the current OpenCode config schema

## [0.4.4] - 2026-10-16

- **why:** Remove dead code, isolate tests from ambient environment variables, and enforce the coverage gate
- **model:** kompis/qwen3.8-flash-next-iq3_s
- **tags:** cleanup, testing, coverage, hardening

### Added

- Autouse `isolate_openai_env` fixture deletes `OPENAI_BASE_URL` and `OPENAI_API_KEY` for every test (`tests/conftest.py`)
- `test_skips_bool_value` regression test for the mapper bool edge (`tests/mapper_test.py`)
- `test_run_with_discovery_failure_exits_1` now asserts no partial config file is left on disk (`tests/main_run_errors_test.py`)

### Changed

- `_extract_limit()` rejects bool values so `true` never becomes a token limit (`o2cfg/mapper.py`)
- `BLUEPRINT.md` sections 1, 10, and 12 now match actual exit codes and output-path checks
- `provider_name.py` docstring documents the IPv6 hostname limitation

### Removed

- Unused `VERBOSITY_MAP` and `get_verbosity_label()` (`o2cfg/cli.py`)
- Unreachable non-200 response branch (`o2cfg/client.py`)
- Duplicate and tautological tests, plus the unused `sample_models_response_with_limits` fixture

## [0.4.3] - 2026-10-16

- **why:** Split README into user documentation and developer documentation per RULES.md rule 28
- **model:** kompis/qwen3.8-flash-next-iq3_s
- **tags:** docs, readme, contributing, sync

### Added

- `CONTRIBUTING.md`: development setup, test and coverage commands, usage for all three `scripts/` tools, commit workflow, and the generation tooling settings note
- Memory entry warning that CODEBASE.md must list explicit file paths, not glob patterns

### Changed

- `README.md` now holds user-facing content only; "Install from source" uses `uv pip install .` and links to `CONTRIBUTING.md`
- `CODEBASE.md` directory tree lists `CONTRIBUTING.md`; the integration test row names the three `main_run_*` test files instead of a glob

### Removed

- "Development" section and the generation-model note from `README.md` (content moved to `CONTRIBUTING.md`)

## [0.4.2] - 2026-10-16

- **why:** Tighten agent governance rules and disable opencode auto-update
- **model:** kompis/qwen3.8-flash-next-iq3_s
- **tags:** governance, rules, tooling, config

### Added

- `RULES.md` rule 8 "Commit Consent": never commit, push, or open PRs without an explicit user request
- `RULES.md` rule 19 "Verification Gate": run lint, typecheck, and tests before completion
- `RULES.md` rule 27 "Intent-Based Commenting" and rule 28 "Documentation Separation" (README vs. CONTRIBUTING)

### Changed

- `RULES.md` rule 9 rewritten as "Layer Boundaries"; rule 15 rewritten as "State Ownership & Concurrency"
- `RULES.md` rule 18 "Test-Driven Fixes" now reads reproduce → regression test → fix, and skips when no test framework exists
- `opencode.json` set `autoupdate` to `false` and added a commented-out Playwright MCP server block

### Removed

- `RULES.md` rule "Protocol Alignment" and the separate "Presentation & Logic Separation" rule (folded into Layer Boundaries)
- "Builder hands off to QA" clause from the wrap-up skill description (`.opencode/skills/wrap-up/SKILL.md`)

## [0.4.1] - 2026-07-26

- **why:** Fix empty-string fallback for --url and --api-key, narrow bare except blocks, and add missing error logging
- **model:** kompis/qwen-3.6-think-coding-mtp
- **tags:** bug-fix, error-handling, cli, validation

### Fixed

- `--url` and `--api-key` now distinguish "flag not passed" from "flag passed empty" via `const=""` (`o2cfg/cli.py`)
- `resolve_settings()` no longer silently overwrites user-provided empty strings with environment variable values (`o2cfg/config.py`)
- Timeout validation moved into `resolve_settings()` for consistent error handling and exit code 2 (`o2cfg/config.py`, `o2cfg/__main__.py`)
- HTTP error body parsing catch block narrowed from `Exception` to `(OSError, UnicodeDecodeError)` (`o2cfg/client.py`)
- Temp file cleanup in `_write_file()` now logs warnings instead of silently swallowing `OSError` (`o2cfg/output.py`)
- Model mapper now logs skipped models instead of silently passing (`o2cfg/mapper.py`)
- `_parse_comma_list()` return type simplified to always return `list[str]` (`o2cfg/config.py`)
- Renamed misleading test `test_run_missing_url_env_var_exits_2` to `test_run_url_flag_works_without_env_var` (`tests/main_run_errors_test.py`)

## [0.4.0] - 2026-07-18

- **why:** Add vision model support so opencode can recognize image-capable models from OpenAI-compatible APIs
- **model:** kompis/qwen-3.6-think-coding-mtp
- **tags:** vision, cli, model-stanza

### Added

- `--vision` / `-i` CLI flag accepts comma-separated glob patterns for vision-enabled models (`o2cfg/cli.py`, `o2cfg/config.py`)
- Vision stanza (`attachment: true`, `modalities: { input: ["text", "image"], output: ["text"] }`) applied to matching models during mapping (`o2cfg/mapper.py`)
- Vision tests across CLI parsing, config resolution, model mapping, and integration (`tests/cli_test.py`, `tests/config_test.py`, `tests/mapper_test.py`)

### Changed

- `BLUEPRINT.md` — added `--vision` argument spec, data flow notes, and output schema examples with vision stanza
- `README.md` — added "Marking models as vision-enabled" section and updated flags table

## [0.3.3] - 2026-07-14

- **why:** Remove unused imports to clean up code and reduce startup overhead
- **model:** kompis/qwen-3.6-think-coding
- **tags:** refactor, linting, cleanup

### Fixed
- Removed unused imports in o2cfg/cli.py and various test files.

## [0.3.2] - 2026-07-14

- **why:** Fix URL normalization with trailing slashes, dead code removal, and CLI flags that accept optional values
- **model:** kompis/qwen-3.6-think-coding-mtp
- **tags:** bug-fix, cli, url-normalization, dead-code

### Fixed

- Trailing slashes on `--url` no longer produce a double `/v1` in the request URL (`o2cfg/config.py`)
- `--url`, `--api-key`, `--output`, `--provider-name`, `--allowlist`, and `--denylist` accept no value and fall back to environment variables (`o2cfg/cli.py`, `o2cfg/config.py`)

### Changed

- Removed dead `mutually_exclusive_group` in the CLI parser (`o2cfg/cli.py`)
- Removed unused default `verbosity=1` in `Settings.__init__`; now defaults to `0` (`o2cfg/config.py`)

### Fixed

- Removed incorrect verbosity claim from 0.1.0 changelog entry (`CHANGELOG.md`)

## [0.3.1] - 2026-07-09

- **why:** Version drift between pyproject.toml and __init__.py; --version flag used a hardcoded constant instead of __version__
- **model:** qwen-3.6-think-coding
- **tags:** version, bump-script, cli

### Fixed

- `--version` flag now reads from `__version__` in `o2cfg/__init__.py` instead of a hardcoded constant (`o2cfg/cli.py`)
- `scripts/bump-version.sh` now updates both `pyproject.toml` and `o2cfg/__init__.py` in lockstep
- `o2cfg/__init__.py` version aligned with `pyproject.toml`

### Changed

- `scripts/bump-version.sh` checks for both `pyproject.toml` and `o2cfg/__init__.py` before running

## [0.3.0] - 2026-07-09

- **why:** Add glob pattern filtering, short CLI flags, comprehensive logging, and fix config edge cases
- **model:** qwen-3.6-think-coding
- **tags:** glob-filtering, cli-flags, logging, config-fixes

### Added

- Glob pattern matching for allowlist and denylist filters (`o2cfg/filter.py`)
- Short flags `-C` and `-O` for context and output model limit overrides (`o2cfg/cli.py`)
- Logging throughout the CLI and config modules (`o2cfg/cli.py`, `o2cfg/config.py`, `o2cfg/__main__.py`)

### Fixed

- `base_url` trailing `/v1/models` handled without double-path duplication (`o2cfg/config.py`)
- `limit` field only included in output when explicitly set (`o2cfg/mapper.py`)
- Typo in model name reference

### Changed

- Large files split into smaller focused modules (`o2cfg/`)

## [0.2.1] - 2026-07-08

- **why:** Verbosity default did not match the blueprint spec; no flags and -vv both produced debug output
- **model:** qwen-3.6-think-coding
- **tags:** verbosity, blueprint-compliance, bug-fix

### Fixed

- Default verbosity now maps to warning (no flags and -v both produce warning); -vv produces info; -vvv produces debug (`o2cfg/cli.py`, `o2cfg/__main__.py`)

## [0.2.0] - 2026-07-08

- **why:** Align output with opencode schema (provider nesting), remove null limit fields, and switch to pretty-printed JSON
- **model:** qwen-3.6-think-coding
- **tags:** output-format, blueprint-compliance

### Fixed

- Provider entry now nested under `"provider"` key to match the opencode JSON schema (`o2cfg/__main__.py`)
- `limit` field omitted from model entries when both context and output are null with no CLI override (`o2cfg/mapper.py`)

### Changed

- JSON output switched from compact format to pretty-printed with indent 2 (`o2cfg/__main__.py`)

## [0.1.0] - 2026-07-08

- **why:** Fix blueprint deviations, implement missing security guards, and add comprehensive test suite
- **model:** qwen-3.6-think-coding
- **tags:** blueprint-compliance, security, tests

### Fixed

- Non-auth API failures (timeout, unreachable, non-200, invalid JSON) now exit with code 1 instead of 0 (`o2cfg/__main__.py`)
- Output JSON now uses compact format with trailing newline (`o2cfg/__main__.py`)

### Added

- URL scheme validation: only `http` and `https` are accepted; other schemes raise `ValueError` (`o2cfg/config.py`)
- Path traversal guard: output paths are resolved via `os.path.realpath` before writing (`o2cfg/__main__.py`)
- Unhandled exception handler: top-level try/except in `run()` logs stack trace at debug level, plain message otherwise (`o2cfg/__main__.py`)
- 126 pytest tests covering CLI parsing, config resolution, HTTP client, model filtering, model mapping, and integration (`tests/`)

### Changed

- `o2cfg/__main__.py` — split `run()` into `run()` (wrapper) and `_run()` (implementation) for exception handling

## [0.0.0] - 2026-07-08

- **why:** Initial project scaffolding with architecture docs and README
- **model:** qwen-3.6-think-general
- **tags:** scaffold, blueprints, readme, documentation

### Added

- `BLUEPRINT.md` — language-agnostic system architecture defining CLI args, model discovery, filtering, and config output for o2cfg
- `CODEBASE.md` — physical file tree mapping blueprint components to Python stdlib sources with pytest test suite
- `README.md` — user documentation with uvx commands, usage examples, configuration options, and output sample formats
- `docs/memory/INDEX.md` + `docs/memory/archive/2026-07-08-openai2opencode-project.md` — project memory index and decision entries

### Changed

- `references/README.md` — updated to include o2cfg configuration details alongside existing spec links
