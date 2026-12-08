"""Tests for the Sculta host compatibility matrix."""

from dcc_mcp_sculta import compat


def test_parse_and_format():
    assert compat.parse_version("0.4.6") == (0, 4, 6)
    assert compat.parse_version("sculta 0.4.6") is None
    assert compat.parse_version("") is None
    assert compat.format_version((0, 4, 6)) == "0.4.6"


def test_supported_version():
    verdict = compat.classify_host("0.4.6")
    assert verdict["status"] == compat.SUPPORTED
    assert verdict["parsed_version"] == "0.4.6"
    assert verdict["range"]["id"] == "0.4.x"


def test_too_new_and_unknown():
    assert compat.classify_host("0.5.0")["status"] == compat.TOO_NEW
    assert compat.classify_host("not-a-version")["status"] == compat.UNKNOWN


def test_is_supported_and_reason():
    assert compat.is_supported("0.4.0")
    assert not compat.is_supported("0.5.0")
    assert "newer than" in compat.unsupported_reason(compat.classify_host("0.5.0"))


def test_minimum_version():
    assert compat.minimum_host_version() == "0.4.0"
