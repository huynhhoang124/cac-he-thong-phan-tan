# Kịch bản thuyết trình: TrustMesh (Chương 9.4–9.7)

Theo bộ slide `output/slides/ptit/TrustMesh_PTIT.pdf` (22 slide).

Thời lượng: khoảng 15 phút slide + 6 phút demo.

Phân công theo slide 2: **Hùng** nói 9.4 (slide 1–9) và kết luận (slide 21). **Huynh** nói 9.5–9.6 (slide 10–19) và demo (slide 20).

---

## Phần mở đầu

### Slide 1. Bìa (Hùng, 0:20)

"Em chào thầy và các bạn. Nhóm em gồm Vũ Văn Hùng và Hoàng Văn Huynh, trình bày chương 9.4 đến 9.7: Trust, Authorization và Monitoring trong hệ phân tán. Nhóm minh họa bằng hệ TrustMesh do nhóm tự xây dựng."

### Slide 2. Nội dung trình bày (Hùng, 0:40)

"Bài có ba phần. Phần một, Trust: em trình bày lỗi Byzantine, giới hạn 3k cộng 1, tấn công Sybil, hash chain và blockchain. Phần hai, Authorization: Huynh trình bày các mô hình kiểm soát truy cập, capability và ủy quyền. Phần ba, Giám sát: firewall, IDS, cách đánh giá IDS, demo và kết luận.

Câu hỏi xuyên suốt là: khi các node không hoàn toàn tin nhau, hệ thống dựa vào cơ chế nào để cấp quyền và nhận ra tấn công? Câu trả lời đi theo thứ tự: Trust, rồi Authorization, rồi Monitoring."

### Slide 3. Ví dụ xuyên suốt (Hùng, 0:50)

"Cả bài dùng một ví dụ: Mallory muốn sửa bảng điểm môn DS. Bảng điểm nằm trên ba node A, B, C. Mỗi node có khóa Ed25519 riêng, nhật ký riêng và bộ phát hiện xâm nhập riêng.

Có bốn nhân vật. Alice là giảng viên, đọc hợp lệ. Bob được Alice ủy quyền. Carol nhận quyền ủy tiếp từ Bob. Mallory là kẻ tấn công.

Ba lớp bảo vệ tương ứng ba phần của bài. Trust: vé và cảnh báo đều có chữ ký, khóa của peer được ghim. Authorization: MAC và ABAC, vé do node ký, mặc định từ chối. Monitoring: nhật ký hash chain, IDS ở từng node, sự cố cần hai node cùng báo."

---

## Phần 1. Trust, mục 9.4 (Hùng)

### Slide 4. Chọn bằng chứng nào được chấp nhận (1:00)

"Trust trong hệ phân tán là câu hỏi: tin vào bằng chứng nào. Node, đường truyền, phần mềm đều có thể sai hoặc bị chiếm. Vì vậy không tin lời một node, mà tin bằng chứng: chữ ký số, hash, khóa công khai đã biết trước. Nguyên tắc là tin cả nhóm, không tin từng node riêng lẻ.

Mục 9.4 có ba mối đe dọa chính. Node nói dối, gửi giá trị mâu thuẫn cho từng peer: mục 9.4.1. Một kẻ tạo nhiều danh tính giả để chiếm đa số: mục 9.4.2. Kẻ sửa nhật ký để xóa dấu vết: mục 9.4.3.

Trong TrustMesh, mỗi node ghim khóa của peer và tự kiểm chữ ký trên vé và cảnh báo, không hỏi lại node đã ký."

### Slide 5. Byzantine: node có thể nói dối (1:00)

"Có ba mức lỗi, từ nhẹ đến nặng. Crash: node dừng hẳn. Omission: node bỏ sót một số thông điệp. Byzantine là nặng nhất: node gửi giá trị tùy ý. Như hình, nó nói 'đồng ý' với peer 1 và 'từ chối' với peer 2, khiến các node trung thực nhận dữ liệu mâu thuẫn.

Cách chống là nhân bản và biểu quyết đa số, đồng thời ký thông điệp. Khi đã ký, node xấu nói hai điều khác nhau thì có bằng chứng để lộ mâu thuẫn. Ý chính: không tin một node, tin đa số trung thực."

