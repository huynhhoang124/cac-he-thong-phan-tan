"""Sổ điểm DS: API người dùng.

- Đăng nhập: node kiểm mật khẩu rồi ký phiên (Ed25519). Node nào trong cluster cũng tự kiểm được phiên.
- Mỗi node (mỗi cổng) tự xử lý yêu cầu nó nhận, không hỏi node khác; node chết thì dùng cổng node khác.
- Quyền: directory (ABAC/MAC/...) trước, không được thì thử các quyền được chia sẻ (capability).
- Mỗi quyết định ghi audit và đưa cho sensor; cảnh báo chỉ thành sự cố khi ≥2 node cùng báo.
- Điểm và quyền chia sẻ được ký rồi nhân bản sang peer; peer kiểm chữ ký trước khi ghi.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
from decimal import Decimal, ROUND_HALF_UP
import hmac
import json
import os
import time
import sqlite3
from pathlib import Path
from contextlib import closing
from typing import Literal

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from . import node
from .authz import SUBJECTS, evaluate
from .crypto import verify
from .node import NODE_ID, PEERS, audit, caps, identity, keyring

router = APIRouter()

RESOURCE = "grades-ds"
SESSION_TTL = 8 * 3600
SEED = {"bob": 7.5, "carol": 8.0, "dave": 6.5, "erin": 9.0}
# Dữ liệu minh họa, khớp điểm tổng ban đầu của lớp DS.
SAMPLE_PARTS = {"bob": [9, 8, 7], "carol": [8, 8, 8], "dave": [8, 7, 6], "erin": [9, 9, 9]}
PROFILES = {
    "alice": ("Alice", "Giảng viên môn DS"),
    "bob": ("Bob", "Sinh viên, trợ giảng"),
    "carol": ("Carol", "Sinh viên"),
    "mallory": ("Mallory", "Khách"),
    "root": ("Quản trị", "Quản trị hệ thống"),
}
_SALT = b"sodiem-ds"
# Tài khoản thử nghiệm (xem README). Chỉ giữ hash trong bộ nhớ.
_PASSWORDS = {u: hashlib.pbkdf2_hmac("sha256", os.getenv(f"PW_{u.upper()}", f"{u}123").encode(), _SALT, 100_000)
              for u in PROFILES}

book: dict = {}


database: Path | None = None
last_sync: float | None = None
sync_count = 0
simulated_down = False
sync_lock = asyncio.Lock()


def apply_grade(update: dict) -> None:
    payload = update["payload"]
    student = payload["student"]
    book["updates"][student] = update
    book["grades"][student] = payload["score"]
    book["version"] = max(book["version"], payload["version"])


def save_grade(update: dict) -> None:
    # Ghi thành công xuống đĩa trước khi công bố bản mới trong bộ nhớ.
    if database is not None:
        student = update["payload"]["student"]
        record = identity.signed({"grade_update": update})
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("INSERT OR REPLACE INTO grades VALUES (?, ?)", (student, json.dumps(record)))
    apply_grade(update)


def persist(kind: str, k: str, value: dict) -> None:
    if database is None:
        return
    if kind == "ticket":
        origin = value["payload"]["node"]
        value = {"ticket": value, "public_key": keyring.key_of(origin)}
    body = identity.signed({"kind": kind, "key": k, "data": value})
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("INSERT OR REPLACE INTO journal VALUES (?, ?, ?)", (kind, k, json.dumps(body)))


def restore(directory: str | None) -> None:
    global database, last_sync, sync_count
    reset()
    audit.persist = node.detector.persist = None
    audit.clear()
    node.detector.reset()
    last_sync, sync_count = None, 0
    database = Path(directory) / f"{NODE_ID}.sqlite3" if directory else None
    if database is None:
        return
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS journal (kind TEXT, k TEXT, body TEXT, PRIMARY KEY(kind,k))")
        records = []
        for kind, k, raw in db.execute("SELECT kind,k,body FROM journal ORDER BY rowid"):
            signed = json.loads(raw)
            body = signed["payload"]
            if (body["kind"] != kind or body["key"] != k or
                    not verify(identity.public_key, body, signed["signature"])):
                raise ValueError(f"Nhật ký sai chữ ký tại {kind}/{k}")
            value = body["data"]
            if kind == "audit":
                records.append(value)
            elif kind == "alert":
                node.detector.restore_alert(value)
            elif kind == "incident":
                node.detector.incidents[k] = value
            elif kind == "revoked":
                caps.revoked[k] = value
            elif kind == "ticket":
                ticket = value["ticket"]
                origin = ticket["payload"]["node"]
                if origin in node.nodes() and keyring.learn(origin, value["public_key"]):
                    book["tickets"].append(ticket)
        audit.restore(records)
        audit.persist = node.detector.persist = persist
        db.execute("CREATE TABLE IF NOT EXISTS grades (student TEXT PRIMARY KEY, record TEXT NOT NULL)")
        for student, raw in db.execute("SELECT student, record FROM grades"):
            record = json.loads(raw)
            update = record["payload"]["grade_update"]
            if (not verify(identity.public_key, record["payload"], record["signature"])
                    or update["payload"]["student"] != student):
                raise ValueError(f"Bản ghi không hợp lệ: {student}")
            apply_grade(update)


def reset() -> None:
    caps.revoked.clear()
    book.update(grades=dict(SEED), version=0, tickets=[], updates={})


reset()

# ---------------- phiên đăng nhập ----------------


def make_token(user: str) -> str:
    signed = identity.signed({"user": user, "exp": int(time.time()) + SESSION_TTL, "node": NODE_ID})
    return base64.urlsafe_b64encode(json.dumps(signed).encode()).decode()


async def session_user(authorization: str) -> str:
    try:
        signed = json.loads(base64.urlsafe_b64decode(authorization.removeprefix("Bearer ").encode()))
        p, sig = signed["payload"], signed["signature"]
        await node.ensure_key(str(p["node"]))
        key = keyring.key_of(str(p["node"]))
        if key and verify(key, p, sig) and p["exp"] > time.time() and p["user"] in PROFILES:
            return p["user"]
    except (ValueError, KeyError, TypeError):
        pass
    raise HTTPException(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn")


# shortcut: sensor gom theo "user@ip" vì khi chạy thử mọi người dùng chung 127.0.0.1; IDS thật gom theo IP/thiết bị.
def client_ip(request: Request) -> str:
    if request.state.peer:  # x-hop đã được gateway kiểm chữ ký
        return request.headers.get("x-client", "unknown")
    return request.client.host if request.client else "unknown"


# ---------------- quyết định truy cập ----------------


def granted(user: str, action: str) -> tuple[bool, str]:
    """Không ghi log: dùng để giao diện biết nên hiện nút nào."""
    if evaluate(user, RESOURCE, action).allowed:
        return True, "directory"
    for cap in book["tickets"]:
        if caps.check(cap, user, RESOURCE, action).allowed:
            return True, f"chia sẻ bởi {cap['payload']['issuer']}"
    return False, ""


async def decide(user: str, action: str, ip: str, path: str = "/grades-ds", ticket: dict | None = None) -> dict:
    """ticket: vé người dùng tự trình (dán vào), chỉ xét vé đó; không có thì xét directory rồi vé đã lưu."""
    if ticket is not None:
        await node.ensure_key(str((ticket.get("payload") or {}).get("node", "")))
        d = caps.check(ticket, user, RESOURCE, action)
    else:
        d = evaluate(user, RESOURCE, action)
    if not d.allowed and ticket is None:
        for cap in book["tickets"]:
            if cap["payload"]["subject"] != user:
                continue
            d = caps.check(cap, user, RESOURCE, action)  # lý do từ chối của vé cũng có ích cho người dùng
            if d.allowed:
                break
    audit.append("access", {"subject": user, "resource": RESOURCE, "action": action,
                            "allowed": d.allowed, "model": d.model})
    await node.sense({"source": f"{user}@{ip}", "actor": user, "path": path, "decision": "allowed" if d.allowed else "denied"})
    return d.dict()


def denied(d: dict) -> HTTPException:
    return HTTPException(403, f"Bạn không có quyền này ({d['model']}: {d['reason']})")


# ---------------- API ----------------


class Login(BaseModel):
    user: str = Field(max_length=64)
    password: str = Field(max_length=128)


class Score(BaseModel):
    score: float | None = Field(default=None, ge=0, le=10)
    parts: tuple[float, float, float] | None = None

    def total(self) -> float:
        if self.parts is None and self.score is not None:
            return round(self.score, 1)
        if self.score is not None or self.parts is None or any(
            not 0 <= x <= 10 or round(x, 1) != x for x in self.parts
        ):
            raise HTTPException(422, "Cần ba điểm từ 0 đến 10, tối đa một chữ số thập phân.")
        total = sum(Decimal(str(x)) * w for x, w in zip(self.parts, (1, 3, 6))) / 10
        return float(total.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


class Share(BaseModel):
    to: str = Field(max_length=64)
    actions: list[Literal["read", "write", "delete"]] = Field(min_length=1)
    minutes: int = Field(60, ge=1, le=60 * 24)
    may_delegate: bool = False


def profile(user: str) -> dict:
    name, title = PROFILES[user]
    can = {a: granted(user, a)[0] for a in ("read", "write")}
    return {"user": user, "name": name, "title": title, "admin": SUBJECTS[user]["role"] == "admin",
            "can_read": can["read"], "can_write": can["write"],
            "can_share": can["read"] and (evaluate(user, RESOURCE, "read").allowed or any(
                c["payload"]["subject"] == user and c["payload"]["may_delegate"] for c in book["tickets"]
                if caps.check(c, user).allowed)),
            "node": NODE_ID}


@router.post("/app/login")
async def login(req: Login, request: Request):
    if simulated_down and req.user != "root":
        raise HTTPException(503, f"{NODE_ID} đang tắt mô phỏng. Hãy chọn nút khác.")
    expected = _PASSWORDS.get(req.user)
    given = hashlib.pbkdf2_hmac("sha256", req.password.encode(), _SALT, 100_000)
    ok = expected is not None and hmac.compare_digest(expected, given)
    audit.append("login", {"subject": req.user, "allowed": ok})
    await node.sense({"source": f"{req.user}@{client_ip(request)}", "actor": req.user, "path": "/login",
                      "decision": "allowed" if ok else "denied"})
    if not ok:
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu")
    return {"token": make_token(req.user), "profile": profile(req.user)}


@router.get("/app/me")
async def me(request: Request, authorization: str = Header("")):
    return profile(await session_user(authorization))


def grade_view(via: str) -> dict:
    details = {}
    for i, student in enumerate(SEED, 1):
        update = book["updates"].get(student)
        payload = update["payload"] if update else {}
        details[student] = {
            "code": f"DS-{i:03}",
            "parts": payload.get("parts") if update else SAMPLE_PARTS[student],
            "history": payload.get("history", []),
            "version": payload.get("version", 0),
        }
    return {"grades": book["grades"], "details": details, "version": book["version"], "node": NODE_ID, "via": via}


@router.get("/app/grades")
async def grades(request: Request, authorization: str = Header("")):
    user = await session_user(authorization)
    d = await decide(user, "read", client_ip(request))
    if not d["allowed"]:
        raise denied(d)
    return grade_view(d["model"])


class Presented(BaseModel):
    ticket: dict


@router.post("/app/grades/ticket")
async def grades_by_ticket(req: Presented, request: Request, authorization: str = Header("")):
    """Mở bảng điểm bằng vé tự trình. Node kiểm khóa ký, chữ ký, hạn, người nhận, resource, action."""
    user = await session_user(authorization)
    d = await decide(user, "read", client_ip(request), "/grades-ds/ticket", ticket=req.ticket)
    if not d["allowed"]:
        raise denied(d)
    return grade_view(d["model"])


@router.put("/app/grades/{student}")
async def set_grade(student: str, req: Score, request: Request, authorization: str = Header("")):
    user = await session_user(authorization)
    if student not in book["grades"]:
        raise HTTPException(404, "Không có sinh viên này trong sổ")
    d = await decide(user, "write", client_ip(request), f"/grades-ds/{student}")
    if not d["allowed"]:
        raise denied(d)
    total = req.total()
    previous = book["updates"].get(student, {}).get("payload", {})
    change = {"by": user, "node": NODE_ID, "at": time.time(), "before": book["grades"][student],
              "after": total, "parts": req.parts}
    update = identity.signed({"student": student, "score": total, "parts": req.parts,
                              "history": [change, *previous.get("history", [])[:4]],
                              "version": book["version"] + 1, "by": user, "node": NODE_ID})
    save_grade(update)
    audit.append("grade_written", {"student": student, "score": book["grades"][student], "by": user})
    replies = await node.call_many(list(PEERS), "POST", "/peer/grade", update)
    return {"grades": book["grades"], "version": book["version"], "node": NODE_ID,
            "replicas": {n: ("bỏ qua" if data.get("ignored") else "ok") if c == 200 else "không phản hồi"
                         for n, (c, data) in replies.items()}}


@router.get("/app/shares")
async def shares(request: Request, authorization: str = Header("")):
    user = await session_user(authorization)
    live = [c for c in book["tickets"] if caps.check(c).allowed]
    view = lambda c: {k: c["payload"][k] for k in ("id", "issuer", "subject", "actions", "expires", "may_delegate", "depth", "node")}
    return {"received": [{**view(c), "ticket": c} for c in live if c["payload"]["subject"] == user],
            "given": [view(c) for c in live if c["payload"]["issuer"] == user], "node": NODE_ID}


@router.post("/app/shares")
async def share(req: Share, request: Request, authorization: str = Header("")):
    user = await session_user(authorization)
    if req.to not in PROFILES or req.to == user:
        raise HTTPException(400, "Người nhận không hợp lệ")
    try:
        if all(evaluate(user, RESOURCE, a).allowed for a in req.actions):
            cap = caps.issue(user, req.to, RESOURCE, req.actions, req.minutes * 60, req.may_delegate)
        else:
            parent = next((c for c in book["tickets"] if c["payload"]["subject"] == user
                           and c["payload"]["may_delegate"] and caps.check(c, user).allowed), None)
            if parent is None:
                raise PermissionError("bạn không có quyền này để chia sẻ")
            cap = caps.delegate(parent, user, req.to, req.actions, req.minutes * 60, req.may_delegate)
    except PermissionError as exc:
        raise HTTPException(403, f"Không chia sẻ được: {exc}") from exc
    persist("ticket", cap["payload"]["id"], cap)
    book["tickets"].append(cap)
    audit.append("share", {k: cap["payload"][k] for k in ("issuer", "subject", "actions", "depth")})
    await node.call_many(list(PEERS), "POST", "/peer/ticket", cap)
    return {"ok": True, "node": NODE_ID}


@router.get("/app/admin")
async def admin(request: Request, authorization: str = Header("")):
    user = await session_user(authorization)
    if SUBJECTS[user]["role"] != "admin":
        raise HTTPException(403, "Chỉ quản trị hệ thống xem được trang này")
    results = await node.call_many(node.nodes(), "GET", "/status", headers=node.hop_header())
    return {"node": NODE_ID, "nodes": [{"reachable": True, **data} if code == 200 else {"node_id": n, "reachable": False, "simulated": code == 503 and data.get("simulated") is True}
                                       for n, (code, data) in results.items()]}


class Drill(BaseModel):
    node: str = Field(max_length=32)


class Simulation(Drill):
    offline: bool


@router.post("/app/admin/simulation")
async def simulation(req: Simulation, authorization: str = Header("")):
    global simulated_down, sync_count, last_sync
    user = await session_user(authorization)
    if SUBJECTS[user]["role"] != "admin":
        raise HTTPException(403, "Chỉ quản trị viên được mô phỏng sự cố")
    if req.node != NODE_ID:
        if req.node not in PEERS:
            raise HTTPException(404, "Nút không thuộc cụm")
        code, data = await node.call(req.node, "POST", "/app/admin/simulation", json=req.model_dump(),
                                     headers={"authorization": authorization, **node.hop_header()})
        if code != 200:
            raise HTTPException(code or 503, data.get("detail", "Không kết nối được nút"))
        return data
    async with sync_lock:
        before = book["version"]
        if simulated_down != req.offline:
            simulated_down = req.offline
            sync_count, last_sync = 0, None
            audit.append("simulation_offline" if req.offline else "simulation_online", {"subject": user})
            if not req.offline:
                await pull_updates()
        return {"node": NODE_ID, "offline": simulated_down, "before": before,
                "version": book["version"], "peers": sync_count}


@router.post("/app/admin/tamper")
async def drill_tamper(req: Drill, authorization: str = Header("")):
    """Diễn tập: giả sử kẻ tấn công chiếm một node và sửa nhật ký mà không tính lại hash."""
    user = await session_user(authorization)
    if SUBJECTS[user]["role"] != "admin":
        raise HTTPException(403, "Chỉ quản trị hệ thống được diễn tập")
    if req.node != NODE_ID:
        if req.node not in PEERS:
            raise HTTPException(404, f"không có node {req.node}")
        code, data = await node.call(req.node, "POST", "/app/admin/tamper", json=req.model_dump(),
                                     headers={"authorization": authorization, **node.hop_header()})
        if code is None:
            raise HTTPException(503, f"{req.node} không phản hồi")
        if code != 200:
            raise HTTPException(code, data.get("detail", f"{req.node} trả {code}"))
        return data
    records = audit.tail(500)
    if not records:
        raise HTTPException(404, f"{NODE_ID} chưa có bản ghi nào")
    target = next((r for r in reversed(records) if r["event"] in ("access", "login") and not r["data"].get("allowed")), records[-1])
    audit.tamper(target["index"])
    return {"node": NODE_ID, "index": target["index"], "event": target["event"], "verification": audit.verify()}


# ---------------- nhân bản giữa các node ----------------


@router.post("/peer/grade")
async def peer_grade(signed: dict):
    p = signed.get("payload") or {}
    origin = str(p.get("node", ""))
    await node.ensure_key(origin)
    key = keyring.key_of(origin)
    if key is None or not verify(key, p, str(signed.get("signature", ""))) or p.get("student") not in book["grades"]:
        audit.append("grade_rejected", {"claimed_node": origin, "student": p.get("student")})
        raise HTTPException(400, f"bản cập nhật không có chữ ký hợp lệ của node trong cluster ({origin})")
    # So sánh riêng từng sinh viên. Khi trùng bộ đếm, mọi node chọn cùng một nguồn.
    current = book["updates"].get(p["student"])
    stamp = grade_rank(signed)
    if stamp <= (grade_rank(current) if current else (0, "", "")):
        audit.append("grade_stale", {"student": p["student"], "version": p["version"], "from": origin})
        return {"node_id": NODE_ID, "version": book["version"], "ignored": True}
    save_grade(signed)
    audit.append("grade_replicated", {"student": p["student"], "score": p["score"], "from": origin})
    return {"node_id": NODE_ID, "version": book["version"]}


@router.post("/peer/ticket")
async def peer_ticket(cap: dict):
    await node.ensure_key(str((cap.get("payload") or {}).get("node", "")))
    d = caps.check(cap)
    if not d.allowed:
        audit.append("ticket_rejected", {"reason": d.reason})
        raise HTTPException(400, f"Từ chối quyền chia sẻ: {d.reason}")
    if cap not in book["tickets"]:
        persist("ticket", cap["payload"]["id"], cap)
        book["tickets"].append(cap)
    return {"node_id": NODE_ID}


@router.get("/peer/state")
async def peer_state():
    """Chỉ peer gọi được (gateway kiểm x-hop): node vừa khởi động lại dùng để bắt kịp."""
    return {"revocations": list(caps.revoked.values()), "updates": list(book["updates"].values()), "version": book["version"], "tickets": book["tickets"]}


async def sync_from_peers() -> None:
    async with sync_lock:
        if not simulated_down:
            await pull_updates()


async def pull_updates() -> None:
    global last_sync, sync_count
    results = await node.call_many(list(PEERS), "GET", "/peer/state", headers=node.hop_header())
    states = [d for c, d in results.values() if c == 200]
    sync_count = len(states)
    for st in states:
        for revocation in st.get("revocations", []):
            try:
                await receive_revocation(revocation)
            except HTTPException:
                continue
    for st in states:
        for update in st.get("updates", []):
            if book["updates"].get(update["payload"]["student"]) == update:
                continue
            try:
                await peer_grade(update)
            except HTTPException:
                continue
        for cap in st["tickets"]:
            await node.ensure_key(str(cap["payload"]["node"]))
            if cap not in book["tickets"] and caps.check(cap).allowed:  # chỉ nhận vé có chữ ký hợp lệ
                persist("ticket", cap["payload"]["id"], cap)
                book["tickets"].append(cap)
    if states and last_sync is None:
        audit.append("rejoined", {"version": book["version"], "tickets": len(book["tickets"])})
    if states:
        last_sync = time.time()


def grade_rank(signed: dict) -> tuple[int, str, str]:
    p = signed["payload"]
    return int(p["version"]), p["node"], signed["signature"]


@router.post("/peer/revocation")
async def receive_revocation(signed: dict):
    p = signed.get("payload") or {}
    if not isinstance(p, dict) or p.get("kind") != "revoke" or not isinstance(p.get("id"), str):
        raise HTTPException(400, "Lệnh thu hồi không hợp lệ")
    if caps.revoked.get(p["id"]) == signed:
        return {"ok": True}
    origin = str(p.get("node", ""))
    await node.ensure_key(origin)
    key = keyring.key_of(origin)
    if not key or not verify(key, p, str(signed.get("signature", ""))):
        raise HTTPException(400, "Sai chữ ký lệnh thu hồi")
    if p["id"] not in caps.revoked:
        persist("revoked", p["id"], signed)
        caps.revoked[p["id"]] = signed
        audit.append("share_revoked", {"issuer": p["issuer"], "ticket": p["id"]})
    return {"ok": True}


@router.post("/app/shares/{ticket_id}/revoke")
async def revoke(ticket_id: str, authorization: str = Header("")):
    user = await session_user(authorization)
    cap = next((c for c in book["tickets"] if c["payload"]["id"] == ticket_id), None)
    if not cap or cap["payload"]["issuer"] != user:
        raise HTTPException(403, "Chỉ người cấp vé được thu hồi")
    signed = identity.signed({"kind": "revoke", "id": ticket_id, "issuer": user, "node": NODE_ID})
    await receive_revocation(signed)
    replies = await node.call_many(list(PEERS), "POST", "/peer/revocation", signed)
    return {"pending": [k for k, (code, _) in replies.items() if code != 200]}
