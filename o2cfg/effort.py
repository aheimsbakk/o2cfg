"""Effort specs — parse, validate, and resolve ``--effort-levels`` overrides."""

import fnmatch
import logging
from typing import Any, NamedTuple

logger = logging.getLogger(__name__)

# Level names seen across reasoning backends (OpenAI-compatible servers and
# Qwen chat templates). Unknown tokens are not rejected: serving stacks vary,
# so o2cfg warns and lets the backend clamp or reject at runtime — the same
# best-effort policy the fixed ladder follows.
KNOWN_EFFORT_LEVELS = frozenset(
    {"none", "off", "minimal", "low", "medium", "high", "xhigh"}
)


class EffortSpec(NamedTuple):
    """One ``GLOB:LEVELS`` override from ``--effort-levels``.

    Attributes
    ----------
    pattern : str
        Glob pattern matched against model IDs (shell-style wildcards).
    levels : list[str]
        Ordered reasoning effort levels for matching models.
    """

    pattern: str
    levels: list[str]


def parse_effort_spec(raw: str) -> EffortSpec:
    """Parse and validate a single ``GLOB:LEVEL1,LEVEL2,...`` value.

    Parameters
    ----------
    raw : str
        One ``--effort-levels`` value, e.g. ``qwen4-*:off,low,high,xhigh``.

    Returns
    -------
    EffortSpec
        The validated spec with whitespace stripped and duplicate levels
        dropped (first occurrence kept).

    Raises
    ------
    ValueError
        If *raw* has no ``:``, an empty glob part, a comma inside the glob
        part, or no levels after the ``:``.
    """
    if ":" not in raw:
        raise ValueError(
            f"Invalid --effort-levels value '{raw}': expected GLOB:LEVEL1,LEVEL2,..."
        )
    pattern, _, levels_part = raw.partition(":")
    pattern = pattern.strip()
    if not pattern:
        raise ValueError(
            f"Invalid --effort-levels value '{raw}': empty glob pattern before ':'."
        )
    if "," in pattern:
        raise ValueError(
            f"Invalid --effort-levels value '{raw}': one glob pattern per flag "
            "occurrence; repeat --effort-levels for multiple groups."
        )
    levels: list[str] = []
    for level in levels_part.split(","):
        level = level.strip()
        if level and level not in levels:
            levels.append(level)
    if not levels:
        raise ValueError(f"Invalid --effort-levels value '{raw}': no levels after ':'")
    for level in levels:
        if level not in KNOWN_EFFORT_LEVELS:
            logger.warning(
                "Unknown reasoning effort level '%s' for pattern '%s'; "
                "the serving backend may reject it",
                level,
                pattern,
            )
    return EffortSpec(pattern=pattern, levels=levels)


def parse_effort_specs(raw_values: list[str] | None) -> list[EffortSpec] | None:
    """Parse every ``--effort-levels`` value from the command line.

    Parameters
    ----------
    raw_values : list[str] | None
        Raw flag values, or ``None`` when the flag was not given.

    Returns
    -------
    list[EffortSpec] | None
        Parsed specs in command-line order, or ``None`` when the flag is
        absent.

    Raises
    ------
    ValueError
        Propagated from :func:`parse_effort_spec` for the first invalid
        value.
    """
    if raw_values is None:
        return None
    return [parse_effort_spec(raw) for raw in raw_values]


def resolve_levels(
    model_id: str,
    effort_specs: list[EffortSpec] | None,
    default_levels: list[str],
) -> list[str]:
    """Return the effort ladder for one model.

    The first spec whose glob matches *model_id* wins (command-line order).
    With no specs or no match, *default_levels* is returned unchanged.

    Parameters
    ----------
    model_id : str
        The model ID to match against spec globs.
    effort_specs : list[EffortSpec] | None
        Parsed overrides; ``None`` or empty falls through to the default.
    default_levels : list[str]
        Fallback ladder (the fixed superset owned by the mapper).

    Returns
    -------
    list[str]
        The custom or default ladder.
    """
    if effort_specs:
        for spec in effort_specs:
            if fnmatch.fnmatch(model_id, spec.pattern):
                return spec.levels
    return default_levels


def warn_unused_specs(
    effort_specs: list[EffortSpec] | None,
    mapped_models: dict[str, dict[str, Any]],
) -> None:
    """Warn about specs that changed no model's variants.

    A spec counts as used when at least one mapped model that already
    carries a ``variants`` stanza matches its glob. Specs are checked
    against enabled models only, so a spec matching a model that was never
    marked with ``--reasoning-effort`` still warns — the user likely meant
    to enable that model.

    Parameters
    ----------
    effort_specs : list[EffortSpec] | None
        Parsed overrides; ``None`` or empty skips the check.
    mapped_models : dict[str, dict[str, Any]]
        The mapped models map keyed by model ID.
    """
    if not effort_specs:
        return
    enabled_ids = [
        model_id for model_id, mapped in mapped_models.items() if "variants" in mapped
    ]
    for spec in effort_specs:
        if not any(fnmatch.fnmatch(model_id, spec.pattern) for model_id in enabled_ids):
            logger.warning(
                "Effort-levels pattern '%s' matched no reasoning-enabled "
                "model; it has no effect. Add a matching --reasoning-effort "
                "pattern or correct the glob.",
                spec.pattern,
            )
