"""DCC-MCP Forma adapter server (composition root)."""

from __future__ import annotations

import argparse
import signal
import sys
import threading
from pathlib import Path
from typing import Optional

from dcc_mcp_core import DccServerOptions
from dcc_mcp_core.server_base import DccServerBase

from .__version__ import __version__

_server: Optional["Forma3dMcpServer"] = None


class _ArgumentFailure(RuntimeError):
    pass


class _ParserCompleted(RuntimeError):
    pass


class _SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        del message
        raise _ArgumentFailure("invalid arguments")

    def exit(self, status: int = 0, message: Optional[str] = None) -> None:
        del message
        if status == 0:
            raise _ParserCompleted
        raise _ArgumentFailure("argument parser exited")


class Forma3dMcpServer(DccServerBase):
    def __init__(
        self,
        port: Optional[int] = None,
        *,
        gateway_port: Optional[int] = None,
        enable_gateway_failover: bool = True,
    ):
        options = DccServerOptions.from_env(
            "forma3d",
            Path(__file__).parent / "skills",
            port=port,
            gateway_port=gateway_port,
            enable_gateway_failover=enable_gateway_failover,
            server_name="dcc-mcp-forma3d",
            server_version=__version__,
            adapter_version=__version__,
            instance_type="standalone",
        )
        super().__init__(options=options)

    def _version_string(self) -> str:
        return __version__


def start_server(
    port: Optional[int] = None,
    gateway_port: Optional[int] = None,
    enable_gateway_failover: bool = True,
) -> None:
    global _server
    if _server is None or not _server.is_running:
        _server = Forma3dMcpServer(
            port,
            gateway_port=gateway_port,
            enable_gateway_failover=enable_gateway_failover,
        )
        _server.register_builtin_actions()
        _server.start()

    stop_event = threading.Event()

    def _handle_signal(signum, frame):  # pragma: no cover - signal handler
        del signum, frame
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)
    try:
        stop_event.wait()
    finally:
        _server.stop()


def stop_server() -> None:  # pragma: no cover - lifecycle wrapper
    global _server
    if _server is not None:
        _server.stop()
        _server = None


def _build_parser() -> _SafeArgumentParser:
    parser = _SafeArgumentParser(prog="dcc-mcp-forma3d", add_help=True)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--gateway-port", type=int, default=None)
    parser.add_argument("--no-gateway-failover", action="store_true")
    parser.add_argument("--doctor", action="store_true")
    return parser


def main(argv: Optional[list] = None) -> int:
    """CLI entry point."""
    parser = _build_parser()
    try:
        namespace = parser.parse_args(argv)
    except _ParserCompleted:
        return 0
    except _ArgumentFailure:
        return 2

    if namespace.doctor:
        from .doctor import doctor_main

        return doctor_main()

    start_server(
        namespace.port,
        gateway_port=namespace.gateway_port,
        enable_gateway_failover=not namespace.no_gateway_failover,
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
