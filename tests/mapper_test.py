"""Tests for o2cfg Model Mapper."""

import logging

import pytest

from o2cfg.effort import EffortSpec
from o2cfg.mapper import _extract_limit, map_model, map_models


class TestExtractLimit:
    """Test limit extraction from model objects."""

    def test_first_matching_field(self):
        model = {"max_input_tokens": 100, "context_length": 200}
        result = _extract_limit(model, ["max_input_tokens", "context_length"], None)
        assert result == 100

    def test_skips_non_int(self):
        model = {"max_input_tokens": "not-a-number", "context_length": 200}
        result = _extract_limit(model, ["max_input_tokens", "context_length"], None)
        assert result == 200

    def test_skips_zero(self):
        model = {"max_input_tokens": 0, "context_length": 200}
        result = _extract_limit(model, ["max_input_tokens", "context_length"], None)
        assert result == 200

    def test_skips_negative(self):
        model = {"max_input_tokens": -1, "context_length": 200}
        result = _extract_limit(model, ["max_input_tokens", "context_length"], None)
        assert result == 200

    def test_skips_bool_value(self):
        # Regression: bool is an int subclass; true must not become a limit.
        model = {"max_input_tokens": True, "context_length": 200}
        result = _extract_limit(model, ["max_input_tokens", "context_length"], None)
        assert result == 200

    def test_returns_fallback_when_not_found(self):
        model = {"owned_by": "test"}
        result = _extract_limit(model, ["max_input_tokens"], 50000)
        assert result == 50000

    def test_returns_fallback_none(self):
        model = {"owned_by": "test"}
        result = _extract_limit(model, ["max_input_tokens"], None)
        assert result is None

    def test_no_fields_list(self):
        model = {"max_input_tokens": 100}
        result = _extract_limit(model, [], 50000)
        assert result == 50000


