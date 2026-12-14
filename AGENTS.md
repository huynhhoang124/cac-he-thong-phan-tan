# AGENTS.md: TrustMesh, Sổ điểm DS, thực hành 02

Demo cho sách Distributed Systems, bản 4, mục 9.4–9.7 (trust, authorization, monitoring). Gồm 3 node FastAPI, khóa Ed25519 và audit hash chain. Repo còn có app "Sổ điểm DS" và một bài lab RabbitMQ/UDP multicast riêng.

## Quy tắc chung
- Trả lời và viết tài liệu bằng tiếng Việt. Commit message viết tiếng Anh (theo các commit gần đây).
- Đọc `PLAN.md` / `PLAN_SODIEM.md` trước khi làm. Sửa xong chạy `python -m pytest -q`.

## Stack
Python 3.12, FastAPI, uvicorn, httpx, cryptography, pydantic, pytest. Docker Compose, script PowerShell, dashboard JS tĩnh.

## Thư mục
- `demo/`: lõi TrustMesh (`crypto`, `trust`, `authz`, `monitor`, `node`, `main`, `scenarios`) và `static/`.
- `sodiem/`: app sổ điểm độc lập, chứa bản sao các module lõi và `gradebook.py`. Có README riêng.
- `tests/`: `test_api.py`, `test_core.py`, `test_sodiem.py`.
- `docs/`: kịch bản demo và hỏi đáp (`.md`, kèm bản `.docx`).
- `thuc-hanh-02/`: bài lab riêng, có README, compose, requirements và test riêng.
- `output/`, `.build/`, `tmp/`: thư mục sinh ra.

## Lệnh
```powershell
python -m pip install -r requirements.txt
python -m pytest -q
.\run-local.ps1        # TrustMesh, cổng 8001-8003, khóa trong .data/
.\run-sodiem.ps1       # Sổ điểm, cổng 9001-9003, khóa trong .data-sodiem/
```
Docker trên Windows: BuildKit lỗi với đường dẫn có dấu. Chạy `subst T: "C:\Các hệ thống phân tán"`, rồi từ `T:\` chạy `docker compose -p trustmesh up --build -d`.

## Cẩn thận
- `.data*/` chứa khóa định danh của các node: không xóa.
- `/admin/reset` và `/peer/*` cố ý không có xác thực vì chỉ dùng cho demo. Đừng "sửa" trừ khi được yêu cầu.
- Sửa module lõi trong `demo/` thì xem có cần cập nhật bản sao trong `sodiem/` không.
- Nhánh mặc định là `master`. Repo không có CI.
