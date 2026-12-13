"""CLI for mcp-traffic-inspector."""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

from . import __version__
from .core import load_trace, replay_trace, summarize_trace


def build_parser():
    p = argparse.ArgumentParser(
        prog="mcp-traffic-inspector",
        description="Inspect and replay recorded MCP JSON-RPC traces.",
    )
    sub = p.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect", help="summarise a JSONL trace")
    inspect.add_argument("trace", type=Path)
    inspect.add_argument("--json", action="store_true")
    replay = sub.add_parser("replay", help="replay a trace against module:function")
    replay.add_argument("trace", type=Path)
    replay.add_argument("--handler", required=True, help="module:function")
    replay.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def _load_handler(spec):
    module_name, _, attr = spec.partition(":")
    if not module_name or not attr:
        raise ValueError("handler must use module:function")
    module = importlib.import_module(module_name)
    handler = getattr(module, attr)
    if not callable(handler):
        raise TypeError("handler is not callable")
    return handler


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        entries = load_trace(args.trace)
        if args.command == "inspect":
            summary = summarize_trace(entries)
            print(
                json.dumps(summary, indent=2)
                if args.json
                else (
                    f"total={summary['total']} errors={summary['errors']} "
                    f"methods={summary['methods']}"
                )
            )
            return 0
        result = replay_trace(entries, _load_handler(args.handler))
        print(
            json.dumps(result, indent=2)
            if args.json
            else f"replayed={result['replayed']} mismatches={len(result['mismatches'])}"
        )
        return 1 if result["mismatches"] else 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