class TestMapModel:
    """Test single model mapping."""

    def test_minimal_model_no_limit(self):
        model = {"id": "gpt-4o", "object": "model", "owned_by": "openai"}
        result = map_model(model)
        assert result["name"] == "gpt-4o"
        assert "limit" not in result

    def test_model_with_limits(self):
        model = {
            "id": "gpt-4o",
            "max_input_tokens": 128000,
            "max_output_tokens": 4096,
        }
        result = map_model(model)
        assert result["name"] == "gpt-4o"
        assert result["limit"]["context"] == 128000
        assert result["limit"]["output"] == 4096

    def test_model_with_context_length(self):
        model = {
            "id": "claude-3",
            "context_length": 200000,
            "max_output_tokens": 8192,
        }
        result = map_model(model)
        assert result["limit"]["context"] == 200000
        assert result["limit"]["output"] == 8192

    def test_global_context_override(self):
        model = {"id": "basic-model"}
        result = map_model(model, context_limit=50000, output_limit=10000)
        assert result["limit"]["context"] == 50000
        assert result["limit"]["output"] == 10000

    def test_api_value_overrides_global(self):
        model = {
            "id": "gpt-4o",
            "max_input_tokens": 128000,
            "max_output_tokens": 4096,
        }
        result = map_model(model, context_limit=50000, output_limit=10000)
        assert result["limit"]["context"] == 128000
        assert result["limit"]["output"] == 4096

    def test_limit_included_when_only_context_set(self):
        model = {"id": "basic-model"}
        result = map_model(model, context_limit=50000)
        assert result["name"] == "basic-model"
        assert "limit" in result
        assert result["limit"]["context"] == 50000
        assert "output" not in result["limit"]

    def test_limit_included_when_only_output_set(self):
        model = {"id": "basic-model"}
        result = map_model(model, output_limit=10000)
        assert result["name"] == "basic-model"
        assert "limit" in result
        assert "context" not in result["limit"]
        assert result["limit"]["output"] == 10000

    def test_missing_id_raises(self):
        model = {"object": "model"}
        with pytest.raises(ValueError, match="missing required 'id' field"):
            map_model(model)

    def test_empty_id_raises(self):
        model = {"id": ""}
        with pytest.raises(ValueError, match="missing required 'id' field"):
            map_model(model)

    def test_vision_stanza_applied_on_match(self):
        model = {"id": "gpt-4o"}
        result = map_model(model, vision_patterns=["gpt-4o"])
        assert result["name"] == "gpt-4o"
        assert result["attachment"] is True
        assert result["modalities"] == {
            "input": ["text", "image"],
            "output": ["text"],
        }

    def test_vision_stanza_not_applied_on_no_match(self):
        model = {"id": "gpt-3.5-turbo"}
        result = map_model(model, vision_patterns=["gpt-4o"])
        assert result["name"] == "gpt-3.5-turbo"
        assert "attachment" not in result
        assert "modalities" not in result

    def test_vision_stanza_with_glob_pattern(self):
        model = {"id": "gpt-4o-mini"}
        result = map_model(model, vision_patterns=["gpt-4o-*"])
        assert result["attachment"] is True
        assert result["modalities"] == {
            "input": ["text", "image"],
            "output": ["text"],
        }

    def test_vision_stanza_with_multiple_patterns(self):
        model = {"id": "claude-3-opus"}
        result = map_model(model, vision_patterns=["gpt-4o", "claude-3-opus"])
        assert result["attachment"] is True

    def test_vision_stanza_none_patterns_no_effect(self):
        model = {"id": "gpt-4o"}
        result = map_model(model, vision_patterns=None)
        assert "attachment" not in result
        assert "modalities" not in result

    def test_vision_stanza_with_limits(self):
        model = {
            "id": "gpt-4o",
            "max_input_tokens": 128000,
            "max_output_tokens": 4096,
        }
        result = map_model(model, vision_patterns=["gpt-4o"])
        assert result["name"] == "gpt-4o"
        assert result["limit"]["context"] == 128000
        assert result["limit"]["output"] == 4096
        assert result["attachment"] is True
        assert result["modalities"] == {
            "input": ["text", "image"],
            "output": ["text"],
        }

    def test_reasoning_variants_applied_on_match(self):
        model = {"id": "qwen3.8-flash-next"}
        result = map_model(model, reasoning_patterns=["qwen3.8-*"])
        # The deprecated "provider" schema expects an object keyed by variant ID.
        assert result["variants"] == {
            "none": {"reasoningEffort": "none"},
            "low": {"reasoningEffort": "low"},
            "medium": {"reasoningEffort": "medium"},
            "high": {"reasoningEffort": "high"},
            "xhigh": {"reasoningEffort": "xhigh"},
        }

    def test_reasoning_variants_not_applied_on_no_match(self):
        model = {"id": "gpt-4o"}
        result = map_model(model, reasoning_patterns=["qwen*"])
        assert "variants" not in result

    def test_reasoning_variants_none_patterns_no_effect(self):
        model = {"id": "qwen4-35b-a3b"}
        result = map_model(model, reasoning_patterns=None)
        assert "variants" not in result

    def test_reasoning_and_vision_stanzas_coexist(self):
        model = {"id": "qwen4-35b-a3b"}
        result = map_model(
            model, vision_patterns=["qwen4-*"], reasoning_patterns=["qwen4-*"]
        )
        assert result["attachment"] is True
        assert len(result["variants"]) == 5


class TestMapModels:
    """Test bulk model mapping."""

    def test_maps_all_models(self):
        models = [
            {"id": "gpt-4o", "max_input_tokens": 128000, "max_output_tokens": 4096},
            {"id": "gpt-3.5", "max_input_tokens": 16385, "max_output_tokens": 4096},
        ]
        result = map_models(models)
        assert len(result) == 2
        assert "gpt-4o" in result
        assert "gpt-3.5" in result
        assert result["gpt-4o"]["limit"]["context"] == 128000

    def test_skips_models_without_id(self):
        models = [
            {"id": "gpt-4o"},
            {"object": "model"},  # no id
        ]
        result = map_models(models)
        assert len(result) == 1
        assert "gpt-4o" in result

    def test_empty_list(self):
        result = map_models([])
        assert result == {}

    def test_global_limits_applied(self):
        models = [
            {"id": "model-a"},
            {"id": "model-b"},
        ]
        result = map_models(models, context_limit=100000, output_limit=32000)
        assert result["model-a"]["limit"]["context"] == 100000
        assert result["model-a"]["limit"]["output"] == 32000
        assert result["model-b"]["limit"]["context"] == 100000
        assert result["model-b"]["limit"]["output"] == 32000

    def test_model_names_match_ids(self):
        models = [{"id": "custom-model-id"}]
        result = map_models(models)
        assert result["custom-model-id"]["name"] == "custom-model-id"

    def test_vision_applied_only_to_matching_models(self):
        models = [
            {"id": "gpt-4o"},
            {"id": "gpt-3.5-turbo"},
            {"id": "gpt-4o-mini"},
        ]
        result = map_models(models, vision_patterns=["gpt-4o*"])
        assert result["gpt-4o"]["attachment"] is True
        assert "attachment" not in result["gpt-3.5-turbo"]
        assert result["gpt-4o-mini"]["attachment"] is True

    def test_vision_empty_list_no_effect(self):
        models = [{"id": "gpt-4o"}]
        result = map_models(models, vision_patterns=[])
        assert "attachment" not in result["gpt-4o"]

    def test_reasoning_applied_only_to_matching_models(self):
        models = [{"id": "qwen3.8-flash-next"}, {"id": "gpt-4o"}]
        result = map_models(models, reasoning_patterns=["qwen*"])
        assert len(result["qwen3.8-flash-next"]["variants"]) == 5
        assert "variants" not in result["gpt-4o"]

    def test_reasoning_empty_list_no_effect(self):
        models = [{"id": "qwen4-35b-a3b"}]
        result = map_models(models, reasoning_patterns=[])
        assert "variants" not in result["qwen4-35b-a3b"]


