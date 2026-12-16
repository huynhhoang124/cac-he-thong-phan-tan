"""Sổ điểm DS: một node. API người dùng nằm ở gradebook.py; ở đây chỉ có phần giữa các node."""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager, suppress
import os
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import gradebook, node, labs
from .node import NODE_ID, audit, detector, firewall, identity, keyring

WEB_ORIGINS = [f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (9001, 9002, 9003)]
STATIC = Path(__file__).parent / "static"
# Lưu lượng nội bộ giữa các node đã có chữ ký; gateway chỉ lọc lưu lượng từ client.
UNFILTERED = ("/peer/", "/identity", "/health", "/status", "/static/")


async def periodic_sync():
    while True:
        await asyncio.sleep(5)
        try:
            await gradebook.sync_from_peers()
        except Exception:
            logging.exception("Đồng bộ thất bại, sẽ thử lại ở chu kỳ sau")


@asynccontextmanager
async def lifespan(app):
    gradebook.restore(os.getenv("DATA_DIR"))
    await gradebook.sync_from_peers()
    task = asyncio.create_task(periodic_sync())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="Sổ điểm DS", version="1.1.0", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=os.getenv(
    "ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(","))
app.mount("/static", StaticFiles(directory=STATIC), name="static")
node.bind(app)


@app.middleware("http")
async def gateway(request: Request, call_next):
    path = request.url.path
    hop = request.headers.get("x-hop")
    request.state.peer = bool(hop) and await node.is_peer(hop)
    if hop and not request.state.peer:
        return JSONResponse({"detail": "x-hop không có chữ ký hợp lệ của node trong cluster"}, status_code=401)
    if path.startswith(("/status", "/peer/state")) and not request.state.peer:
        return JSONResponse({"detail": "Chỉ node trong cluster được đọc"}, status_code=403)
    # Giữ kênh quản trị để có thể bật lại ngay cả khi mọi nút đều bị tắt mô phỏng.
    if gradebook.simulated_down and (path.startswith("/peer/") or path in {"/health", "/status"}
            or path.startswith("/app/") and path not in {"/app/login", "/app/me", "/app/admin", "/app/admin/simulation"}):
        return JSONResponse({"node_id": NODE_ID, "simulated": True, "status": "offline",
                             "detail": f"{NODE_ID} đang tắt mô phỏng. Hãy chọn nút khác."}, status_code=503)
    if path != "/" and not path.startswith(UNFILTERED) and not request.state.peer:
        source = request.client.host if request.client else "unknown"
        blocked = firewall.admit(source, int(request.headers.get("content-length") or 0))
        if blocked:
            return JSONResponse({"detail": f"Quá nhiều yêu cầu: {blocked[1]}"}, status_code=blocked[0])
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; connect-src 'self' " + " ".join(WEB_ORIGINS)
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


# Bọc cả phản hồi 503 để tab ở nút khác nhận biết trạng thái mô phỏng.
app.add_middleware(CORSMiddleware, allow_origins=WEB_ORIGINS, allow_methods=["GET", "POST", "PUT"],
                   allow_headers=["Authorization", "Content-Type"])


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "node_id": NODE_ID, "time": time.time()}


@app.get("/identity")
async def get_identity():
    return {"node_id": NODE_ID, "public_key": identity.public_key, "fingerprint": identity.fingerprint}


@app.get("/status")
async def status():
    return {
        "node_id": NODE_ID,
        "fingerprint": identity.fingerprint,
        "keyring": keyring.members(),
        "audit": audit.verify(),
        "audit_tail": audit.tail(8),
        "incidents": list(detector.incidents.values()),
        "alerts": len(detector.alerts),
        "storage": "SQLite" if gradebook.database else "RAM",
        "last_sync": gradebook.last_sync,
        "sync_count": gradebook.sync_count,
        "peer_count": len(node.PEERS),
        "grades_version": gradebook.book["version"],
        "tickets": sum(node.caps.check(c).allowed for c in gradebook.book["tickets"]),
        "revoked": len(node.caps.revoked),
        "last_alerts": detector.alerts[-6:],
    }


@app.post("/peer/alert")
async def peer_alert(signed: dict):
    payload = signed.get("payload") or {}
    reporter = str(payload.get("reporter", ""))
    if reporter == NODE_ID:
        raise HTTPException(400, "không nhận cảnh báo mang tên chính mình từ bên ngoài")
    await node.ensure_key(reporter)
    try:
        result = detector.accept(signed)
    except (ValueError, KeyError, TypeError) as exc:
        audit.append("alert_rejected", {"claimed_reporter": reporter, "reason": str(exc)})
        raise HTTPException(400, f"Từ chối cảnh báo: {exc}") from exc
    audit.append("peer_alert", {"reporter": reporter, "source": result["source"], "confirmed": result["confirmed"]})
    return {**result, "node_id": NODE_ID}


app.include_router(gradebook.router)
app.include_router(labs.router)
