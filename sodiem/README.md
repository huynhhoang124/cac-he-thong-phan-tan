# Sổ điểm DS

**Thực hành cuối kỳ • Sổ điểm DS** — [40 bước bấm demo](../output/demo-thuc-hanh/Tung_buoc_bam_demo.pdf) · [Lời thuyết trình](../output/demo-thuc-hanh/Huong_dan_thuyet_trinh.pdf) · [Bản Word và cách chạy](../output/demo-thuc-hanh/)

Phần mềm quản lý điểm môn Hệ phân tán, chạy trên 3 node TrustMesh. Người dùng đăng nhập, xem và sửa điểm, chia sẻ quyền. Bảo mật nằm bên dưới: phiên có chữ ký, phân quyền nhiều mô hình, sensor cộng tác, nhật ký hash chain, dữ liệu nhân bản có ký.

## Chạy

```powershell
.\run-sodiem.ps1
```

Mỗi cổng là một node: 9001 = node-a, 9002 = node-b, 9003 = node-c. Node nào tự xử lý request nó nhận; điểm và vé được ký rồi nhân bản sang node khác. Kịch bản demo: `docs/KICH_BAN_SODIEM.md`.

| Tài khoản | Mật khẩu | Vai trò |
|---|---|---|
| alice | alice123 | Giảng viên môn DS: xem, sửa, chia sẻ |
| bob | bob123 | Sinh viên, trợ giảng: cần được chia sẻ |
| carol | carol123 | Sinh viên |
| mallory | mallory123 | Khách |
| root | root123 | Quản trị hệ thống: trang Quản trị |

Đổi mật khẩu bằng biến môi trường `PW_ALICE`, `PW_BOB`, ...

## Trả lời câu hỏi demo bằng app