### Slide 6. Giới hạn n ≥ 3k + 1 (1:00)

"Muốn chịu được k node Byzantine, cần ít nhất 3k cộng 1 node. Lý do: mỗi node chỉ chờ được n trừ k phản hồi, vì k node xấu có thể im lặng. Trong số phản hồi nhận được vẫn có thể có k node nói dối. Vậy phần trung thực, n trừ 2k, phải lớn hơn k, nên n lớn hơn 3k.

Theo bảng: chịu 1 node xấu cần 4 node, chịu 2 cần 7.

TrustMesh có 3 node, nên chưa chịu được node Byzantine nào. Nhóm nói rõ giới hạn này. Thay vào đó, nhóm dùng chữ ký và yêu cầu hai node độc lập cùng báo thì cảnh báo mới thành sự cố."

### Slide 7. Sybil: nhiều danh tính giả (0:50)

"Tấn công Sybil: một kẻ tạo nhiều danh tính giả. Như hình, 4 danh tính giả áp đảo 3 node thật, nên thắng biểu quyết và cô lập node trung thực. Nó phá giả định 'mỗi danh tính là một thực thể'.

Có hai hướng chống. Tập trung: CA cấp và ràng buộc danh tính. Phi tập trung: PoW, PoS hoặc reputation, làm cho việc tạo danh tính tốn kém.

TrustMesh là cụm đóng: chỉ khóa đã ghim mới được tham gia. Khóa lạ bị từ chối, nên không tạo danh tính giả được."

### Slide 8. Hash chain và blockchain (1:00)

"Hash chain chống sửa nhật ký lén. Mỗi bản ghi chứa hash của bản ghi trước. Như hình, bản ghi 2 bị sửa điểm từ 8 thành 10, nên hash của nó đổi. Bản ghi 3 vẫn trỏ tới hash cũ, nên chuỗi đứt.

Blockchain là hash chain được nhân bản và đồng thuận giữa nhiều bên, nên phải sửa đồng thời mọi bản sao mới che được.

Giới hạn: hash chain chỉ phát hiện sửa, không ngăn sửa. Vẫn phải tin phần cài đặt và cơ chế đồng thuận.

Trong TrustMesh, khi Mallory sửa nhật ký node-a, chuỗi hash đứt; node-b và node-c vẫn giữ bằng chứng. Phần demo sẽ cho thấy điều này."

### Slide 9. Vì sao bảo mật phân tán khó (0:50)

"Trước khi sang Authorization, em tóm lại vì sao bảo mật phân tán khó. Thứ nhất, không có đồng hồ toàn cục chung. Thứ hai, lỗi từng phần: một node hỏng, phần còn lại vẫn chạy. Thứ ba, mạng có thể trễ, mất hoặc đảo thứ tự thông điệp. Thứ tư, nhiều tiến trình cùng truy cập dữ liệu chung. Thứ năm, không có một cổng kiểm soát duy nhất.

Hệ quả: chính sách phải được thực thi ở từng node. Phần tiếp theo, bạn Huynh trình bày cách mỗi node tự kiểm quyền."

---

## Phần 2. Authorization, mục 9.5 (Huynh)

### Slide 10. Mô hình authorization (1:00)

"Mô hình authorization gồm ba phần. Subject là người dùng hoặc tiến trình, gửi yêu cầu tới object, ở đây là bảng điểm. Ở giữa là reference monitor. Nó làm hai việc: xác thực, tức là ai; và cấp quyền, tức là được làm gì theo chính sách.

Reference monitor phải có ba tính chất. Chống sửa đổi: kẻ tấn công không đổi được nó. Không thể bị bỏ qua: mọi đường truy cập đều đi qua nó. Đủ nhỏ để kiểm chứng. Kèm theo là nguyên tắc mặc định an toàn: không khớp luật nào thì từ chối."

### Slide 11. MAC, DAC, RBAC, ABAC (1:00)

"Có bốn mô hình chính. MAC: nhãn bảo mật do quản trị trung tâm đặt, người dùng không đổi được. DAC: chủ sở hữu tự trao quyền cho người khác. RBAC: quyền gắn với vai trò, người dùng nhận vai trò. ABAC: xét thuộc tính của người dùng, tài nguyên và môi trường.