class TestEffortLevelOverrides:
    """Test custom reasoning effort ladders from --effort-levels specs."""

    def test_custom_ladder_applied_on_match(self):
        model = {"id": "qwen4-35b-a3b"}
        result = map_model(
            model,
            reasoning_patterns=["qwen4-*"],
            effort_specs=[EffortSpec("qwen4-*", ["off", "low", "high", "xhigh"])],
        )
        assert result["variants"] == {
            "off": {"reasoningEffort": "off"},
            "low": {"reasoningEffort": "low"},
            "high": {"reasoningEffort": "high"},
            "xhigh": {"reasoningEffort": "xhigh"},
        }

    def test_first_matching_spec_wins(self):
        model = {"id": "qwen4-35b-a3b"}
        result = map_model(
            model,
            reasoning_patterns=["qwen*"],
            effort_specs=[
                EffortSpec("qwen4-*", ["off", "high"]),
                EffortSpec("qwen*", ["low"]),
            ],
        )
        assert list(result["variants"]) == ["off", "high"]

    def test_falls_back_to_fixed_ladder_when_no_spec_matches(self):
        model = {"id": "qwen3.8-flash-next"}
        result = map_model(
            model,
            reasoning_patterns=["qwen*"],
            effort_specs=[EffortSpec("llama*", ["low"])],
        )
        assert list(result["variants"]) == ["none", "low", "medium", "high", "xhigh"]

    def test_specs_without_reasoning_patterns_produce_no_variants(self):
        model = {"id": "qwen4-35b-a3b"}
        result = map_model(model, effort_specs=[EffortSpec("qwen4-*", ["low"])])
        assert "variants" not in result

    def test_custom_ladder_applied_only_to_matching_models(self):
        models = [{"id": "qwen4-35b-a3b"}, {"id": "qwen3.8-flash-next"}]
        result = map_models(
            models,
            reasoning_patterns=["qwen*"],
            effort_specs=[EffortSpec("qwen4-*", ["off", "high"])],
        )
        assert list(result["qwen4-35b-a3b"]["variants"]) == ["off", "high"]
        assert list(result["qwen3.8-flash-next"]["variants"]) == [
            "none",
            "low",
            "medium",
            "high",
            "xhigh",
        ]

    def test_unused_spec_warns(self, caplog):
        models = [{"id": "gpt-4o"}]
        with caplog.at_level(logging.WARNING, logger="o2cfg.effort"):
            map_models(
                models,
                reasoning_patterns=["qwen*"],
                effort_specs=[EffortSpec("llama*", ["low"])],
            )
        assert "llama*" in caplog.text

    def test_spec_matching_enabled_model_does_not_warn(self, caplog):
        models = [{"id": "qwen4-35b-a3b"}]
        with caplog.at_level(logging.WARNING, logger="o2cfg.effort"):
            map_models(
                models,
                reasoning_patterns=["qwen*"],
                effort_specs=[EffortSpec("qwen4-*", ["low"])],
            )
        assert caplog.text == ""
