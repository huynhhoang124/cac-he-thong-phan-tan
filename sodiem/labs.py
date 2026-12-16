"""Thực nghiệm quản trị, dùng dữ liệu tách khỏi sổ điểm và cảm biến đang chạy."""
import asyncio
import secrets

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from . import gradebook as gb, node
from .crypto import verify
from .monitor import Detector

router = APIRouter()


async def require_admin(auth):
    if gb.SUBJECTS[await gb.session_user(auth)]["role"] != "admin":
        raise HTTPException(403, "Cần quyền quản trị")


class Scores(BaseModel):
    a: float = Field(ge=0, le=10)
    b: float = Field(ge=0, le=10)


class Branch(BaseModel):
    trial: str
    version: int = Field(gt=0)
    score: float = Field(ge=0, le=10)


@router.post("/app/admin/branch")
async def branch(req: Branch, authorization: str = Header("")):
    await require_admin(authorization)
    # JSON.stringify của trình duyệt chuyển 9.0 thành 9. Chuẩn hóa trước khi ký.
    score = int(req.score) if req.score.is_integer() else req.score
    return node.identity.signed({"trial": req.trial, "version": req.version, "score": score,
                                 "kind": "trial", "node": node.NODE_ID, "student": "bob-demo"})


async def remote(target, route, body, auth):
    code, data = await node.call(target, "POST", "/app/admin/" + route, body,
                                 headers={"authorization": auth, **node.hop_header()})
    if code == 400:
        raise HTTPException(400, data.get("detail", "Bản thử không hợp lệ"))
    if code != 200:
        raise HTTPException(503, f"Không thể thử trên {target}. Hãy bật đủ ba nút.")
    return data


@router.post("/app/admin/conflict")
async def conflict(req: Scores, authorization: str = Header("")):
    await require_admin(authorization)
    if req.a == req.b:
        raise HTTPException(400, "Chọn hai điểm khác nhau để tạo xung đột.")
    trial = secrets.token_hex(12)
    version = gb.book["version"] + 1
    branches = await asyncio.gather(*(remote(k, "branch", {"trial": trial, "version": version,
                      "score": score}, authorization) for k, score in [("node-a", req.a), ("node-b", req.b)]))
    return {"branches": branches}


class Merge(BaseModel):
    branches: list[dict] = Field(min_length=2, max_length=2)


@router.post("/app/admin/resolve")
async def resolve(req: Merge, authorization: str = Header("")):
    await require_admin(authorization)
    for source, signed in zip(("node-a", "node-b"), req.branches):
        await node.ensure_key(source)
        key = node.keyring.key_of(source)
        p = signed.get("payload")
        if (not key or not isinstance(p, dict) or p.get("node") != source or p.get("kind") != "trial"
                or not verify(key, p, str(signed.get("signature", "")))):
            raise HTTPException(400, "Bản thử sai chữ ký")
    a, b = [s["payload"] for s in req.branches]
    if a["trial"] != b["trial"] or a["version"] != b["version"]:
        raise HTTPException(400, "Hai cập nhật khác lượt thử")
    order = req.branches[::-1] if node.NODE_ID == "node-b" else req.branches
    winner = max(order, key=gb.grade_rank)["payload"]
    return {"node": node.NODE_ID, "score": winner["score"], "source": winner["node"]}


@router.post("/app/admin/merge")
async def merge(req: Merge, authorization: str = Header("")):
    await require_admin(authorization)
    results = await asyncio.gather(*(remote(k, "resolve", req.model_dump(), authorization)
                                     for k in ("node-a", "node-b", "node-c")))
    return {"results": results}


# Mỗi mẫu là một chuỗi yêu cầu độc lập trong cùng cửa sổ thời gian.
CASES = [
    ("Đọc điểm hợp lệ", False, 0),
    ("Chọn nhầm lớp", False, 1),
    ("Tải lại khi chờ cấp quyền", False, 2),
    ("Trợ giảng thử lại nhiều lần", False, 3),
    ("Thử đọc trái phép hai lần", True, 2),
    ("Thử truy cập lặp lại", True, 3),
    ("Thử sửa điểm ngoài quyền", True, 4),
    ("Truy vấn tự động bị chặn", True, 6),
]


class Evaluation(BaseModel):
    threshold: int = Field(default=3, ge=1, le=7)


@router.post("/app/admin/evaluate")
async def evaluate(req: Evaluation, authorization: str = Header("")):
    await require_admin(authorization)
    counts = dict(TP=0, FP=0, TN=0, FN=0)
    samples = []
    for name, expected, denied in CASES:
        sensor = Detector(node.identity, node.keyring, threshold=req.threshold, window=node.detector.window)
        predicted = False
        for _ in range(max(1, denied)):
            alerts = sensor.observe({"source": "sample", "decision": "denied" if denied else "allowed"})
            predicted |= any(x["payload"]["kind"] == "AIDS" for x in alerts)
        label = ("T" if predicted == expected else "F") + ("P" if predicted else "N")
        counts[label] += 1
        samples.append(dict(name=name, expected=expected, denied=denied, label=label))
    tp, fp, fn = counts["TP"], counts["FP"], counts["FN"]
    return {"counts": counts, "samples": samples, "precision": tp/(tp+fp) if tp+fp else None,
            "recall": tp/(tp+fn), "threshold": req.threshold}
