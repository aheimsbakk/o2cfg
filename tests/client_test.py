"""Tests for o2cfg OpenAI Client."""

import urllib.error
from email.message import Message
from io import BytesIO
from unittest.mock import MagicMock, patch

import pytest

from o2cfg.client import DiscoveryError, fetch_models, redact_api_key


class TestRedactApiKey:
    """Test API key redaction."""

    def test_redacts_bearer_token(self):
        assert redact_api_key("Bearer sk-secret-key") == "Bearer sk-****"

    def test_empty_string(self):
        assert redact_api_key("") == ""

    def test_none(self):
        assert redact_api_key(None) == ""

    def test_non_bearer_scheme(self):
        assert redact_api_key("Basic dXNlcjpwYXNz") == "Basic dXNlcjpwYXNz"


class TestFetchModels:
    """Test the fetch_models HTTP client function."""

    def test_success_with_models(self, mock_urlopen_success):
        models = fetch_models("http://localhost:8080/v1")
        assert len(models) == 3
        assert models[0]["id"] == "gpt-4o"
        mock_urlopen_success.assert_called_once()

    def test_success_with_api_key(self, mock_urlopen_success):
        models = fetch_models("http://localhost:8080/v1", api_key="sk-test-123")
        assert len(models) == 3
        call_args = mock_urlopen_success.call_args
        req = call_args[0][0]
        assert req.get_header("Authorization") == "Bearer sk-test-123"

    def test_empty_models_list(self, mock_urlopen_empty):
        models = fetch_models("http://localhost:8080/v1")
        assert models == []

    def test_http_401_error(self, mock_urlopen_http_error):
        with pytest.raises(DiscoveryError) as exc_info:
            fetch_models("http://localhost:8080/v1", api_key="bad-key")
        assert exc_info.value.status_code == 401
        assert "Invalid API key" in str(exc_info.value)

    def test_http_timeout(self, mock_urlopen_timeout):
        with pytest.raises(DiscoveryError) as exc_info:
            fetch_models("http://localhost:8080/v1", timeout=5)
        assert "timed out" in str(exc_info.value).lower()
        assert exc_info.value.status_code is None

    def test_invalid_json_response(self, mock_urlopen_invalid_json):
        with pytest.raises(DiscoveryError) as exc_info:
            fetch_models("http://localhost:8080/v1")
        assert "Invalid JSON" in str(exc_info.value)

    def test_timeout_parameter_used(self, mock_urlopen_success):
        fetch_models("http://localhost:8080/v1", timeout=42)
        call_args = mock_urlopen_success.call_args
        assert call_args[1]["timeout"] == 42

    def test_url_construction(self, mock_urlopen_success):
        fetch_models("http://localhost:8080/v1")
        call_args = mock_urlopen_success.call_args
        req = call_args[0][0]
        assert req.full_url == "http://localhost:8080/v1/models"

    def test_no_auth_header_without_key(self, mock_urlopen_success):
        fetch_models("http://localhost:8080/v1", api_key=None)
        call_args = mock_urlopen_success.call_args
        req = call_args[0][0]
        assert req.get_header("Authorization") is None


def _http_error(code: int, body: bytes):
    """Build an HTTPError whose fp holds *body*, ready for urlopen side_effect."""
    error = urllib.error.HTTPError(
        url="http://localhost:8080/v1/models",
        code=code,
        msg="Error",
        hdrs=Message(),
        fp=BytesIO(body),
    )
    if error.fp:
        error.fp.seek(0)
    return error


def _response_with_body(body: bytes):
    """Mock a 200 urlopen context manager returning *body*."""
    response = MagicMock()
    response.status = 200
    response.read.return_value = body
    response.__enter__ = MagicMock(return_value=response)
    response.__exit__ = MagicMock(return_value=False)
    return response


class TestHttpErrorBodyParsing:
    """Regression: error bodies must never leak non-DiscoveryError exceptions.

    Several OpenAI-compatible servers return ``{"error": "<text>"}`` instead
    of the documented ``{"error": {"message": "..."}}`` object. A 401 in that
    shape must still surface as DiscoveryError(401) so the pipeline exits 0
    with an empty models map (BLUEPRINT §10).
    """

    def test_string_form_error_body_401(self):
        with (
            patch(
                "o2cfg.client.urllib.request.urlopen",
                side_effect=_http_error(401, b'{"error": "bad key"}'),
            ),
            pytest.raises(DiscoveryError) as exc_info,
        ):
            fetch_models("http://localhost:8080/v1")
        assert exc_info.value.status_code == 401
        assert "bad key" in str(exc_info.value)

    def test_non_object_error_body(self):
        """A JSON array error body must not crash the parser."""
        with (
            patch(
                "o2cfg.client.urllib.request.urlopen",
                side_effect=_http_error(500, b'["boom"]'),
            ),
            pytest.raises(DiscoveryError) as exc_info,
        ):
            fetch_models("http://localhost:8080/v1")
        assert exc_info.value.status_code == 500

    def test_error_body_read_failure(self):
        """An fp that raises OSError while read still produces DiscoveryError."""
        error = _http_error(502, b"ignored")
        error.fp = MagicMock()
        error.fp.read.side_effect = OSError("closed")
        with (
            patch("o2cfg.client.urllib.request.urlopen", side_effect=error),
            pytest.raises(DiscoveryError) as exc_info,
        ):
            fetch_models("http://localhost:8080/v1")
        assert exc_info.value.status_code == 502


