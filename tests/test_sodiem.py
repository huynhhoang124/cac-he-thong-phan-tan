"""Sổ điểm DS trên một node đơn: đăng nhập, phân quyền, chia sẻ, diễn tập nhật ký."""
import base64
import json

import pytest
from fastapi.testclient import TestClient

from sodiem import gradebook
from sodiem.main import app
from sodiem.node import audit, detector, identity

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset():
    gradebook.node.firewall.reset()
    gradebook.reset()
    audit.clear()
    detector.reset()


def login(user, password=None):
    r = client.post("/app/login", json={"user": user, "password": password or f"{user}123"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_wrong_password_rejected():
    assert client.post("/app/login", json={"user": "alice", "password": "x"}).status_code == 401


def test_teacher_reads_and_writes():
    h = login("alice")
    assert client.get("/app/grades", headers=h).json()["grades"]["bob"] == 7.5
    r = client.put("/app/grades/bob", json={"score": 9}, headers=h)
    assert r.status_code == 200 and r.json()["version"] == 1


def test_guest_blocked_by_mac_and_forged_session_rejected():
    h = login("mallory")
    r = client.get("/app/grades", headers=h)
    assert r.status_code == 403 and "MAC" in r.json()["detail"]
    signed = json.loads(base64.urlsafe_b64decode(h["Authorization"][7:]))
    signed["payload"]["user"] = "root"
    forged = "Bearer " + base64.urlsafe_b64encode(json.dumps(signed).encode()).decode()
    assert client.get("/app/grades", headers={"Authorization": forged}).status_code == 401


def test_share_chain_attenuates():
    a, b, c = login("alice"), login("bob"), login("carol")
    assert client.get("/app/grades", headers=b).status_code == 403
    assert client.post("/app/shares", headers=a, json={"to": "bob", "actions": ["read", "write"], "may_delegate": True}).status_code == 200
    assert client.get("/app/grades", headers=b).json()["via"] == "capability"
    r = client.post("/app/shares", headers=b, json={"to": "carol", "actions": ["read", "delete"]})
    assert r.status_code == 403 and "mở rộng" in r.json()["detail"]
    assert client.post("/app/shares", headers=b, json={"to": "carol", "actions": ["read"]}).status_code == 200
    assert client.get("/app/grades", headers=c).status_code == 200
    assert client.put("/app/grades/carol", headers=c, json={"score": 10}).status_code == 403


def test_repeated_denials_raise_local_alert():
    h = login("mallory")
    for _ in range(3):
        client.get("/app/grades", headers=h)
    assert any(a["kind"] == "AIDS" for a in detector.alerts)


def test_peer_grade_requires_valid_signature():
    good = identity.signed({"student": "bob", "score": 5.0, "version": 3, "by": "alice", "node": identity.node_id})
    forged = {**good, "payload": {**good["payload"], "score": 10.0}}
    assert client.post("/peer/grade", json=forged).status_code == 400
    assert client.post("/peer/grade", json=good).status_code == 200


def test_admin_only_and_tamper_drill_breaks_chain():
    assert client.get("/app/admin", headers=login("alice")).status_code == 403
    root = login("root")
    assert client.get("/app/admin", headers=root).json()["nodes"][0]["audit"]["valid"]
    r = client.post("/app/admin/tamper", headers=root, json={"node": identity.node_id})
    assert r.json()["verification"]["valid"] is False


def test_forged_hop_header_rejected_and_status_private():
    r = client.post("/app/login", json={"user": "mallory", "password": "x"}, headers={"x-hop": "1", "x-client": "1.2.3.4"})
    assert r.status_code == 401
    assert client.get("/status").status_code == 403
    assert client.get("/peer/state").status_code == 403
    from sodiem.node import hop_header
    assert client.get("/status", headers=hop_header()).status_code == 200


def test_replayed_old_update_cannot_roll_back():
    new = identity.signed({"student": "bob", "score": 9.0, "version": 2, "by": "alice", "node": identity.node_id})
    old = identity.signed({"student": "bob", "score": 1.0, "version": 1, "by": "alice", "node": identity.node_id})
    client.post("/peer/grade", json=new)
    assert client.post("/peer/grade", json=old).json()["ignored"] is True
    assert gradebook.book["grades"]["bob"] == 9.0


def test_cau4_modified_ticket_signature_mismatch():
    from sodiem.node import caps
    cap = caps.issue("alice", "carol", "grades-ds", ["read"], 600)
    stolen = {**cap, "payload": {**cap["payload"], "subject": "mallory", "actions": ["read", "write"]}}
    r = client.post("/peer/ticket", json=stolen)
    assert r.status_code == 400 and "chữ ký không khớp" in r.json()["detail"]


def test_cau4_presented_tickets_three_checks():
    a, c, m = login("alice"), login("carol"), login("mallory")
    client.post("/app/shares", headers=a, json={"to": "carol", "actions": ["read"]})
    cap = client.get("/app/shares", headers=c).json()["received"][0]["ticket"]
    assert client.post("/app/grades/ticket", headers=c, json={"ticket": cap}).status_code == 200
    stolen = client.post("/app/grades/ticket", headers=m, json={"ticket": cap})
    assert stolen.status_code == 403 and "không phải mallory" in stolen.json()["detail"]
    edited = {**cap, "payload": {**cap["payload"], "subject": "mallory"}}
    assert "chữ ký không khớp" in client.post("/app/grades/ticket", headers=m, json={"ticket": edited}).json()["detail"]
    forged = {**edited, "payload": {**edited["payload"], "node": "mallory-laptop"}}
    assert "không thuộc cluster" in client.post("/app/grades/ticket", headers=m, json={"ticket": forged}).json()["detail"]
    assert any(x["kind"] == "AIDS" and x["source"].startswith("mallory@") for x in detector.alerts)


def test_reordered_updates_for_different_students():
    for student, version in [("bob", 3), ("erin", 2)]:
        msg = identity.signed({"student": student, "score": 6, "version": version, "node": identity.node_id})
        assert client.post("/peer/grade", json=msg).status_code == 200
    assert gradebook.book["grades"]["erin"] == gradebook.book["grades"]["bob"] == 6
    assert gradebook.book["version"] == 3
    assert client.post("/peer/grade", json=msg).json()["ignored"]


def test_equal_versions_converge():
    messages = [identity.signed({"student": "bob", "score": score, "version": 1, "node": identity.node_id})
                for score in [4, 8]]
    scores = []
    for order in [messages, messages[::-1]]:
        gradebook.reset()
        for msg in order:
            client.post("/peer/grade", json=msg).raise_for_status()
        scores.append(gradebook.book["grades"]["bob"])
    assert scores[0] == scores[1]


def test_rejoin_merges_signed_records(monkeypatch):
    import asyncio

    async def replies(*args, **kwargs):
        return {student: (200, {"updates": [identity.signed({"student": student, "score": 6,
                "version": version, "node": identity.node_id})], "tickets": []})
                for student, version in [("bob", 3), ("erin", 2)]}

    monkeypatch.setattr(gradebook.node, "call_many", replies)
    asyncio.run(gradebook.sync_from_peers())
    assert gradebook.book["grades"]["bob"] == gradebook.book["grades"]["erin"] == 6


def test_sqlite_replica_restart(tmp_path, monkeypatch):
    monkeypatch.setattr(gradebook, "database", None)
    gradebook.restore(str(tmp_path))
    update = identity.signed({"student": "bob", "score": 8, "version": 4, "node": identity.node_id})
    client.post("/peer/grade", json=update).raise_for_status()
    gradebook.restore(str(tmp_path))
    assert gradebook.book["updates"]["bob"] == update
    assert gradebook.book["version"] == 4
    assert gradebook.book["grades"]["bob"] == 8


def test_weighted_grades_and_history():
    h = login("alice")
    url = "/app/grades/bob"
    for parts in [[10, 7], [-1, 5, 8], [5, 7, 11], [1.05, 2, 3]]:
        assert client.put(url, headers=h, json={"parts": parts}).status_code == 422
    assert client.put(url, headers=h, json={"parts": [9.5, 8, 7]}).status_code == 200
    data = client.get("/app/grades", headers=h).json()
    assert data["grades"]["bob"] == 7.6
    assert data["details"]["bob"]["parts"] == [9.5, 8, 7]
    assert data["details"]["bob"]["history"][0]["before"] == 7.5
    client.put(url, headers=h, json={"score": 6}).raise_for_status()
    detail = client.get("/app/grades", headers=h).json()["details"]["bob"]
    assert detail["parts"] is None
    assert len(detail["history"]) == 2


def test_simulation_requires_admin_and_allows_local_recovery(monkeypatch):
    monkeypatch.setattr(gradebook, "simulated_down", False)
    h = login("root")
    alice = login("alice")
    url = "/app/admin/simulation"
    body = {"node": identity.node_id, "offline": True}
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, json=body, headers=alice).status_code == 403
    assert client.post(url, json=body, headers=h).json()["offline"]
    assert client.get("/health").status_code == 503
    assert client.put("/app/grades/bob", headers=alice, json={"score": 9}).status_code == 503
    assert client.post("/peer/grade", json={}).status_code == 503
    assert client.get("/app/admin", headers=h).json()["nodes"][0]["simulated"]
    body["offline"] = False
    assert not client.post(url, json=body, headers=login("root")).json()["offline"]
    assert client.get("/app/grades", headers=alice).status_code == 200


def test_cluster_ui_origins():
    headers = {"Origin": "http://localhost:9002", "Access-Control-Request-Method": "PUT",
               "Access-Control-Request-Headers": "authorization,content-type"}
    r = client.options("/app/grades/bob", headers=headers)
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == headers["Origin"]
    headers["Origin"] = "http://localhost:9999"
    assert client.options("/app/grades/bob", headers=headers).status_code == 400


def test_revocation_cascades_to_copied_ticket_and_survives_restart(tmp_path):
    gradebook.restore(str(tmp_path))
    try:
        a, b, c = login("alice"), login("bob"), login("carol")
        grant = {"to": "bob", "actions": ["read"], "may_delegate": True}
        client.post("/app/shares", headers=a, json=grant).raise_for_status()
        client.post("/app/shares", headers=b, json={"to": "carol", "actions": ["read"]}).raise_for_status()
        old = client.get("/app/shares", headers=c).json()["received"][0]["ticket"]
        parent = client.get("/app/shares", headers=a).json()["given"][0]["id"]
        path = f"/app/shares/{parent}/revoke"
        assert client.post(path, headers=b).status_code == 403
        assert client.get("/app/grades", headers=c).status_code == 200
        client.post(path, headers=a).raise_for_status()
        gradebook.restore(str(tmp_path))
        for user in (b, c):
            assert client.get("/app/grades", headers=user).status_code == 403
        assert client.post("/app/grades/ticket", headers=c, json={"ticket": old}).status_code == 403
        client.post("/app/shares", headers=a, json=grant).raise_for_status()
        assert client.get("/app/grades", headers=b).status_code == 200
        assert client.get("/app/grades", headers=c).status_code == 403
    finally:
        gradebook.restore(None)


def test_monitor_restart_keeps_alert_and_tamper_evidence(tmp_path):
    gradebook.restore(str(tmp_path))
    try:
        guest = login("mallory")
        for _ in range(3):
            client.get("/app/grades", headers=guest)
        before = detector.alerts.copy()
        assert before and audit.verify()["valid"]
        audit.tamper(0)
        gradebook.restore(str(tmp_path))
        assert audit.verify()["broken_at"] == 0
        assert detector.alerts == before
    finally:
        gradebook.restore(None)


def test_ids_experiment_is_isolated():
    url = "/app/admin/evaluate"
    assert client.post(url, headers=login("alice"), json={}).status_code == 403
    h = login("root")
    r = client.post(url, headers=h, json={}).json()
    assert r["counts"] == {"TP": 3, "FP": 1, "TN": 3, "FN": 1}
    assert r["precision"] == r["recall"] == .75
    assert client.post(url, headers=h, json={"threshold": 7}).json()["precision"] is None
    assert not detector.alerts and detector.threshold == 3


def test_trial_cannot_modify_real_grades():
    data = {"trial": "sample", "version": 9, "score": 8}
    url = "/app/admin/branch"
    assert client.post(url, headers=login("alice"), json=data).status_code == 403
    signed = client.post(url, headers=login("root"), json=data).json()
    assert signed["payload"]["score"] == 8
    assert client.post("/peer/grade", json=signed).status_code == 400
    assert gradebook.book["grades"] == gradebook.SEED
