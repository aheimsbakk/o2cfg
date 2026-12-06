"""Tests for o2cfg CLI argument parsing."""

import pytest

from o2cfg.cli import build_parser, parse_args, resolve_verbosity


class TestBuildParser:
    """Test that the argument parser is configured correctly."""

    def test_parser_has_version(self):
        parser = build_parser()
        # Should not raise
        with pytest.raises(SystemExit) as exc:
            parser.parse_args(["--version"])
        assert exc.value.code == 0

    def test_parser_has_help(self):
        parser = build_parser()
        with pytest.raises(SystemExit) as exc:
            parser.parse_args(["--help"])
        assert exc.value.code == 0

    def test_parser_has_url_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--url", "http://localhost:8080/v1"])
        assert args.url == "http://localhost:8080/v1"

    def test_parser_has_api_key_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--api-key", "test-key-123"])
        assert args.api_key == "test-key-123"

    def test_parser_has_output_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--output", "/tmp/config.json"])
        assert args.output == "/tmp/config.json"

    def test_parser_has_provider_name_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--provider-name", "My Provider"])
        assert args.provider_name == "My Provider"

    def test_parser_has_provider_provider_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--provider-provider", "custom-provider"])
        assert args.provider_provider == "custom-provider"

    def test_parser_has_timeout_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--timeout", "60"])
        assert args.timeout == 60

    def test_parser_has_model_context_limit_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--model-context-limit", "100000"])
        assert args.model_context_limit == 100000

    def test_parser_has_short_model_context_limit_flag(self):
        parser = build_parser()
        args = parser.parse_args(["-C", "100000"])
        assert args.model_context_limit == 100000

    def test_parser_has_model_output_limit_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--model-output-limit", "32000"])
        assert args.model_output_limit == 32000

    def test_parser_has_short_model_output_limit_flag(self):
        parser = build_parser()
        args = parser.parse_args(["-O", "32000"])
        assert args.model_output_limit == 32000

    def test_parser_has_allowlist_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--allowlist", "gpt-4o,gpt-3.5-turbo"])
        assert args.allowlist == "gpt-4o,gpt-3.5-turbo"

    def test_parser_has_denylist_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--denylist", "text-davinci-001"])
        assert args.denylist == "text-davinci-001"

    def test_parser_has_vision_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--vision", "gpt-4o,gpt-4-vision"])
        assert args.vision == "gpt-4o,gpt-4-vision"

    def test_parser_has_short_vision_flag(self):
        parser = build_parser()
        args = parser.parse_args(["-i", "gpt-4o,gpt-4-vision"])
        assert args.vision == "gpt-4o,gpt-4-vision"

    def test_vision_default_is_none(self):
        parser = build_parser()
        args = parser.parse_args([])
        assert args.vision is None

    def test_parser_has_reasoning_effort_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--reasoning-effort", "qwen3.8-*,qwen4-*"])
        assert args.reasoning_effort == "qwen3.8-*,qwen4-*"

    def test_parser_has_short_reasoning_effort_flag(self):
        parser = build_parser()
        args = parser.parse_args(["-r", "qwen*"])
        assert args.reasoning_effort == "qwen*"

    def test_reasoning_effort_default_is_none(self):
        parser = build_parser()
        args = parser.parse_args([])
        assert args.reasoning_effort is None

    def test_parser_has_effort_levels_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--effort-levels", "qwen4-*:off,low,high,xhigh"])
        assert args.effort_levels == ["qwen4-*:off,low,high,xhigh"]

    def test_parser_has_short_effort_levels_flag(self):
        parser = build_parser()
        args = parser.parse_args(["-e", "qwen*:low"])
        assert args.effort_levels == ["qwen*:low"]

    def test_effort_levels_is_repeatable(self):
        parser = build_parser()
        args = parser.parse_args(["-e", "a:low", "-e", "b:high"])
        assert args.effort_levels == ["a:low", "b:high"]

    def test_effort_levels_default_is_none(self):
        parser = build_parser()
        args = parser.parse_args([])
        assert args.effort_levels is None

    def test_short_flags(self):
        parser = build_parser()
        args = parser.parse_args(
            [
                "-u",
                "http://localhost:8080/v1",
                "-k",
                "my-key",
                "-o",
                "/tmp/out.json",
                "-n",
                "Test",
                "-t",
                "10",
                "-C",
                "100000",
                "-O",
                "32000",
                "-a",
                "model-a",
                "-d",
                "model-b",
                "-i",
                "gpt-4o",
                "-r",
                "qwen*",
            ]
        )
        assert args.url == "http://localhost:8080/v1"
        assert args.api_key == "my-key"
        assert args.output == "/tmp/out.json"
        assert args.provider_name == "Test"
        assert args.timeout == 10
        assert args.model_context_limit == 100000
        assert args.model_output_limit == 32000
        assert args.allowlist == "model-a"
        assert args.denylist == "model-b"
        assert args.vision == "gpt-4o"
        assert args.reasoning_effort == "qwen*"


class TestParseArgs:
    """Test the parse_args wrapper function."""

    def test_parses_with_url(self):
        args = parse_args(["--url", "http://localhost:8080/v1"])
        assert args.url == "http://localhost:8080/v1"

    def test_default_verbosity_is_zero(self):
        args = parse_args(["--url", "http://localhost:8080/v1"])
        assert args.verbosity == 0

    def test_multiple_v_flags_raw_value(self):
        args = parse_args(["-vvvv", "--url", "http://localhost:8080/v1"])
        assert args.verbosity == 4  # default=0 + 4 v flags; resolve_verbosity caps at 3

    def test_multiple_v_flags_resolved(self):
        args = parse_args(["-vvvv", "--url", "http://localhost:8080/v1"])
        assert resolve_verbosity(args) == 3


class TestResolveVerbosity:
    """Test verbosity level resolution."""

    def test_default_is_error(self):
        args = type("Args", (), {"verbosity": 0})()
        assert resolve_verbosity(args) == 0

    def test_single_v_is_warning(self):
        args = type("Args", (), {"verbosity": 1})()
        assert resolve_verbosity(args) == 1

    def test_info_level(self):
        args = type("Args", (), {"verbosity": 2})()
        assert resolve_verbosity(args) == 2

    def test_debug_level(self):
        args = type("Args", (), {"verbosity": 3})()
        assert resolve_verbosity(args) == 3

    def test_capped_at_three(self):
        args = type("Args", (), {"verbosity": 10})()
        assert resolve_verbosity(args) == 3