class TestErrorWrapping:
    """Regression: DiscoveryErrors raised internally must not be re-wrapped."""

    def test_invalid_json_not_double_wrapped(self, mock_urlopen_invalid_json):
        with pytest.raises(DiscoveryError) as exc_info:
            fetch_models("http://localhost:8080/v1")
        message = str(exc_info.value)
        assert message.startswith("Invalid JSON")
        assert "Unexpected error" not in message
        assert exc_info.value.status_code == 200

    def test_top_level_array_body(self):
        """A JSON array response gets a clear message, not an AttributeError wrap."""
        with (
            patch(
                "o2cfg.client.urllib.request.urlopen",
                return_value=_response_with_body(b"[]"),
            ),
            pytest.raises(DiscoveryError) as exc_info,
        ):
            fetch_models("http://localhost:8080/v1")
        message = str(exc_info.value)
        assert "JSON object" in message
        assert "Unexpected error" not in message

    def test_data_field_not_a_list(self):
        """A non-list 'data' field must produce the documented DiscoveryError."""
        with (
            patch(
                "o2cfg.client.urllib.request.urlopen",
                return_value=_response_with_body(b'{"data": "oops"}'),
            ),
            pytest.raises(DiscoveryError) as exc_info,
        ):
            fetch_models("http://localhost:8080/v1")
        assert "Expected 'data' to be a list" in str(exc_info.value)
        assert exc_info.value.status_code == 200

    def test_read_timeout_direct_exception(self):
        """urlopen raises TimeoutError directly on read timeouts."""
        with (
            patch(
                "o2cfg.client.urllib.request.urlopen",
                side_effect=TimeoutError("The read operation timed out"),
            ),
            pytest.raises(DiscoveryError) as exc_info,
        ):
            fetch_models("http://localhost:8080/v1", timeout=5)
        message = str(exc_info.value)
        assert "timed out after 5s" in message
        assert "Unexpected error" not in message


class TestNetworkAndFallbackErrors:
    """Remaining error branches: plain bodies, messageless JSON, network faults."""

    def test_http_error_plain_text_body(self):
        """Non-JSON error bodies fall back to the raw text."""
        with (
            patch(
                "o2cfg.client.urllib.request.urlopen",
                side_effect=_http_error(502, b"Gateway failed"),
            ),
            pytest.raises(DiscoveryError) as exc_info,
        ):
            fetch_models("http://localhost:8080/v1")
        assert "Gateway failed" in str(exc_info.value)
        assert exc_info.value.status_code == 502

    def test_http_error_json_without_message(self):
        """JSON error bodies lacking a message fall back to the raw body."""
        with (
            patch(
                "o2cfg.client.urllib.request.urlopen",
                side_effect=_http_error(400, b'{"error": {"code": 42}}'),
            ),
            pytest.raises(DiscoveryError) as exc_info,
        ):
            fetch_models("http://localhost:8080/v1")
        message = str(exc_info.value)
        assert "HTTP 400" in message
        assert '"code"' in message

    def test_connection_refused(self):
        """Non-timeout URLErrors report a network error, not a timeout."""
        with (
            patch(
                "o2cfg.client.urllib.request.urlopen",
                side_effect=urllib.error.URLError("Connection refused"),
            ),
            pytest.raises(DiscoveryError) as exc_info,
        ):
            fetch_models("http://localhost:8080/v1")
        message = str(exc_info.value)
        assert "Network error connecting" in message
        assert exc_info.value.status_code is None

    def test_generic_unexpected_error_is_wrapped(self):
        """Truly unexpected exceptions are wrapped once with context."""
        with (
            patch(
                "o2cfg.client.urllib.request.urlopen", side_effect=ValueError("kaboom")
            ),
            pytest.raises(DiscoveryError) as exc_info,
        ):
            fetch_models("http://localhost:8080/v1")
        assert "Unexpected error fetching models" in str(exc_info.value)
