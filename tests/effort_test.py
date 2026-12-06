"""Tests for o2cfg effort spec parsing, validation, and resolution."""

import logging

import pytest

from o2cfg.effort import (
    EffortSpec,
    parse_effort_spec,
    parse_effort_specs,
    resolve_levels,
    warn_unused_specs,
)


class TestParseEffortSpec:
    """Test single GLOB:LEVELS value parsing."""

    def test_basic(self):
        spec = parse_effort_spec("qwen4-*:off,low,high,xhigh")
        assert spec == EffortSpec(
            pattern="qwen4-*", levels=["off", "low", "high", "xhigh"]
        )

    def test_single_level(self):
        assert parse_effort_spec("model-a:medium") == EffortSpec(
            pattern="model-a", levels=["medium"]
        )

    def test_exact_model_id_glob(self):
        assert parse_effort_spec("gpt-4o:low,high").pattern == "gpt-4o"

    def test_strips_whitespace(self):
        spec = parse_effort_spec(" qwen* : low , high ")
        assert spec.pattern == "qwen*"
        assert spec.levels == ["low", "high"]

    def test_deduplicates_levels_preserving_order(self):
        spec = parse_effort_spec("m:low,high,low")
        assert spec.levels == ["low", "high"]

    def test_skips_empty_level_entries(self):
        assert parse_effort_spec("m:low,,high").levels == ["low", "high"]

    def test_missing_separator_raises(self):
        with pytest.raises(ValueError, match="expected GLOB:LEVEL"):
            parse_effort_spec("qwen4-*")

    def test_empty_glob_raises(self):
        with pytest.raises(ValueError, match="empty glob"):
            parse_effort_spec(":low,high")

    def test_whitespace_only_glob_raises(self):
        with pytest.raises(ValueError, match="empty glob"):
            parse_effort_spec("   :low")

    def test_comma_in_glob_raises(self):
        with pytest.raises(ValueError, match="one glob pattern per flag"):
            parse_effort_spec("a,b:low")

    def test_no_levels_raises(self):
        with pytest.raises(ValueError, match="no levels"):
            parse_effort_spec("qwen4-*:")

    def test_only_commas_after_separator_raises(self):
        with pytest.raises(ValueError, match="no levels"):
            parse_effort_spec("qwen4-*:,,")

    def test_unknown_level_warns_but_parses(self, caplog):
        with caplog.at_level(logging.WARNING, logger="o2cfg.effort"):
            spec = parse_effort_spec("m:low,budget")
        assert spec.levels == ["low", "budget"]
        assert "budget" in caplog.text

    def test_known_levels_do_not_warn(self, caplog):
        with caplog.at_level(logging.WARNING, logger="o2cfg.effort"):
            parse_effort_spec("m:off,low,medium,high,xhigh,none,minimal")
        assert caplog.text == ""


class TestParseEffortSpecs:
    """Test batch parsing of all flag occurrences."""

    def test_none_returns_none(self):
        assert parse_effort_specs(None) is None

    def test_empty_list_returns_empty_list(self):
        assert parse_effort_specs([]) == []

    def test_parses_in_command_line_order(self):
        result = parse_effort_specs(["a:low", "b:high"])
        assert result == [EffortSpec("a", ["low"]), EffortSpec("b", ["high"])]

    def test_invalid_value_raises(self):
        with pytest.raises(ValueError, match="expected GLOB:LEVEL"):
            parse_effort_specs(["a:low", "bad"])


class TestResolveLevels:
    """Test first-match ladder resolution."""

    def test_matching_spec_returns_custom_levels(self):
        specs = [EffortSpec("qwen4-*", ["off", "high"])]
        result = resolve_levels("qwen4-35b-a3b", specs, ["none", "low"])
        assert result == ["off", "high"]

    def test_first_matching_spec_wins(self):
        specs = [
            EffortSpec("qwen4-*", ["off", "high"]),
            EffortSpec("qwen*", ["low"]),
        ]
        result = resolve_levels("qwen4-35b-a3b", specs, ["default"])
        assert result == ["off", "high"]

    def test_no_spec_match_returns_default(self):
        specs = [EffortSpec("llama*", ["low"])]
        result = resolve_levels("qwen4-35b-a3b", specs, ["none", "low"])
        assert result == ["none", "low"]

    def test_none_specs_returns_default(self):
        assert resolve_levels("m", None, ["low"]) == ["low"]

    def test_empty_specs_returns_default(self):
        assert resolve_levels("m", [], ["low"]) == ["low"]


class TestWarnUnusedSpecs:
    """Test unused-spec audit warnings."""

    def test_no_specs_no_warning(self, caplog):
        with caplog.at_level(logging.WARNING, logger="o2cfg.effort"):
            warn_unused_specs(None, {"m": {"name": "m"}})
        assert caplog.text == ""

    def test_empty_specs_no_warning(self, caplog):
        with caplog.at_level(logging.WARNING, logger="o2cfg.effort"):
            warn_unused_specs([], {"m": {"name": "m"}})
        assert caplog.text == ""

    def test_spec_matching_enabled_model_is_silent(self, caplog):
        mapped = {"qwen4-35b": {"name": "qwen4-35b", "variants": {"low": {}}}}
        with caplog.at_level(logging.WARNING, logger="o2cfg.effort"):
            warn_unused_specs([EffortSpec("qwen4-*", ["low"])], mapped)
        assert caplog.text == ""

    def test_spec_matching_no_model_warns(self, caplog):
        mapped = {"gpt-4o": {"name": "gpt-4o"}}
        with caplog.at_level(logging.WARNING, logger="o2cfg.effort"):
            warn_unused_specs([EffortSpec("llama*", ["low"])], mapped)
        assert "llama*" in caplog.text

    def test_spec_matching_disabled_model_warns(self, caplog):
        # The model exists but was never marked with --reasoning-effort,
        # so the spec changed nothing and must warn.
        mapped = {"qwen4-35b": {"name": "qwen4-35b"}}
        with caplog.at_level(logging.WARNING, logger="o2cfg.effort"):
            warn_unused_specs([EffortSpec("qwen4-*", ["low"])], mapped)
        assert "qwen4-*" in caplog.text
