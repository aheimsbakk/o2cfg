"""Model Mapper — transform API model objects into opencode schema format."""

import fnmatch
import logging
from typing import Any

from o2cfg.effort import EffortSpec, resolve_levels, warn_unused_specs


# Known field names that might contain context/output limits in extended model
# objects from compatible servers.
CONTEXT_LIMIT_FIELDS = [
    "max_input_tokens",
    "context_length",
    "max_context_tokens",
    "context_window",
]
OUTPUT_LIMIT_FIELDS = ["max_output_tokens", "max_tokens"]

# Full reasoning effort ladder offered as opencode variants, from off to the
# deepest level. Individual backends clamp or reject levels their model does
# not implement (Qwen3.8-Flash-Next: low/medium/xhigh; Qwen4-35B: off/low/
# high/xhigh), so the fixed ladder is a documented best-effort superset.
# Per-model custom ladders come from --effort-levels (see o2cfg.effort).
REASONING_EFFORT_LEVELS = ["none", "low", "medium", "high", "xhigh"]

logger = logging.getLogger(__name__)


def _extract_limit(
    model: dict[str, Any], fields: list[str], fallback: int | None
) -> int | None:
    """Extract a token limit from a model object.

    Checks each field name in *fields* in order.  Returns the first integer
    value found, or *fallback* if none is present.

    Parameters
    ----------
    model : dict[str, Any]
        A single model object from the API.
    fields : list[str]
        Field names to check, in priority order.
    fallback : int | None
        Value to return if no field is found in the model object.

    Returns
    -------
    int | None
        The extracted limit, or the fallback value.
    """
    for field in fields:
        value = model.get(field)
        # bool is an int subclass in Python; a server returning true/false
        # must not leak into the config as a token limit.
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return value
    return fallback


def map_model(
    model: dict[str, Any],
    context_limit: int | None = None,
    output_limit: int | None = None,
    vision_patterns: list[str] | None = None,
    reasoning_patterns: list[str] | None = None,
    effort_specs: list[EffortSpec] | None = None,
) -> dict[str, Any]:
    """Transform a single API model object into opencode schema format.

    Parameters
    ----------
    model : dict[str, Any]
        A model object from the ``/v1/models`` API response.
    context_limit : int | None
        Global override for context token limit.  If the API provides a value,
        it takes precedence; otherwise *context_limit* is used.
    output_limit : int | None
        Global override for output token limit.
    vision_patterns : list[str] | None
        Glob patterns for vision-enabled models.  If the model ID matches any
        pattern, the vision stanza (``attachment`` + ``modalities``) is added.
    reasoning_patterns : list[str] | None
        Glob patterns for reasoning-capable models.  If the model ID matches
        any pattern, a ``variants`` object is added: the custom ladder from
        the first matching *effort_specs* entry, or every level in
        ``REASONING_EFFORT_LEVELS`` when no spec matches.
    effort_specs : list[EffortSpec] | None
        Parsed ``--effort-levels`` overrides. Only consulted for models
        already matched by *reasoning_patterns*; specs never enable variants
        on their own.

    Returns
    -------
    dict[str, Any]
        A dict matching the opencode model schema. Always includes ``name``.
        Includes ``limit`` only when at least one of ``context`` or ``output``
        is non-null; otherwise the ``limit`` key is omitted entirely.
        Includes ``attachment`` and ``modalities`` when the model ID matches a
        vision pattern; otherwise those keys are omitted.
        Includes ``variants`` when the model ID matches a reasoning pattern.

    Raises
    ------
    ValueError
        If the model object has no ``id`` field.
    """
    model_id = model.get("id")
    if not model_id:
        raise ValueError("Model object missing required 'id' field")

    # Extract context limit: API value first, then global override, then null
    context = _extract_limit(model, CONTEXT_LIMIT_FIELDS, None)
    if context is None:
        context = context_limit

    # Extract output limit: API value first, then global override, then null
    output = _extract_limit(model, OUTPUT_LIMIT_FIELDS, None)
    if output is None:
        output = output_limit

    result: dict[str, Any] = {"name": model_id}

    # Only include "limit" when at least one value is non-null.
    if context is not None or output is not None:
        limit_obj: dict[str, int] = {}
        if context is not None:
            limit_obj["context"] = context
        if output is not None:
            limit_obj["output"] = output
        result["limit"] = limit_obj

    # Apply vision stanza if the model ID matches any vision pattern.
    if vision_patterns:
        for pattern in vision_patterns:
            if fnmatch.fnmatch(model_id, pattern):
                result["attachment"] = True
                result["modalities"] = {
                    "input": ["text", "image"],
                    "output": ["text"],
                }
                break

    # Apply reasoning variants stanza if the model ID matches any reasoning pattern.
    # The deprecated top-level "provider" schema expects "variants" as an object
    # keyed by variant ID, with the variant settings inline. opencode migrates
    # this to the current `providers.*.models.*.variants` array. The array form
    # is rejected here and drops the whole provider, so emit the object form.
    if reasoning_patterns:
        for pattern in reasoning_patterns:
            if fnmatch.fnmatch(model_id, pattern):
                levels = resolve_levels(model_id, effort_specs, REASONING_EFFORT_LEVELS)
                result["variants"] = {
                    level: {"reasoningEffort": level} for level in levels
                }
                break

    return result


def map_models(
    models: list[dict[str, Any]],
    context_limit: int | None = None,
    output_limit: int | None = None,
    vision_patterns: list[str] | None = None,
    reasoning_patterns: list[str] | None = None,
    effort_specs: list[EffortSpec] | None = None,
) -> dict[str, dict[str, Any]]:
    """Transform a list of API model objects into an opencode models map.

    Parameters
    ----------
    models : list[dict[str, Any]]
        List of model objects from the API.
    context_limit : int | None
        Global override for context token limit.
    output_limit : int | None
        Global override for output token limit.
    vision_patterns : list[str] | None
        Glob patterns for vision-enabled models.
    reasoning_patterns : list[str] | None
        Glob patterns for reasoning-capable models.
    effort_specs : list[EffortSpec] | None
        Parsed ``--effort-levels`` ladder overrides for matching models.

    Returns
    -------
    dict[str, dict[str, Any]]
        A mapping of ``{model_id: mapped_model}``.
    """
    result = {}
    for model in models:
        try:
            mapped = map_model(
                model,
                context_limit,
                output_limit,
                vision_patterns,
                reasoning_patterns,
                effort_specs,
            )
            result[mapped["name"]] = mapped
        except ValueError:
            # Skip models without an id
            logger.debug("Skipping model without 'id' field")
    warn_unused_specs(effort_specs, result)
    return result
