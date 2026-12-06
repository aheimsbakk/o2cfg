# o2cfg

Auto-discover models from OpenAI-compatible API endpoints and generate opencode provider configurations.

## What it does

- Connects to an `/v1/models` endpoint and lists all available models
- Writes a valid `opencode.json` provider block with your connection settings plus discovered models
- Sends output to stdout by default so you can review or pipe it to a file

## Quick start

Run o2cfg directly from the repository with `uvx` — no installation needed:

```bash
uvx --from git+https://github.com/aheimsbakk/o2cfg.git o2cfg --url http://localhost:8080/v1 -o opencode.json
```

This downloads the repo and runs the tool in an isolated environment. The result appears in `opencode.json`.

## Install from source

Clone the repository and install with uv:

```bash
git clone https://github.com/aheimsbakk/o2cfg.git
cd o2cfg
uv venv
source .venv/bin/activate      # Linux / macOS
# .venv\Scripts\activate       # Windows
uv pip install .
```

For the development setup with test dependencies, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Run it

Basic usage — provide your API endpoint URL. The tool prints configuration to stdout. You can save the output to a file using the `--output` flag or shell redirection:

### Generate config to stdout

```bash
o2cfg --url http://localhost:8080/v1
```

Output goes to your terminal. Pipe it to a file to skip the flag:

```bash
o2cfg --url http://localhost:8080/v1 > opencode.json
```

### Generate config to a file directly

```bash
o2cfg --url http://localhost:8080/v1 --api-key my-key -o opencode.json
```

The tool writes the JSON straight to disk.

### Connect to an API that requires authentication

```bash
o2cfg --url https://api.example.com/v1 --api-key sk-prod-abc123
```

Discovery runs regardless. The only difference is that your key gets written into the configuration so opencode can use authenticated API calls later.

### Set environment variables instead of flags

```bash
export OPENAI_BASE_URL=https://api.example.com/v1
o2cfg  # reads URL from env var, writes to stdout
```

You can also set `OPENAI_API_KEY` if you need authentication but prefer not to pass flags.

## Filtering models

Use filters to narrow the discovered model list:

### Only include specific models

```bash
o2cfg --url http://localhost:8080/v1 -a gpt-4o,o1,phi-3
```

Only models with IDs `gpt-4o`, `o1`, or `phi-3` appear in the output.

### Exclude specific models

```bash
o2cfg --url http://localhost:8080/v1 -d text-davinci-001,whisper-1
```

The listed models are removed from the result.

### Combine both

```bash
o2cfg --url http://localhost:8080/v1 -a gpt-4o,o1,gpt-3.5-turbo -d gpt-3.5-turbo
```

First removes anything in the deny list, then keeps only models in the allow list.

## Marking models as vision-enabled

Use the `--vision` flag to mark models as vision-capable. Models whose IDs match any glob pattern in the list receive an `attachment` and `modalities` block in the output:

```bash
o2cfg --url http://localhost:8080/v1 -i "gpt-4o*"
```

This matches `gpt-4o`, `gpt-4o-mini`, and any other model ID starting with `gpt-4o`. The output for those models includes:

```json
{
  "gpt-4o": {
    "name": "gpt-4o",
    "attachment": true,
    "modalities": {
      "input": ["text", "image"],
      "output": ["text"]
    }
  }
}
```

Multiple comma-separated glob patterns work the same way as `--allowlist` and `--denylist`:

```bash
o2cfg --url http://localhost:8080/v1 -i "gpt-4o*,claude-3-opus"
```

Models that do not match any vision pattern are left unchanged.

## Adding reasoning effort variants

Use the `--reasoning-effort` flag to mark reasoning-capable models. Models whose IDs match any glob pattern in the list receive a `variants` object you can select in opencode with `provider/model#<level>`:

```bash
o2cfg --url http://localhost:8080/v1 -r "qwen3.8-*,qwen4-*"
```

The output for matching models includes the full effort ladder, none to xhigh. The `variants` field is an object keyed by level, which is what the top-level `provider` key expects:

```json
{
  "qwen3.8-flash-next": {
    "name": "qwen3.8-flash-next",
    "variants": {
      "none": { "reasoningEffort": "none" },
      "low": { "reasoningEffort": "low" },
      "medium": { "reasoningEffort": "medium" },
      "high": { "reasoningEffort": "high" },
      "xhigh": { "reasoningEffort": "xhigh" }
    }
  }
}
```

Select a level per session or run, for example `local/qwen3.8-flash-next#xhigh`. The serving backend maps `reasoningEffort` to the model's reasoning control and clamps or rejects levels the model does not implement. Known support: Qwen3.8-Flash-Next accepts `low`, `medium`, `xhigh`; Qwen4-35B accepts `off`, `low`, `high`, `xhigh`. Emitting the fixed ladder keeps one flag simple; pick levels your server accepts.

### Custom levels per model

Backends implement different effort levels. Use the repeatable `--effort-levels` flag (`-e`) to give each model group its own ladder instead of the fixed superset. Each occurrence takes one `GLOB:LEVELS` pair, where levels are comma-separated:

```bash
o2cfg --url http://localhost:8000/v1 \
  -r "qwen3.8-flash-next,qwen4-35b-a3b" \
  -e "qwen3.8-*:low,medium,xhigh" \
  -e "qwen4-*:off,low,high,xhigh"
```

`qwen3.8-flash-next` now receives only the levels its backend implements:

```json
{
  "qwen3.8-flash-next": {
    "name": "qwen3.8-flash-next",
    "variants": {
      "low": { "reasoningEffort": "low" },
      "medium": { "reasoningEffort": "medium" },
      "xhigh": { "reasoningEffort": "xhigh" }
    }
  }
}
```