Đi từ trái sang phải, mô hình từ đơn giản, cứng nhắc đến chi tiết, linh hoạt. ABAC chi tiết nhất, nhưng chính sách phức tạp và khó kiểm tra hơn."

### Slide 12. ABAC trong TrustMesh (1:00)

"Trong TrustMesh, policy engine đối chiếu ba nhóm thuộc tính. Chủ thể: vai trò, khoa, nhãn. Tài nguyên: nhãn, chủ sở hữu. Môi trường: giờ truy cập, node nhận yêu cầu. Thuộc tính phải là thuộc tính đã xác thực, lấy từ server.

Kết quả với ba trường hợp. Alice đúng vai trò giảng viên và đúng khoa, nên ABAC cho đọc. Mallory có nhãn thấp hơn bảng điểm, nên MAC chặn. Nếu Mallory tự khai mình là admin, thuộc tính tự khai bị bỏ qua, vì server chỉ tin thuộc tính đã xác thực."

### Slide 13. ACL và capability (1:00)

"Có hai cách lưu quyền. ACL lưu theo object: bảng điểm giữ danh sách ai được làm gì. Capability lưu theo subject: người dùng giữ bằng chứng quyền, server xác minh.

Vé của TrustMesh là capability có chữ ký. Vé ghi người giữ, thao tác, tài nguyên, thời hạn ngắn và chữ ký Ed25519.

Capability có lợi trong hệ phân tán, vì node nào cũng tự kiểm được. Nhưng cần chống ba thứ: vé bị sửa, vé bị dùng lại, vé quá hạn. Vé đã phát khó thu hồi, nên dùng thời hạn ngắn và danh sách thu hồi."

### Slide 14. Delegation và OAuth (1:00)

"Delegation là cho người khác hành động thay mình mà không đưa mật khẩu. OAuth làm điều này bằng token có phạm vi và thời hạn.

Trong TrustMesh, Alice có quyền gốc đọc và ghi. Node-a ký vé cho Bob quyền đọc, hạn 1 giờ. Bob ủy lại cho Carol quyền đọc, hạn 15 phút. Quy tắc quan trọng: quyền chỉ thu hẹp hoặc giữ nguyên, không bao giờ mở rộng. Node-b và node-c tự kiểm chữ ký.

Cần chặn ba rủi ro: vé bị đánh cắp, vé quá hạn, và mở rộng quyền khi ủy tiếp."

### Slide 15. WAVE và chuỗi delegation (1:00)

"WAVE biểu diễn ủy quyền bằng đồ thị các chứng nhận có chữ ký. Như hình, node-a là gốc tin cậy, ký vé 1 cho Bob. Bob ký vé 2 cho Carol, quyền hẹp hơn. Carol mang vé đến đọc ở node-c.

Bên kiểm duyệt ngược chuỗi từ vé 2 về gốc tin cậy, kiểm từng chữ ký và từng bước thu hẹp quyền. Điểm mạnh: node-c không cần gọi lại node đã cấp vé.

Lưu ý: TrustMesh mới minh họa ý tưởng. Node-c kiểm vé con do node-b ký; vé cha chỉ được tham chiếu bằng hash, chưa kiểm đủ cả chuỗi như WAVE."

---

## Phần 3. Giám sát, mục 9.6 (Huynh)

### Slide 16. Firewall và giám sát (1:00)

"Firewall đặt ở biên, chặn cổng, địa chỉ, giao thức không hợp lệ. Nhưng nó bỏ sót lưu lượng trông bình thường mà ý đồ xấu. Một tài khoản hợp lệ bị chiếm vẫn đi qua firewall như người dùng thường.

Vì vậy cần thêm nhật ký và phát hiện xâm nhập bên trong. Trong TrustMesh, mỗi node tự ghi nhật ký và tự phát hiện. Ý chính: firewall không thay thế được authorization."

### Slide 17. SIDS và AIDS (1:00)

"Có hai loại IDS. SIDS khớp mẫu tấn công đã biết: dễ giải thích, nhưng yếu với tấn công mới chưa có mẫu. AIDS học hành vi bình thường và tìm điểm lệch chuẩn: bắt được tấn công mới, nhưng dễ báo nhầm.

