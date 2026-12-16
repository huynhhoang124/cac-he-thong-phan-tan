"""Mở ba tiến trình thử trong cùng một thư mục tạm cho đến khi kết thúc lượt tập."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parents[2]


def run():
    test = "--test" in sys.argv
    processes = []
    ports = [9001, 9002, 9003]
    if test:
        sockets = [socket.socket() for _ in ports]
        for s in sockets:
            s.bind(("127.0.0.1", 0))
        ports = [s.getsockname()[1] for s in sockets]
        for s in sockets:
            s.close()
    urls = {f"node-{k}": f"http://127.0.0.1:{p}" for k, p in zip("abc", ports)}

    def stop():
        for p in processes:
            if p.poll() is None:
                p.terminate()
        for p in processes:
            p.wait()
        processes.clear()

    def start(directory):
        for name, port in zip(urls, ports):
            peers = ",".join(f"{k}={v}" for k, v in urls.items() if k != name)
            env = dict(os.environ, DATA_DIR=directory, NODE_ID=name, PEERS=peers)
            processes.append(subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "sodiem.main:app", "--port", str(port),
                 "--log-level", "error"], cwd=ROOT, env=env))
        for (name, url), p in zip(urls.items(), processes):
            for _ in range(90):
                if p.poll() is not None:
                    raise RuntimeError(f"Không mở được {name}. Kiểm tra cổng tại {url}.")
                try:
                    with urllib.request.urlopen(url + "/health", timeout=1) as response:
                        if json.load(response)["node_id"] == name:
                            break
                except OSError:
                    pass
                time.sleep(.2)
            else:
                raise RuntimeError(f"{name} chưa sẵn sàng")
        print("Ba nút đã sẵn sàng.", flush=True)

    for port in ports:
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                print(f"Cổng {port} đang bận. Cụm hiện tại vẫn chạy. Chỉ mở lượt tập mới khi đủ ba cổng trống.")
                return 1
    with tempfile.TemporaryDirectory(prefix="SoDiem-") as directory:
        try:
            start(directory)
            if test:
                stop()
                start(directory)
                return 0
            for url in urls.values():
                webbrowser.open_new_tab(url)
            while True:
                cmd = input("R rồi Enter để khởi động lại và giữ dữ liệu. Enter để kết thúc, bỏ dữ liệu thử. ").strip()
                if not cmd:
                    break
                if cmd.lower() == "r":
                    stop()
                    start(directory)
        finally:
            stop()
    return 0


if __name__ == "__main__":
    sys.exit(run())