| Câu | Làm gì | Thấy gì |
|---|---|---|
| 1. Ba node độc lập | Đăng nhập `root`, tab Quản trị. Mở `/health`, `/identity` ở 9001–9003 | Mỗi node có khóa ký riêng, nhật ký, số liệu riêng. Tên node hiện trên thanh trên cùng của từng cổng |
| 2. Alice được, Mallory bị chặn | Cổng 9001: `alice`, rồi `mallory` bấm Tải lại 2 lần | Alice thấy bảng (ABAC). Mallory: "MAC: nhãn public < confidential". Vai trò lấy từ directory theo phiên đã ký; sửa phiên để thành admin → 401 |
| 3. Thu hẹp quyền | 9001 `alice` chia sẻ Xem + Sửa cho Bob, bật "chia sẻ tiếp". 9002 `bob` chia sẻ Xem + Xóa cho Carol, rồi chỉ Xem. 9003 `carol` xem | Lần đầu bị chặn: "không được mở rộng quyền: delete". Carol xem được, sửa bị chặn |
| 4. Vé đánh cắp/giả | Carol "Sao chép vé". 9003 `mallory` dán vào "Mở bảng điểm bằng vé": nguyên vé, sửa `subject`, sửa `node` | Lần lượt: vé cấp cho carol; chữ ký không khớp khóa node-b; khóa 'mallory-laptop' không thuộc cluster |
| 5. Cảnh báo và sự cố | 9001 `root`, tab Quản trị | Sau câu 2 chỉ node-a cảnh báo, chưa có sự cố. Sau câu 4 node-c cũng báo: sự cố AIDS do node-a, node-c |
| 6. Sửa nhật ký | Quản trị → "Diễn tập: sửa một bản ghi" ở một node | Node đó báo "đứt tại #i", bản ghi bị sửa tô đỏ; 2 node kia vẫn hợp lệ |
| 7. Tắt một node | Đóng cửa sổ PowerShell của node-b. 9003 `bob` chia sẻ cho Carol | node-c nhận phần ủy quyền; ghi điểm báo node-b "không phản hồi"; Quản trị hiện node-b mất. Mở lại bằng lệnh trong `run-sodiem.ps1`, khóa cũ giữ ở `.data-sodiem\` |

## Mô phỏng tắt và bật nút trên web

1. Mở cổng 9001 bằng root, cổng 9002 bằng Alice. Kiểm tra dòng xử lý bởi node-b ở bảng điểm.
2. Tại 9001 chọn Tắt node-b. Trang quản trị còn 2/3 nút. Tab Alice tự chọn A nếu A hoạt động, vẫn giữ phiên và địa chỉ trang 9002.
3. Sửa điểm trong tab Alice. Bật lại B từ trang quản trị, kiểm tra phiên bản B. Chọn Về nút ban đầu trong tab Alice, đối chiếu điểm và lịch sử.

Trình duyệt kiểm tra ba cổng 9001–9003 trên localhost hoặc 127.0.0.1 mỗi 3 giây. Khi nút đang dùng lỗi, tab chọn một nút còn phục vụ. Có thể quay về nút gốc khi nút đó hoạt động lại. Nếu cả cụm ngừng phục vụ, tab báo mất kết nối và tiếp tục kiểm tra. Khi tiến trình gốc đã dừng thật, cần giữ tab đang mở. Nếu tải lại trang từ đầu, hãy mở cổng còn chạy. Nếu mất kết nối giữa lúc lưu, kiểm tra kết quả trước khi gửi lại để tránh ghi trùng.

Mô phỏng chặn dịch vụ điểm, chia sẻ quyền, trao đổi dữ liệu và đồng bộ nền. Tiến trình vẫn chạy để root có thể phục hồi từ bất kỳ nút nào. Khi dịch vụ thực sự dừng, nút hiện mất kết nối và cần khởi động lại bên ngoài web. Nút Tạm dừng cập nhật chỉ dừng làm mới màn hình.

## Bảng điểm chi tiết

Chọn Chi tiết để xem hoặc sửa điểm theo quyền của tài khoản. Mã DS-001 đến DS-004 và điểm thành phần ban đầu là dữ liệu minh họa. Công thức mẫu gồm 10% chuyên cần, 30% giữa kỳ và 60% cuối kỳ, làm tròn tổng đến một chữ số thập phân. Nhập trực tiếp điểm tổng sẽ thay thế bộ điểm thành phần. CSV chỉ gồm sinh viên đang hiển thị.

Bản cập nhật có chữ ký chứa điểm thành phần và tối đa 5 lần sửa gần nhất của từng sinh viên kể từ khi nâng cấp. Lịch sử đi theo bản ghi thắng khi có xung đột. Đây là lịch sử của bản ghi hiện hành, không phải nhật ký đầy đủ của mọi nút.

## Mã nguồn

| File | Vai trò |
|---|---|
| `gradebook.py` | Đăng nhập, phân quyền, chia sẻ, dùng vé tự trình, nhân bản `/peer/grade`, `/peer/ticket`, diễn tập |
| `main.py` | Gateway (firewall), `/health`, `/identity`, `/status`, nhận cảnh báo từ peer |
| `crypto.py`, `trust.py`, `authz.py`, `monitor.py`, `node.py` | Lõi TrustMesh (bản sao từ `demo/`) |
| `static/` | Giao diện |

Test:
- `python -m pytest tests/test_sodiem.py`: một node, không cần chạy cluster.
- `python -m sodiem.check_demo`: kiểm 7 câu hỏi demo trên cluster đang chạy (khởi động lại trước cho dữ liệu sạch; câu 7 tự tắt rồi bật lại node-b).

## Kiểm tra phục hồi trên cụm riêng

Chạy `python -m sodiem.check_isolated` từ thư mục gốc với mật khẩu thử nghiệm mặc định. Lệnh mở ba tiến trình trên các cổng tạm, dừng B, ghi tại A, đọc tại C rồi bật B và kiểm tra lại điểm. Sau đó bài thử tắt cả cụm, kiểm tra phục hồi điểm từ SQLite và kiểm tra B tự nhận điểm mới khi A kết nối lại. Cụm tạm dùng thư mục khóa riêng và tự đóng khi kết thúc.

Các nút giữ bản cập nhật có chữ ký mới nhất của từng sinh viên. Khi khởi động lại, nút hợp nhất các bản cập nhật xác minh được từ các nút còn sống. Cần chạy cùng phiên bản phần mềm trên cả cụm. Nếu nút ký đang tắt và nút nhận chưa biết khóa công khai của nó, bản ghi đó chưa thể khôi phục. Mỗi vòng đồng bộ cách lần hoàn tất trước 5 giây. Trang Quản trị hiển thị số nút phản hồi và thời điểm nhận trạng thái gần nhất.

## Giới hạn

Khi chạy bằng run-sodiem.ps1, mỗi nút lưu điểm trong .data-sodiem/<node>.sqlite3. Giữ cả khóa PEM và tệp SQLite khi khởi động lại. Nếu không đặt DATA_DIR, ứng dụng chỉ dùng RAM. Khi có DATA_DIR, mỗi nút lưu cả vé chia sẻ, lệnh thu hồi, cảnh báo, sự cố và nhật ký vào SQLite. Bộ đếm từ chối tạm thời được đặt lại khi khởi động. Nếu hai bản ghi cùng phiên bản, hệ thống chọn theo mã nút rồi chữ ký. Đây là quy tắc phân xử cố định, không xác định thời gian ghi thực tế. Không TLS; request giữa các node ký bằng khóa node (header `x-hop`, hạn 30 giây, phát lại được trong 30 giây đó). Chưa chịu lỗi Byzantine (cần n ≥ 3k+1).

## Bốn bài thử mở rộng

1. Tại A, đăng nhập alice, chọn Bob, tích Xem và Cho phép chia sẻ tiếp rồi bấm Chia sẻ. Tại B, bob chia sẻ Xem cho Carol. Tại C, carol bấm Tải lại để kiểm tra. Alice chọn Thu hồi trong mục Bạn đã chia sẻ và xác nhận. Bob và Carol bấm Tải lại. Cả vé đã sao chép cũng bị chặn. Quyền độc lập khác vẫn có hiệu lực. Nút mất liên lạc có thể dùng quyền cũ cho đến khi đồng bộ lệnh thu hồi.
2. Tại A, đăng nhập root, chọn Xung đột điểm. Nhập 10 ở A, 9 ở B. Bấm Ghi độc lập rồi Đồng bộ bản thử. Hai nút ký hai cập nhật cùng phiên bản cho bản thử Bob. Ba nút xác minh và so sánh theo cùng quy tắc với điểm thật (phiên bản, mã nút, chữ ký). Kết quả là 9 từ B. Bài thử không ngắt mạng hoặc ghi đè sổ thật.
3. Chọn Đánh giá IDS, bấm Chạy đánh giá. Ngưỡng 3 cho TP 3, FP 1, FN 1, TN 3. Precision = TP/(TP+FP), Recall = TP/(TP+FN). Thử ngưỡng 7 để xem trường hợp không có dự đoán dương. Tám tình huống mẫu chỉ minh họa bộ phát hiện bất thường cục bộ.
4. Chọn Nhật ký & cảnh báo rồi chọn từng nút trên sơ đồ. Tạo cảnh báo bằng mallory tại A và C. Khởi động lại với cùng DATA_DIR và khóa để đối chiếu. Màn hình chỉ hiện 6 cảnh báo gần nhất, bộ nhớ giữ 40 và SQLite lưu lịch sử. Diễn tập sửa nhật ký để lại dấu vết sau khởi động lại. Tap_thu.cmd dùng thư mục tạm mới mỗi lượt nên chỉ dùng để tập trong phiên.