Trong TrustMesh, SIDS nhận ra path traversal bằng mẫu đã biết. AIDS coi việc bị từ chối ba lần liên tiếp là bất thường.

Quan trọng: một cảnh báo chưa phải sự cố. Cần nhiều node cùng báo."

### Slide 18. Collaborative IDS (1:00)

"Mỗi IDS chỉ thấy một phần hệ thống, nên cần IDS cộng tác. Có hai kiến trúc. Tập trung: các sensor gửi về một trung tâm phân tích; chính xác hơn, nhưng dễ nghẽn và là điểm lỗi duy nhất. Phân tán: các nhóm trao đổi với nhau; mở rộng tốt, không có điểm lỗi duy nhất, nhưng khó ghép báo cáo.

TrustMesh theo kiểu phân tán. Cảnh báo có chữ ký được gửi giữa các node, và chỉ khi hai node độc lập cùng báo mới thành sự cố. Cần hai node vì chữ ký chỉ cho biết ai báo, không chứng minh báo đúng."

### Slide 19. Đánh giá IDS (1:00)

"Đánh giá IDS dùng bốn ô. TP là cảnh báo đúng tấn công. FP là báo nhầm. FN là bỏ sót tấn công. TN là nhận đúng hành vi bình thường.

Accuracy bằng TP cộng TN chia tổng số mẫu. Precision bằng TP chia TP cộng FP, tức là trong các cảnh báo có bao nhiêu phần đúng.

Bẫy ở đây là base rate. Khi tấn công hiếm, báo nhầm lấn át. Ví dụ: tấn công chỉ 1 phần trăm, tỉ lệ báo nhầm 5 phần trăm, thì precision chỉ khoảng 17 phần trăm, tức khoảng 6 cảnh báo mới có 1 cảnh báo đúng. Vì vậy cần theo dõi precision, không chỉ đếm số cảnh báo."

---

## Demo và kết luận

### Slide 20. Demo (Huynh, khoảng 6 phút)

"Bây giờ nhóm demo trên phần mềm Sổ điểm DS chạy trên ba node."

Chuyển sang trình duyệt. Làm 6 bước theo `docs/KICH_BAN_SODIEM.docx`. Các ô trên slide ứng với bước demo như sau:

| Ô trên slide | Bước demo |
|---|---|
| (trước ô 1) | Bước 1: 3 node, 3 khóa |
| 1. Ai được đọc bảng điểm? | Bước 2: Alice được, Mallory bị MAC chặn |
| 2. Ủy quyền qua ba node | Bước 3: Alice → Bob → Carol |
| 3. Mallory đổi chiến thuật | Bước 4: 3 kiểu vé bị chặn; bước 5: sự cố đủ 2 node |
| 4. Xóa dấu vết | Bước 5: diễn tập sửa nhật ký node-a |
| Partial failure | Bước 6: tắt node-b |

Lưu ý: dòng "bấm R, chạy lại 1 → 4" trên slide là của demo 4 màn cũ. Với Sổ điểm, chỉ cần tắt node-b rồi dùng node-c.

Quay lại slide sau bước 6: "Như vậy, cả ba lớp Trust, Authorization, Monitoring đều đã thấy trên phần mềm thật."

### Slide 21. Kết luận 9.7 (Hùng, 1:00)

"Em tổng kết lại. Trust không loại bỏ nhu cầu kiểm chứng: vẫn phải kiểm từng chữ ký. Authorization mặc định từ chối và giới hạn ủy quyền. Monitoring kết hợp nhiều điểm quan sát, không tin một cảnh báo đơn lẻ. Lỗi từng phần: một node hỏng chỉ giảm năng lực, không dừng cả hệ thống.

Thông điệp chính: một cơ chế đơn lẻ không đủ. Tin vào giả định về cả nhóm, và kiểm chứng từng bằng chứng.

Giới hạn của nhóm: hệ 3 node chưa chịu được lỗi Byzantine, chưa có TLS, dữ liệu nằm trong RAM."

### Slide 22. Cảm ơn và hỏi đáp (cả hai)

"Nhóm em xin cảm ơn thầy và các bạn đã lắng nghe. Nhóm sẵn sàng nhận câu hỏi."

Câu hỏi khó: xem `docs/HOI_DAP_SODIEM.docx`.
