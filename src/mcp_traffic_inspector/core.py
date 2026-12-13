"""Record, profile, and replay MCP JSON-RPC traffic."""

from __future__ import annotations

import copy
import json
import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class TraceEntry:
    timestamp: float
    method: str
    request_id: object = None
    latency_ms: float = 0.0
    request: dict = field(default_factory=dict)
    response: dict | None = None
    error: str = ""

    def to_dict(self):
        return {
            "timestamp": self.timestamp,
            "method": self.method,
            "request_id": self.request_id,
            "latency_ms": round(self.latency_ms, 3),
            "request": self.request,
            "response": self.response,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            timestamp=float(data.get("timestamp", 0)),
            method=str(data.get("method", "")),
            request_id=data.get("request_id"),
            latency_ms=float(data.get("latency_ms", 0)),
            request=data.get("request") or {},
            response=data.get("response"),
            error=str(data.get("error", "")),
        )


class TrafficRecorder:
    def __init__(self, handler, clock=time.time, monotonic=time.perf_counter):
        self.handler = handler
        self.clock = clock
        self.monotonic = monotonic
        self.entries: list[TraceEntry] = []

    def handle(self, message):
        started = self.monotonic()
        timestamp = self.clock()
        method = str(message.get("method", "")) if isinstance(message, dict) else ""
        try:
            response = self.handler(copy.deepcopy(message))
        except Exception as exc:
            latency = (self.monotonic() - started) * 1000
            self.entries.append(
                TraceEntry(
                    timestamp,
                    method,
                    message.get("id") if isinstance(message, dict) else None,
                    latency,
                    copy.deepcopy(message) if isinstance(message, dict) else {},
                    None,
                    str(exc),
                )
            )
            raise
        latency = (self.monotonic() - started) * 1000
        self.entries.append(
            TraceEntry(
                timestamp,
                method,
                message.get("id") if isinstance(message, dict) else None,
                latency,
                copy.deepcopy(message) if isinstance(message, dict) else {},
                copy.deepcopy(response) if isinstance(response, dict) else response,
            )
        )
        return response

    def summary(self):
        methods = {}
        latencies = []
        errors = 0
        for entry in self.entries:
            methods[entry.method] = methods.get(entry.method, 0) + 1
            latencies.append(entry.latency_ms)
            if entry.error or (isinstance(entry.response, dict) and "error" in entry.response):
                errors += 1
        latencies.sort()

        def pct(p):
            if not latencies:
                return 0.0
            index = min(len(latencies) - 1, int(len(latencies) * p))
            return round(latencies[index], 3)

        return {
            "total": len(self.entries),
            "errors": errors,
            "methods": methods,
            "latency_ms": {
                "p50": pct(0.5),
                "p95": pct(0.95),
                "max": round(max(latencies), 3) if latencies else 0.0,
            },
        }

    def save(self, path):
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", encoding="utf-8") as handle:
            for entry in self.entries:
                handle.write(json.dumps(entry.to_dict()) + "\n")
        return output


def load_trace(path):
    entries = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            entries.append(TraceEntry.from_dict(json.loads(line)))
    return entries


def summarize_trace(entries):
    recorder = TrafficRecorder(lambda message: None)
    recorder.entries = list(entries)
    return recorder.summary()


def replay_trace(entries, handler):
    recorder = TrafficRecorder(handler)
    mismatches = []
    for entry in entries:
        response = recorder.handle(copy.deepcopy(entry.request))
        expected = entry.response
        if expected is not None and response != expected:
            mismatches.append(
                {
                    "request_id": entry.request_id,
                    "method": entry.method,
                    "expected": expected,
                    "actual": response,
                }
            )
    return {"replayed": len(entries), "mismatches": mismatches, "summary": recorder.summary()}
