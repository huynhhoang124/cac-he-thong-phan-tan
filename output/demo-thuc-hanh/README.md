# Demo cuối kỳ • Sổ điểm phân tán

| Tài liệu | PDF | Word |
|---|---|---|
| 40 bước bấm, 5 trang | [Xem hướng dẫn](Tung_buoc_bam_demo.pdf) | [Chỉnh sửa](Tung_buoc_bam_demo.docx) |
| Lời nói, giải thích và hỏi đáp, 14 trang | [Xem kịch bản](Huong_dan_thuyet_trinh.pdf) | [Chỉnh sửa](Huong_dan_thuyet_trinh.docx) |

## Mở một lượt tập

Trong thư mục gốc của bản sao dự án trên Windows, chuẩn bị môi trường nếu chưa có.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\output\demo-thuc-hanh\Tap_thu.cmd
```

Giữ nguyên cấu trúc thư mục khi chạy. Nếu đã có cụm trên 9001–9003, mở các trang hiện tại. Trình tập không dừng dịch vụ đang chiếm cổng.

Trong cửa sổ tập, gõ **R rồi Enter** để chạy lại ba tiến trình với cùng khóa và dữ liệu tạm. Nhấn **Enter khi dòng nhập trống** để kết thúc và bỏ dữ liệu thử. Không diễn tập sửa nhật ký trên dữ liệu cần giữ.

## Thứ tự trình bày

- Bước 1–7. Kiểm tra cụm, sửa điểm tại B và đọc ở C.
- Bước 8–14. Cấp quyền từ Alice qua Bob đến Carol. Thử cấp vượt quyền.
- Bước 15–21. Tắt B, chờ chuyển sang A, ghi điểm Erin, kiểm tra C rồi bật B.
- Bước 22–27. Thu hồi vé gốc. Thử xung đột điểm trên hai bản độc lập.
- Bước 28–35. Ghép cảnh báo của A và C, đo Precision và Recall trên tám tình huống mẫu.
- Bước 36–40. Kiểm tra dấu vết sửa nhật ký và phục hồi dữ liệu sau khi dừng cả cụm.

Video 07:09 của phiên bản trước chưa có bốn phần mở rộng. Dùng hai tài liệu trên cho buổi trình bày hiện tại.
