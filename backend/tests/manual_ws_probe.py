"""Ad-hoc manual probe (not part of the pytest suite) -- run via:
docker compose exec backend python tests/manual_ws_probe.py <run_id>
"""

import asyncio
import json
import sys
import time

import websockets


async def main(run_id: str) -> None:
    async with websockets.connect(f"ws://localhost:8000/v1/runs/{run_id}/stream") as ws:
        for i in range(3):
            msg = json.loads(await ws.recv())
            print(f"[run stream {i}] hr={msg['vitals']['heart_rate_bpm']} samples={len(msg['ecg_lead_ii_mv'])}")

    start = time.monotonic()
    async with websockets.connect("ws://localhost:8000/v1/dashboard/stream") as ws:
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("run_id") == run_id:
                elapsed = time.monotonic() - start
                print(f"[dashboard] alert for {run_id} after {elapsed:.2f}s: {msg['suspected_condition']} "
                      f"confidence={msg['confidence']} pathway={msg['recommended_pathway']}")
                print(f"  explain: {msg['explain']}")
                break


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
