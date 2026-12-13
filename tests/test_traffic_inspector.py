from mcp_traffic_inspector import TrafficRecorder, load_trace, replay_trace, summarize_trace
from mcp_traffic_inspector.cli import main


def handler(message):
    if message.get("method") == "ping":
        return {"jsonrpc": "2.0", "id": message.get("id"), "result": {}}
    return {"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": -32601, "message": "no"}}


def test_record_and_summary():
    recorder = TrafficRecorder(handler)
    recorder.handle({"jsonrpc": "2.0", "id": 1, "method": "ping"})
    recorder.handle({"jsonrpc": "2.0", "id": 2, "method": "unknown"})
    summary = recorder.summary()
    assert summary["total"] == 2
    assert summary["errors"] == 1
    assert summary["methods"] == {"ping": 1, "unknown": 1}


def test_save_load_replay(tmp_path):
    recorder = TrafficRecorder(handler)
    recorder.handle({"jsonrpc": "2.0", "id": 1, "method": "ping"})
    path = tmp_path / "trace.jsonl"
    recorder.save(path)
    entries = load_trace(path)
    assert summarize_trace(entries)["total"] == 1
    result = replay_trace(entries, handler)
    assert result["replayed"] == 1
    assert result["mismatches"] == []


def test_cli_inspect(tmp_path, capsys):
    recorder = TrafficRecorder(handler)
    recorder.handle({"jsonrpc": "2.0", "id": 1, "method": "ping"})
    path = tmp_path / "trace.jsonl"
    recorder.save(path)
    assert main(["inspect", str(path), "--json"]) == 0
    assert '"total": 1' in capsys.readouterr().out
