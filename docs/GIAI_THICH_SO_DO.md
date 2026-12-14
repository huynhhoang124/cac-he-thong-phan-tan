# Giải thích sơ đồ: Kiến trúc bảo mật phân tán TrustMesh

Sơ đồ tóm tắt mục 9.4–9.7 trong một node. Ý chính: **mỗi node tự kiểm quyền, tự ghi bằng chứng, và phối hợp với node khác để giám sát**. Node A, B, C có cùng cấu trúc này.

## Đường đi của một yêu cầu

Đọc sơ đồ từ trái sang phải:

1. **Client** gửi yêu cầu gồm: ai (chủ thể), làm gì (thao tác), với cái gì (tài nguyên), có thể kèm vé có chữ ký.
2. **Firewall** lọc trước: giới hạn tần suất (60 yêu cầu/10 giây) và kích thước (64 KB). Chặn spam, không hiểu quyền.
3. **Authorization** quyết định cho hay không.
4. **Quyết định truy cập** trả về cho phép hoặc từ chối.
5. Cùng lúc, quyết định được ghi vào **Audit chain** và đưa cho **Sensor cục bộ**.
6. Sensor nghi ngờ thì gửi cảnh báo có chữ ký cho **các node còn lại**. **CIDS** gom cảnh báo từ nhiều node để xác nhận sự cố.

## Từng khối

**9.4 Trust (nền tảng tin cậy):** nằm trên cùng vì mọi khối khác dựa vào nó.
- Mỗi node có khóa Ed25519. Keyring "ghim" khóa của peer sau lần học đầu.
- Chữ ký dùng để kiểm vé (capability) và cảnh báo.
- Cluster đóng: khóa lạ bị từ chối.
- Chữ ký xác nhận **ai gửi**, không bảo đảm **nội dung đúng**.

**9.6 Firewall:** lớp ngoài cùng, lọc theo nguồn, tần suất, kích thước. Chưa đủ, vì kẻ xấu gửi yêu cầu hợp lệ vẫn đi qua.

**9.5 Authorization:** trái tim của node.
- Reference monitor: mọi yêu cầu đều phải qua đây, không có đường vòng.
- Xét các mô hình MAC (nhãn bảo mật), DAC (chủ sở hữu cấp quyền), RBAC (vai trò), ABAC (thuộc tính).
- Hoặc kiểm vé capability và chuỗi ủy quyền: vé con không vượt quyền vé cha.

**Quyết định truy cập:** cho phép hoặc từ chối. Không có luật nào cho phép thì từ chối (mặc định an toàn).

**9.4 Audit chain:** ghi mọi quyết định và cảnh báo. Mỗi bản ghi chứa hash SHA-256 của bản trước, nên sửa một bản là chuỗi đứt. Phát hiện được sửa, nhưng không chống được việc viết lại cả chuỗi.

**9.6 Sensor cục bộ:** IDS của riêng node.
- SIDS: nhận diện mẫu tấn công đã biết.
- AIDS: phát hiện bất thường, ví dụ bị từ chối nhiều lần liên tiếp.
- Mỗi cảnh báo được ký bằng Ed25519 trước khi gửi.

**9.6 CIDS:** IDS cộng tác. Kiểm chữ ký cảnh báo nhận được, ghép theo cùng loại và cùng nguồn. Chỉ khi **≥ 2 node khác nhau** cùng báo mới xác nhận sự cố. Lý do: một node có thể bị chiếm và báo sai.

**Các node còn lại:** cùng cấu trúc, trao đổi qua HTTP. Mũi tên "gửi cảnh báo" và "nhận cảnh báo" là chỗ các node phối hợp.

**9.7 Kết luận:** ba lớp phối hợp: Tin cậy (trust), Kiểm quyền (authorization), Giám sát (monitoring).

## Gắn với demo Sổ điểm DS

| Khối trên sơ đồ | Thấy ở bước demo |
|---|---|
| Trust, khóa Ed25519 | Bước 1: `/identity`, fingerprint khác nhau |
| Authorization MAC, ABAC | Bước 2: Alice được xem, Mallory bị chặn |
| Capability, chuỗi ủy quyền | Bước 3: Bob không cấp được Xóa cho Carol |
| Trust: khóa lạ bị từ chối | Bước 4: vé `mallory-laptop` bị chặn |
| Sensor, CIDS | Bước 5: sự cố báo bởi node-a và node-c |
| Audit chain | Bước 5: diễn tập sửa nhật ký, chuỗi đứt |
| Các node còn lại | Bước 6: tắt node-b, node-c vẫn làm thay |

## Phạm vi

Dòng cuối sơ đồ nói rõ giới hạn:
- Demo **mô phỏng** quyết định truy cập.
- Mỗi node giữ audit riêng, không đồng bộ nhật ký.
- Quorum cảnh báo (≥ 2 node) **không phải** đồng thuận Byzantine: hệ chịu được node chết, chưa chịu được node nói dối (cần n ≥ 3k + 1).