Rules:

- The first `-e` occurrence whose glob matches the model wins; later matches are ignored.
- Models matched by `-r` but no `-e` glob keep the fixed none-to-xhigh ladder.
- `-e` only overrides ladders. A model still needs a `-r` match to receive `variants` at all; a spec that matches no reasoning-enabled model warns on stderr.
- Unknown level names (anything outside `none`, `off`, `minimal`, `low`, `medium`, `high`, `xhigh`) warn but are written as-is — backends differ.
- A malformed value (missing `:`, empty glob, or no levels) exits with code 2.

## Configuration options

All flags are listed below. When a flag has environment variable support, that is the fallback if you omit it on the command line:

| Flag                             | Short  | Required       | Description                                      |
|----------------------------------|--------|----------------|--------------------------------------------------|
| `--url <URL>`                    | `-u`   | Yes*           | API endpoint URL (e.g. `http://localhost:8080/v1`). Appends `/v1/models` automatically. |
| `--api-key <KEY>`                | `-k`   | No             | Bearer token for authenticated endpoints. Discovery runs regardless — if no key is present, o2cfg calls `/v1/models` without an Authorization header. Written to `.options.apiKey` in the output when provided. |
| `--output <PATH>`                | `-o`   | No             | File path to write the result. If omitted, the JSON is sent to stdout so you can view it or pipe it. |
| `--provider-name <NAME>`         | `-n`   | No             | Display name for the provider section. If omitted, o2cfg derives it from the URL hostname. |
| `--provider-provider <PKG>`      | `-p`   | No             | npm package name for the provider adapter. Default: `@ai-sdk/openai-compatible`. |
| `--timeout <SECONDS>`            | `-t`   | No             | Request timeout in seconds (1–300). Defaults to 30. |
| `--model-context-limit <TOKENS>` | `-C`   | No             | Global override for context token limit when the API returns no value. |
| `--model-output-limit <TOKENS>`  | `-O`   | No             | Global override for output token limit when the API returns no value. |
| `--allowlist <MODELS>`           | `-a`   | No             | Comma-separated list of model IDs to keep. Discovered models not in this list are excluded from the result. |
| `--denylist <MODELS>`            | `-d`   | No             | Comma-separated list of model IDs to exclude, even if they were discovered. |
| `--vision <MODELS>`              | `-i`   | No             | Comma-separated glob patterns for vision-enabled models. Matching models receive `attachment: true` and a `modalities` block. |
| `--reasoning-effort <MODELS>`    | `-r`   | No             | Comma-separated glob patterns for reasoning-capable models. Matching models receive a `variants` object with reasoning effort levels none, low, medium, high, xhigh. |
| `--effort-levels <GLOB:LEVELS>`  | `-e`   | No             | Repeatable. Overrides the reasoning effort ladder for models matching the glob, e.g. `-e "qwen4-*:off,low,high,xhigh"`. Applies only to models matched by `--reasoning-effort`. |
| `-v, -vv, -vvv`                  |        | No             | Verbosity: no flag (error), `-v` (warning), `-vv` (info), `-vvv` (debug). Default: error. |
| `-V`                             |        | No             | Print version and exit. |

\* `--url` can be replaced by the `OPENAI_BASE_URL` environment variable.

### Environment variables

You can set these instead of using command-line flags:

| Variable              | Required | Description                                |
|-----------------------|----------|--------------------------------------------|
| `OPENAI_BASE_URL`     | Yes*     | Falls back when `--url` is omitted.        |
| `OPENAI_API_KEY`      | No       | Falls back when `--api-key` is omitted.    |

\* When neither flag nor environment variable supplies a URL, the tool prints an error message and exits with code 2.

## Output format

Example output with an API key and a vision-enabled model:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "my-provider": {
      "name": "My Provider",
      "npm": "@ai-sdk/openai-compatible",
      "options": {
        "apiKey": "sk-prod-abc123",
        "baseURL": "https://api.example.com/v1"
      },
      "models": {
        "gpt-4o": {
          "name": "gpt-4o",
          "limit": {
            "context": 128000,
            "output": 4096
          },
          "attachment": true,
          "modalities": {
            "input": ["text", "image"],
            "output": ["text"]
          }
        },
        "gpt-3.5-turbo": {
          "name": "gpt-3.5-turbo",
          "limit": {
            "context": 16385,
            "output": 4096
          }
        }
      }
    }
  }
}
```

The `gpt-4o` model has vision enabled because its ID matches a `--vision` glob pattern. The `gpt-3.5-turbo` model does not.

## What happens when the API call fails

Behavior depends on the failure:

- **Auth failure (HTTP 401 or 403):** o2cfg prints a warning to stderr and still writes your configuration with an empty `models` section. Fix the key and re-run later. Exit code 0.
- **Any other failure (unreachable host, timeout, other HTTP error, invalid JSON):** o2cfg prints the cause to stderr and exits with code 1. No configuration is written.

The auth-failure fallback lets you set up your opencode provider block first, then add models later without rerunning everything.

## What does not happen by default (safety notes)

- When `--url` is missing and no environment variable supplies it, the tool exits with an error message to stderr.
- Discovery always runs regardless of `--api-key`. An auth failure (401/403) produces a warning and leaves `models` empty; other discovery failures abort with exit code 1.
- No files are written unless you use `--output`, `-o` or shell redirection (`> file.json`). Output goes to stdout by default.

## Contributing

Development setup, test commands, coverage rules, and repository scripts are
documented in [CONTRIBUTING.md](CONTRIBUTING.md).
