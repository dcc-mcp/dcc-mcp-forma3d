"""DCC-MCP Sculta adapter server (composition root)."""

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

_server: Optional["ScultaMcpServer"] = None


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


class ScultaMcpServer(DccServerBase):
    def __init__(
        self,
        port: Optional[int] = None,
        *,
        gateway_port: Optional[int] = None,
        enable_gateway_failover: bool = True,
    ):
        options = DccServerOptions.from_env(
            "sculta",
            Path(__file__).parent / "skills",
            port=port,
            gateway_port=gateway_port,
            enable_gateway_failover=enable_gateway_failover,
            server_name="dcc-mcp-sculta",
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
        _server = ScultaMcpServer(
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
    parser = _SafeArgumentParser(prog="dcc-mcp-sculta", add_help=True)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--gateway-port", type=int, default=None)
    parser.add_argument("--no-gateway-failover", action="store_true")
    parser.add_argument("--doctor", action="store_true")
    return parser


def main(argv: Optional[list] = None) -> int:
    """CLI entry point."""
    args = list(sys.argv[1:] if argv is None else argv)
    # Lifecycle operations are subcommands with their own flags (--json,
    # --receipt, --executable, --yes, ...). Route every one of them to the
    # doctor parser before the server-only parser sees those flags; otherwise
    # argparse rejects them and documented commands such as
    # `dcc-mcp-sculta doctor --json` or `dcc-mcp-sculta migrate --yes` exit
    # with status 2 without doing any work.
    from .doctor import LIFECYCLE_COMMANDS, doctor_main

    if args and args[0] in LIFECYCLE_COMMANDS:
        return doctor_main(args)
    if args and args[0] == "--json":
        return doctor_main(args[1:])

    parser = _build_parser()
    try:
        namespace = parser.parse_args(args)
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
