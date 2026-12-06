# CODEBASE: o2cfg

**Language:** Python 3.10+
**Project Name:** o2cfg
**Virtual Environment Tool:** uv
**Test Framework:** pytest

---

## Directory Structure

```
o2cfg/
├── .gitignore
├── AGENTS.md               # master agent rules: workflow order, commits, sync protocol
├── BLUEPRINT.md            # language-agnostic architecture specification
├── CHANGELOG.md            # release history; format enforced by the validate script below
├── CODEBASE.md             # this file — blueprint component to physical file mapping
├── CONTRIBUTING.md         # dev setup, tests, coverage, scripts, commit workflow
├── README.md               # usage, install, quick start
├── opencode.json           # OpenCode tooling settings for this repository
├── pyproject.toml          # project metadata, pinned test deps, pytest/coverage config (uv-compatible)
├── docs/
│   └── memory/
│       ├── INDEX.md        # cross-session memory index table
│       └── archive/        # dated memory entries, referenced from the index
├── o2cfg/                  # source package
│   ├── __init__.py         # package marker, version string
│   ├── __main__.py         # entry point: argparse dispatch, discovery pipeline
│   ├── cli.py              # argparse setup, argument definitions, verbosity resolution
│   ├── config.py           # Config Resolver — merges CLI args + env vars, provides resolved settings object
│   ├── effort.py           # Effort Specs — parse/validate --effort-levels GLOB:LEVELS overrides, resolve ladders, audit unused specs
│   ├── client.py           # OpenAI Client — HTTP GET /v1/models, timeout, auth header, error handling
│   ├── filter.py           # Model Filter — apply denylist first, then allowlist; no-op when both absent/empty
│   ├── mapper.py           # Model Mapper — transform API model objects to opencode schema + auto-discovery fallbacks
│   ├── output.py           # Output Writer — build config documents and write to stdout or file atomically
│   └── provider_name.py    # Provider Name — derive display name from base URL hostname
├── references/
│   └── README.md           # upstream spec links and one example output document
├── tests/                  # test suite
│   ├── __init__.py
│   ├── conftest.py         # shared fixtures — mocked HTTP responses, sample model payloads
│   ├── cli_test.py         # CLI argument parsing: help, version, all flags, missing-required validation
│   ├── config_test.py      # Config Resolver — env var merging, provider name resolution fallback chain, output null default
│   ├── effort_test.py      # Effort Specs — GLOB:LEVELS parsing, validation, ladder resolution, unused-spec warnings
│   ├── client_test.py      # OpenAI Client — timeout, auth header injection, HTTP error codes, malformed JSON
│   ├── filter_test.py      # Model Filter — denylist removes entries, allowlist narrows to subset, both combined, empty/no-op cases
│   ├── mapper_test.py      # Model Mapper — id/name mapping, context/output extracted or null + override path
│   ├── main_config_doc_test.py  # Integration: build_config_document tests
│   ├── main_output_test.py    # Integration: write_output stdout and file tests
│   ├── main_run_basic_test.py # Integration: basic run with mocked discovery
│   ├── main_run_errors_test.py # Integration: error handling and discovery failure tests
│   └── main_run_test.py       # Integration: run overrides and custom provider tests
└── scripts/
    ├── bump-version.sh          # bump version in pyproject.toml and the package init in lockstep
    ├── validate-changelog.sh    # enforce the CHANGELOG.md entry template
    └── verify_codebase_sync.sh  # sync verification for CODEBASE.md physical paths
```

---

## Physical File Mapping (Blueprint → CODEBASE)

| Blueprint Component       | Source File            | Tests                     | Notes                                    |
|---------------------------|------------------------|---------------------------|------------------------------------------|
| CLI Layer                 | `o2cfg/__main__.py`, `o2cfg/cli.py`          | `tests/cli_test.py`    | Single invocation; argparse-driven       |
| Config Resolver           | `o2cfg/config.py`      | `tests/config_test.py`   | Provider name fallback, optional args    |
| Effort Level Overrides    | `o2cfg/effort.py`      | `tests/effort_test.py`   | Parse/validate `-e` specs, first-match ladder resolution, unused-spec warnings |
| Provider Name Derivation  | `o2cfg/provider_name.py` | `tests/config_test.py`  | URL hostname to display name conversion  |
| OpenAI Client             | `o2cfg/client.py`       | `tests/client_test.py`  | Timeout, Bearer auth, error boundaries   |
| Model Filter              | `o2cfg/filter.py`       | `tests/filter_test.py`  | Denylist first, then allowlist           |
| Model Mapper              | `o2cfg/mapper.py`       | `tests/mapper_test.py`  | Schema transformation, auto-discovery, vision + reasoning-effort variant stanzas |
| Output Writer (stdout/file) | `o2cfg/output.py`        | `tests/main_output_test.py` | stdout by default; atomic file write with `--output` |
| Config Document Builder   | `o2cfg/output.py`        | `tests/main_config_doc_test.py` | Build opencode JSON structure |
| Integration (run pipeline) | `o2cfg/__main__.py`   | `tests/main_run_basic_test.py`, `tests/main_run_errors_test.py`, `tests/main_run_test.py` | Full CLI run with mocked discovery       |
| Upstream Reference Data   | `references/README.md` | —                         | OpenAI and opencode spec links, sample document |
| Version Bumping Tooling   | `scripts/bump-version.sh` | —                       | Keeps `pyproject.toml` and `o2cfg/__init__.py` versions equal |
| Changelog Template Gate   | `scripts/validate-changelog.sh` | —                  | Validates the `CHANGELOG.md` entry format |
| Codebase Sync Gate        | `scripts/verify_codebase_sync.sh` | —               | Validates every physical path in this file |

