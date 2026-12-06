"""Config Resolver — merges CLI args + environment variables into resolved settings."""

import logging
import os
import urllib.parse

from o2cfg.effort import EffortSpec, parse_effort_specs
from o2cfg.provider_name import derive_provider_name

logger = logging.getLogger(__name__)


class Settings:
    """Holds all resolved configuration values for a single invocation."""

    __slots__ = (
        "allowlist",
        "api_key",
        "base_url",
        "denylist",
        "effort_specs",
        "model_context_limit",
        "model_output_limit",
        "output_file_path",
        "provider_name",
        "provider_npm",
        "reasoning_effort",
        "timeout",
        "verbosity",
        "vision",
    )

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        output_file_path: str | None = None,
        provider_name: str | None = None,
        provider_npm: str = "@ai-sdk/openai-compatible",
        timeout: int = 30,
        model_context_limit: int | None = None,
        model_output_limit: int | None = None,
        allowlist: list[str] | None = None,
        denylist: list[str] | None = None,
        vision: list[str] | None = None,
        reasoning_effort: list[str] | None = None,
        effort_specs: list[EffortSpec] | None = None,
        verbosity: int = 0,
    ):
        self.base_url = base_url
        self.api_key = api_key
        self.output_file_path = output_file_path
        self.provider_name = provider_name
        self.provider_npm = provider_npm
        self.timeout = timeout
        self.model_context_limit = model_context_limit
        self.model_output_limit = model_output_limit
        self.allowlist = allowlist
        self.denylist = denylist
        self.vision = vision
        self.reasoning_effort = reasoning_effort
        self.effort_specs = effort_specs
        self.verbosity = verbosity


def _parse_comma_list(value: str) -> list[str]:
    """Parse a comma-separated string into a list of stripped, non-empty strings.

    Returns an empty list when *value* is empty or contains only whitespace / commas.
    """
    parts = [p.strip() for p in value.split(",")]
    result = [p for p in parts if p]
    return result


def resolve_settings(
    base_url: str | None,
    api_key: str | None = None,
    output_file_path: str | None = None,
    provider_name: str | None = None,
    provider_npm: str = "@ai-sdk/openai-compatible",
    timeout: int = 30,
    model_context_limit: int | None = None,
    model_output_limit: int | None = None,
    allowlist: str | None = None,
    denylist: str | None = None,
    vision: str | None = None,
    reasoning_effort: str | None = None,
    effort_levels: list[str] | None = None,
    verbosity: int = 0,
) -> Settings:
    """Merge CLI arguments and environment variables into a ``Settings`` object.

    Parameters
    ----------
    base_url : str | None
        The base URL from the CLI flag or ``OPENAI_BASE_URL`` env var.
    api_key : str | None
        The API key from the CLI flag or ``OPENAI_API_KEY`` env var.
    output_file_path : str | None
        Path from ``--output``, or ``None`` for stdout.
    provider_name : str | None
        Display name from ``--provider-name``, or ``None`` for auto-resolution.
    provider_npm : str
        npm package name for the provider adapter.
    timeout : int
        HTTP timeout in seconds.
    model_context_limit : int | None
        Global context limit override.
    model_output_limit : int | None
        Global output limit override.
    allowlist : str | None
        Comma-separated model IDs to keep.
    denylist : str | None
        Comma-separated model IDs to exclude.
    vision : str | None
        Comma-separated glob patterns for vision-enabled models.
    reasoning_effort : str | None
        Comma-separated glob patterns for reasoning-capable models.
    effort_levels : list[str] | None
        Raw ``--effort-levels`` values (``GLOB:LEVELS``), or ``None`` when
        the flag was not given.
    verbosity : int
        Integer verbosity level (0-3).

    Returns
    -------
    Settings
        Resolved configuration object.

    Raises
    ------
    ValueError
        When *base_url* is ``None`` or empty.
    """
    # Fall back to environment variables when CLI flags are not provided.
    if base_url is None:
        base_url = os.environ.get("OPENAI_BASE_URL")
    if api_key is None:
        api_key = os.environ.get("OPENAI_API_KEY")

    if not base_url:
        raise ValueError(
            "Missing base URL. Provide --url <URL> or set OPENAI_BASE_URL environment variable."
        )

    # Validate scheme: only http and https are allowed
    parsed_url = urllib.parse.urlparse(base_url)
    if parsed_url.scheme not in ("http", "https"):
        raise ValueError(
            f"Invalid URL scheme '{parsed_url.scheme}'. Only 'http' and 'https' are allowed."
        )

    # Validate timeout range
    if timeout < 1 or timeout > 300:
        raise ValueError("Timeout must be between 1 and 300 seconds.")

    # Derive provider name if not explicitly provided
    if not provider_name:
        provider_name = derive_provider_name(base_url)
        logger.debug("Auto-resolved provider name: %s", provider_name)

    # Parse allowlist, denylist, vision, and reasoning-effort pattern lists.
    allow_list = _parse_comma_list(allowlist) if allowlist is not None else None
    deny_list = _parse_comma_list(denylist) if denylist is not None else None
    vision_list = _parse_comma_list(vision) if vision is not None else None
    reasoning_list = (
        _parse_comma_list(reasoning_effort) if reasoning_effort is not None else None
    )
    effort_specs = parse_effort_specs(effort_levels)

    # Normalize base_url: ensure it ends with /v1 (the prefix for the models endpoint).
    # The client appends /models, so the full URL is base_url + "/models".
    # Strip trailing slashes first so /v1/ and /v1/models/ are handled correctly.
    base_url = base_url.rstrip("/")

    # If the URL already ends with /v1/models, strip /models first.
    if base_url.endswith("/v1/models"):
        base_url = base_url[: -len("/models")]

    # Ensure base URL ends with /v1.
    if not base_url.endswith("/v1"):
        base_url = base_url + "/v1"

    return Settings(
        base_url=base_url,
        api_key=api_key,
        output_file_path=output_file_path,
        provider_name=provider_name,
        provider_npm=provider_npm,
        timeout=timeout,
        model_context_limit=model_context_limit,
        model_output_limit=model_output_limit,
        allowlist=allow_list,
        denylist=deny_list,
        vision=vision_list,
        reasoning_effort=reasoning_list,
        effort_specs=effort_specs,
        verbosity=verbosity,
    )
