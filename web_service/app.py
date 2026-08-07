from __future__ import annotations

import asyncio
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock

import cv2
import numpy as np
import onnxruntime
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

import modules.globals


if hasattr(onnxruntime, "preload_dlls"):
    # ONNX Runtime can load CUDA/cuDNN installed as NVIDIA Python wheels.
    # This must happen before InsightFace creates its first inference session.
    onnxruntime.preload_dlls()


def select_execution_providers() -> list[str]:
    """Select the requested ONNX provider and keep CPU as a safe fallback."""
    available = list(onnxruntime.get_available_providers())
    requested = os.getenv("DLC_EXECUTION_PROVIDER", "auto").strip().lower()
    aliases = {
        "cuda": "CUDAExecutionProvider",
        "coreml": "CoreMLExecutionProvider",
        "openvino": "OpenVINOExecutionProvider",
        "directml": "DmlExecutionProvider",
        "dml": "DmlExecutionProvider",
        "cpu": "CPUExecutionProvider",
    }

    if requested != "auto":
        provider = aliases.get(requested, requested)
        if provider not in available:
            raise RuntimeError(
                f"Requested provider {provider!r} is unavailable; available providers: {available}"
            )
    else:
        preference = [
            "CUDAExecutionProvider",
            "CoreMLExecutionProvider",
            "OpenVINOExecutionProvider",
            "DmlExecutionProvider",
            "CPUExecutionProvider",
        ]
        provider = next((item for item in preference if item in available), None)
        if provider is None:
            raise RuntimeError("ONNX Runtime did not report an available execution provider")

    selected = [provider]
    if provider != "CPUExecutionProvider" and "CPUExecutionProvider" in available:
        selected.append("CPUExecutionProvider")
    return selected


EXECUTION_PROVIDERS = select_execution_providers()
ACTIVE_PROVIDERS = EXECUTION_PROVIDERS.copy()
modules.globals.execution_providers = EXECUTION_PROVIDERS
modules.globals.execution_threads = int(os.getenv("DLC_EXECUTION_THREADS", "1"))
modules.globals.frame_processors = ["face_swapper"]
modules.globals.many_faces = False
modules.globals.enable_interpolation = False
modules.globals.sharpness = 0.22

from modules.face_analyser import get_face_analyser, get_one_face  # noqa: E402
from modules.processors.frame.face_swapper import (  # noqa: E402
    get_face_swapper,
    process_frame,
)


ROOT = Path(__file__).resolve().parent
MAX_UPLOAD_BYTES = 12 * 1024 * 1024
MAX_FRAME_BYTES = 4 * 1024 * 1024

source_face = None
source_lock = Lock()
inference_lock = Lock()


def decode_image(payload: bytes):
    if not payload:
        return None
    return cv2.imdecode(np.frombuffer(payload, dtype=np.uint8), cv2.IMREAD_COLOR)


def install_source(payload: bytes) -> dict:
    global source_face
    image = decode_image(payload)
    if image is None:
        raise ValueError("无法解码图片")
    face = get_one_face(image)
    if face is None:
        raise ValueError("图片中没有检测到清晰的人脸")
    with source_lock:
        source_face = face
    return {"ok": True, "width": int(image.shape[1]), "height": int(image.shape[0])}


def swap_jpeg(payload: bytes, quality: int = 82) -> tuple[bytes, float]:
    frame = decode_image(payload)
    if frame is None:
        raise ValueError("无法解码摄像头帧")
    with source_lock:
        face = source_face
    if face is None:
        raise ValueError("请先上传源人脸")

    started = time.perf_counter()
    with inference_lock:
        output = process_frame(face, frame)
    elapsed_ms = (time.perf_counter() - started) * 1000
    ok, encoded = cv2.imencode(".jpg", output, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise ValueError("输出帧编码失败")
    return encoded.tobytes(), elapsed_ms


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global ACTIVE_PROVIDERS
    await asyncio.to_thread(get_face_analyser)
    swapper = await asyncio.to_thread(get_face_swapper)
    if swapper is None:
        raise RuntimeError("换脸模型加载失败")
    session = getattr(swapper, "session", None)
    if session is not None and hasattr(session, "get_providers"):
        ACTIVE_PROVIDERS = list(session.get_providers())
    required = os.getenv("DLC_REQUIRE_ACCELERATOR", "0") == "1"
    requested = EXECUTION_PROVIDERS[0]
    if required and requested == "CPUExecutionProvider":
        raise RuntimeError("DLC_REQUIRE_ACCELERATOR=1，但只选择到了 CPU")
    if required and requested not in ACTIVE_PROVIDERS:
        raise RuntimeError(
            f"请求的 {requested} 已回退；实际 Provider：{ACTIVE_PROVIDERS}"
        )
    yield


app = FastAPI(title="Deep Live Cam Web", lifespan=lifespan)


@app.get("/")
async def index():
    return FileResponse(ROOT / "index.html")


@app.get("/api/health")
async def health():
    with source_lock:
        ready = source_face is not None
    return {
        "ok": True,
        "source_ready": ready,
        "provider": ACTIVE_PROVIDERS[0],
        "providers": ACTIVE_PROVIDERS,
        "requested_providers": EXECUTION_PROVIDERS,
        "transport": "websocket-jpeg",
    }


@app.post("/api/source")
async def upload_source(request: Request):
    payload = await request.body()
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "源图片不能超过 12MB")
    try:
        return await asyncio.to_thread(install_source, payload)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.websocket("/ws")
async def websocket_frames(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            payload = await websocket.receive_bytes()
            if len(payload) > MAX_FRAME_BYTES:
                await websocket.close(code=1009, reason="frame too large")
                return
            try:
                encoded, elapsed_ms = await asyncio.to_thread(swap_jpeg, payload)
                await websocket.send_bytes(encoded)
                await websocket.send_json({"inference_ms": round(elapsed_ms, 1)})
            except ValueError as exc:
                await websocket.send_json({"error": str(exc)})
    except WebSocketDisconnect:
        return
