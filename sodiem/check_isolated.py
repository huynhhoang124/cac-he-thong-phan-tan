"""Kiểm thử cụm riêng trên loopback, chỉ dừng tiến trình do bài kiểm thử tạo."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from . import check_demo as demo


def main():
    processes = {}
    with TemporaryDirectory() as tmp:
        demo.ROOT = Path(tmp)
        with socket.socket() as a, socket.socket() as b, socket.socket() as c:
            for name, sock in zip(demo.PORTS, (a, b, c)):
                sock.bind(("127.0.0.1", 0))
                demo.PORTS[name] = sock.getsockname()[1]
                demo.BASES[name] = f"http://127.0.0.1:{demo.PORTS[name]}"
        demo.A, demo.B, demo.C = demo.BASES.values()

        def start(name):
            peers = ",".join(f"{k}={v}" for k, v in demo.BASES.items() if k != name)
            env = {**os.environ, "NODE_ID": name, "DATA_DIR": str(demo.ROOT / ".data-sodiem"), "PEERS": peers}
            proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "sodiem.main:app",
                                     "--port", str(demo.PORTS[name]), "--log-level", "error"], env=env)
            processes[name] = proc
            for _ in range(80):
                if proc.poll() is not None:
                    break
                try:
                    if httpx.get(demo.BASES[name] + "/health", timeout=1).json()["node_id"] == name:
                        return
                except httpx.HTTPError:
                    time.sleep(0.2)
            raise RuntimeError(name)

        def stop_node(name):
            proc = processes.pop(name)
            proc.terminate()
            proc.wait(timeout=10)

        def recovery_check():
            root = demo.login("root")
            alice = demo.login("alice")
            path = "/app/admin/simulation"
            toggle = lambda down: demo.send("POST", path, root, {"node": "node-b", "offline": down})
            toggle(True).raise_for_status()
            demo.check("Tắt mô phỏng B, quản trị phân biệt được với lỗi tiến trình",
                       demo.admin(root)["node-b"]["simulated"] and demo.get("/app/grades", alice, demo.B).status_code == 503)
            w = demo.send("PUT", "/app/grades/dave", alice, {"score": 7.8}, demo.C)
            demo.check("C ghi khi B bị ngắt, A vẫn nhận", w.json()["replicas"]["node-b"] != "ok"
                       and demo.get("/app/grades", alice, demo.A).json()["grades"]["dave"] == 7.8)
            time.sleep(6)
            resumed = toggle(False).json()
            demo.check("B bỏ qua đồng bộ khi tắt và bắt kịp khi bật",
                       resumed["before"] < resumed["version"] and
                       demo.get("/app/grades", alice, demo.B).json()["grades"]["dave"] == 7.8)
            print("Câu 8. Tắt toàn cụm và đồng bộ sau khi kết nối trở lại")
            for name in list(processes):
                stop_node(name)
            start("node-a")
            alice = demo.login("alice")
            a = demo.get("/app/grades", alice).json()
            demo.check("A tự phục hồi từ SQLite khi B, C tắt", a["grades"]["erin"] == 5.5)
            demo.send("PUT", "/app/grades/erin", alice, {"score": 8.5}).raise_for_status()
            stop_node("node-a")
            start("node-b")
            bob_node = demo.login("alice", demo.B)
            def read_b():
                return demo.get("/app/grades", bob_node, demo.B).json()["grades"]["erin"]
            demo.check("B phục hồi bản sao cũ từ ổ đĩa", read_b() == 5.5)
            start("node-a")
            deadline = time.monotonic() + 24
            while time.monotonic() < deadline and read_b() != 8.5:
                time.sleep(0.5)
            demo.check("B tự nhận điểm mới từ A mà không khởi động lại", read_b() == 8.5)

            response = demo.send("PUT", "/app/grades/bob", alice, {"parts": [9.5, 8, 7]}, demo.A)
            response.raise_for_status()
            data = demo.get("/app/grades", bob_node, demo.B).json()
            detail = data["details"]["bob"]
            demo.check("B nhận đủ điểm thành phần, tổng kết và lịch sử từ A",
                       data["grades"]["bob"] == 7.6 and detail["parts"] == [9.5, 8, 7]
                       and detail["history"][0]["node"] == "node-a")

        try:
            for name in demo.PORTS:
                start(name)
            demo.node_b = lambda stop: stop_node("node-b") if stop else start("node-b")
            demo.main(recovery_check)
        finally:
            for name in list(processes):
                stop_node(name)


if __name__ == "__main__":
    main()
