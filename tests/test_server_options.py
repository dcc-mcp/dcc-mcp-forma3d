"""Server composition-root construction tests."""

from dcc_mcp_core.server_base import DccServerBase

from dcc_mcp_forma3d import __version__
from dcc_mcp_forma3d.server import Forma3dMcpServer


def capture_options(monkeypatch):
    captured = []
    monkeypatch.setattr(DccServerBase, "__init__", lambda self, options: captured.append(options))
    return captured


def test_server_options(monkeypatch):
    captured = capture_options(monkeypatch)
    Forma3dMcpServer(port=0)
    options = captured[0]
    assert options.dcc_name == "forma3d"
    assert options.server_name == "dcc-mcp-forma3d"
    assert options.server_version == __version__


def test_explicit_gateway_options_override_environment(monkeypatch):
    monkeypatch.setenv("DCC_MCP_GATEWAY_PORT", "12345")
    captured = capture_options(monkeypatch)
    Forma3dMcpServer(port=0, gateway_port=0, enable_gateway_failover=False)
    assert captured[0].gateway.port == 0
    assert captured[0].gateway.enable_failover is False


def test_omitted_gateway_options_preserve_defaults(monkeypatch):
    monkeypatch.setenv("DCC_MCP_GATEWAY_PORT", "12345")
    captured = capture_options(monkeypatch)
    Forma3dMcpServer(port=0)
    assert captured[0].gateway.port == 12345
    assert captured[0].gateway.enable_failover is True
