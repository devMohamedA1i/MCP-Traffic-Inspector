# mcp-traffic-inspector

Stdio/HTTP MCP JSON-RPC recorder, latency profiler, and replayable trace debugger.
Built with Python for agentic AI systems and MCP servers, it is designed to run locally and be exercised entirely offline in tests.

## Problem

Agent tool failures are hard to reproduce from prose logs. This inspector records requests, responses, and latency so traces can be summarized and replayed against a fixed handler.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Summarize a trace:

```bash
mcp-traffic-inspector inspect trace.jsonl --json
```

3. Replay it:

```bash
mcp-traffic-inspector replay trace.jsonl --handler mcp_stdio_scaffold:McpServer.handle
```

## Architecture

`TrafficRecorder` wraps any message handler, timestamps entries with a monotonic latency clock, and stores JSONL traces. `summarize_trace` reports method counts, errors, and latency percentiles. `replay_trace` compares fresh responses with recorded responses.

## Usage

```python
from mcp_traffic_inspector import TrafficRecorder

recorder = TrafficRecorder(server.handle)
response = recorder.handle({"jsonrpc": "2.0", "id": 1, "method": "ping"})
print(recorder.summary())
```

CLI commands: `inspect TRACE [--json]` and `replay TRACE --handler module:function [--json]`.

## License

Apache-2.0. See [LICENSE](LICENSE).
