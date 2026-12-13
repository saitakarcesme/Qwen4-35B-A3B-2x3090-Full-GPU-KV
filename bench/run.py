"""Reproduce the two-replica run or check a saved measurement."""
import argparse
import concurrent.futures
import json
from pathlib import Path
from queue import Queue, Empty
from threading import Lock
from time import monotonic

from context import check_context
from stream import run_one

root = Path(__file__).resolve().parents[1]
spec = json.loads((root / "bench/prompts.json").read_text())
ref = json.loads((root / "results/2026-12-13.json").read_text())
ports = ["18025", "18026"]


def report(data):
    rows = data["results"]
    if sorted(r["task"] for r in rows) != sorted(p["id"] for p in spec["prompts"]):
        raise ValueError("Incomplete task list")
    if any(r["finish"] != "stop" or not r["answer_chars"] for r in rows):
        raise ValueError("Missing or truncated response")
    if {str(r["port"]) for r in rows} != set(ports):
        raise ValueError("Expected both replicas")
    tokens = sum(r["completion_tokens"] for r in rows)
    wall = max(r["end_s"] for r in rows)
    if tokens != data["tokens"] or abs(wall-data["wall_s"]) > .001 or abs(tokens/wall-data["tps"]) > .01:
        raise ValueError("Timing or usage mismatch")
    print(f"{tokens:,} tokens in {wall:.1f} s = {tokens/wall:.1f} tok/s combined")
    print(f"Fastest individual task: {max(r['e2e_tok_s'] for r in rows):.1f} tok/s")


def benchmark(output):
    check_context(ports)
    tasks, lock, rows = Queue(), Lock(), []
    for item in spec["prompts"]:
        tasks.put(item)

    def worker(port):
        settings = dict(url=f"http://127.0.0.1:{port}/v1/chat/completions",
                        key="local", model="qwen4-35b-a3b",
                        max_tokens=ref["max_tokens"], extra=ref["sampling"])
        while True:
            try:
                item = tasks.get_nowait()
            except Empty:
                return
            start = monotonic()
            row = run_one(settings, item["prompt"] + "\n\n" + spec["suffix_html"])
            end = monotonic()
            row.update(task=item["id"], port=port, start_s=round(start-t0, 4), end_s=round(end-t0, 4))
            if not row["completion_tokens"] or not row["finish"]:
                raise RuntimeError("Missing token usage or finish reason")
            with lock:
                rows.append(row)
                print(port, item["id"], row["e2e_tok_s"], row["finish"], flush=True)

    with output.open("x") as f, concurrent.futures.ThreadPoolExecutor(2) as pool:
        t0 = monotonic()
        list(pool.map(worker, ports))
        wall = max(r["end_s"] for r in rows)
        tokens = sum(r["completion_tokens"] for r in rows)
        data = dict(sampling=ref["sampling"], max_tokens=ref["max_tokens"], wall_s=wall,
                    tokens=tokens, tps=tokens/wall, results=rows)
        json.dump(data, f, indent=2)
    report(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, help="Save a new run to this unused filename")
    args = parser.parse_args()
    if args.run:
        benchmark(args.run)
    else:
        report(ref)