---

## Language Rationale

- **Stdlib-only runtime.** HTTP uses `urllib.request` with an explicit per-request
  timeout instead of a third-party client, keeping installs dependency-free.
- **Module naming deviates from the repo kebab-case default.** Python import
  statements require valid identifiers, so importable modules use PEP 8
  snake_case (for example, `provider_name.py`). A hyphen would make the module
  unimportable. Test files use the `_test.py` suffix, matching pytest's default
  collection patterns.
- **Dual entry points.** The console script `o2cfg` maps to `o2cfg.__main__:main`,
  so the installed command and `python -m o2cfg` run the same pipeline.
- **Atomic writes use stdlib primitives.** `tempfile.mkstemp` in the destination
  directory plus `os.replace` gives an atomic same-filesystem rename.

---

## Dependency Manager

### Virtual Environment Setup

```bash
# Create venv and install the pinned test dependencies
uv venv

# Activate (platform-specific)
source .venv/bin/activate        # Linux / macOS
.venv\Scripts\activate           # Windows

# Install the project with its test and lint extras
uv pip install -e ".[test,lint]"

# Run tests
pytest
```

Test dependency versions are pinned in `pyproject.toml` for reproducible
installs. `uv.lock` is intentionally not committed (see `.gitignore`); the
pins provide reproducibility instead.

### pyproject.toml

Metadata, package layout, and test/coverage configuration (uv-compatible):

```toml
[project]
name = "o2cfg"
version = "0.6.1"
description = "Auto-discover OpenAI-compatible models and generate opencode.json provider configs."
requires-python = ">=3.10"
dependencies = []        # stdlib only — no external runtime deps

[project.optional-dependencies]
test = ["pytest==9.2.0", "pytest-cov==7.1.0", "coverage==7.17.5"]
lint = ["ruff==0.17.6"]

[project.scripts]
o2cfg = "o2cfg.__main__:main"

[tool.setuptools.packages.find]
include = ["o2cfg*"]

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.ruff]
target-version = "py310"

[tool.coverage.run]
source = ["o2cfg"]
omit = ["tests/*"]

[tool.coverage.report]
show_missing = true
fail_under = 80
```

The version here mirrors `pyproject.toml` and `o2cfg/__init__.py`; update it
with `scripts/bump-version.sh`.

---

## Python Standard Library Usage

All runtime dependencies are stdlib only. No external packages are needed for the application to function.

| Area                    | Stdlib Modules Used                              |
|-------------------------|--------------------------------------------------|
| HTTP Requests           | `urllib.request`, `urllib.error`, `urllib.parse` |
| JSON Serialization      | `json`                                          |
| CLI / Arguments         | `argparse`, `sys`                               |
| Logging                 | `logging`                                       |
| File I/O (atomic write) | `os`, `tempfile`                                |
| Glob Pattern Matching   | `fnmatch`                                       |
| Type Hints              | `typing` module, `__version__` (manual)         |

---

## Test System

### Framework: pytest

- Tests live in `tests/` parallel to the source package.
- Fixtures defined in `tests/conftest.py` provide sample OpenAI `/v1/models` responses and mock clients via `unittest.mock.patch`.
- No external mocking libraries — use `unittest.mock` (stdlib).

### Test Categories

| File           | What is tested                                          | How                                      |
|----------------|---------------------------------------------------------|------------------------------------------|
| `cli_test.py`  | Argument parsing, help/version output, required flags   | Subprocess invocation or direct argument parsing; verify exit codes via argparse. |
| `config_test.py`              | Settings merging, provider name fallback chain          | Call resolver with different flag/env combos; assert resolved values. |
| `effort_test.py`              | Effort spec parsing, validation, ladder resolution, unused-spec audit | Feed raw `GLOB:LEVELS` strings; assert parsed specs, ValueErrors, and caplog warnings. |
| `client_test.py`               | HTTP requests to `/v1/models`, error handling           | Patch `urllib.request.urlopen`; verify request URL, headers, timeout value, and exception raising on non-200. |
| `filter_test.py`             | Denylist removals, allowlist subsetting, glob patterns, edge cases   | Feed raw model lists into filter function; assert output length and membership. Uses ``fnmatch`` glob syntax (``*``, ``?``, ``[seq]``). |
| `mapper_test.py`             | Model object transformation, limit extraction/fallback | Map sample API responses; verify output keys, null handling, CLI override paths. |

### Test Execution Patterns

```bash
# Run all tests
pytest

# Verbose mode
pytest -v

# Single file only
pytest tests/filter_test.py -v

# Coverage summary; the run fails below the 80% gate configured in pyproject.toml
pytest --cov

# Lint gate (ruff, config in [tool.ruff])
ruff check .
```
