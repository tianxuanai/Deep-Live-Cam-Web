#!/usr/bin/env python3
"""Upload one source face and verify that two different frames return different JPEGs."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import websockets


def post_source(base_url: str, source: Path) -> dict:
    payload = source.read_bytes()
    request = urllib.request.Request(
        f"{base_url}/api/source",
        data=payload,
        headers={"Content-Type": "application/octet-stream"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())


async def receive_frame(socket) -> tuple[bytes, dict]:
    image = None
    metrics = None
    while image is None or metrics is None:
        message = await asyncio.wait_for(socket.recv(), timeout=60)
        if isinstance(message, bytes):
            image = message
        else:
            data = json.loads(message)
            if "error" in data:
                raise RuntimeError(data["error"])
            metrics = data
    return image, metrics


async def run(args) -> None:
    source_result = await asyncio.to_thread(post_source, args.base_url, args.source)
    websocket_url = args.base_url.replace("http://", "ws://").replace("https://", "wss://") + "/ws"
    results = []
    async with websockets.connect(websocket_url, max_size=8 * 1024 * 1024) as socket:
        for frame_path in (args.frame_a, args.frame_b):
            await socket.send(frame_path.read_bytes())
            image, metrics = await receive_frame(socket)
            decoded = cv2.imdecode(np.frombuffer(image, dtype=np.uint8), cv2.IMREAD_COLOR)
            if decoded is None:
                raise RuntimeError(f"服务没有为 {frame_path} 返回有效 JPEG")
            results.append(
                {
                    "input": str(frame_path),
                    "sha256": hashlib.sha256(image).hexdigest(),
                    "bytes": len(image),
                    "inference_ms": metrics.get("inference_ms"),
                }
            )

    if results[0]["sha256"] == results[1]["sha256"]:
        raise RuntimeError("两张不同输入帧返回了相同结果，动态帧检查失败")

    print(json.dumps({"ok": True, "source": source_result, "frames": results}, ensure_ascii=False))


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("frame_a", type=Path)
    parser.add_argument("frame_b", type=Path)
    parser.add_argument("--base-url", default="http://127.0.0.1:8765")
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
