# Demo Sổ điểm DS • Kịch bản cơ bản 6 bước

**Thực hành cuối kỳ • Sổ điểm DS** — [40 bước bấm demo](../output/demo-thuc-hanh/Tung_buoc_bam_demo.pdf) · [Lời thuyết trình](../output/demo-thuc-hanh/Huong_dan_thuyet_trinh.pdf) · [Bản Word và cách chạy](../output/demo-thuc-hanh/)

## Hiểu trước khi demo

**Sổ điểm DS** là app quản lý điểm môn Hệ phân tán. Người dùng đăng nhập, xem điểm, sửa điểm, chia sẻ quyền cho người khác.

**Node** là một máy chủ chạy app này. Nhóm chạy 3 máy chủ giống nhau, gọi là node-a, node-b, node-c. Trong demo cả 3 chạy trên một laptop, mỗi cái ở một cổng:

| Node | Mở trên trình duyệt |
|---|---|
| node-a | http://localhost:9001 |
| node-b | http://localhost:9002 |
| node-c | http://localhost:9003 |

Mỗi node có 4 thứ riêng:
- **Bản sao dữ liệu**: bảng điểm và các vé chia sẻ. Sửa ở một node thì node đó gửi bản sao sang 2 node kia.
- **Con dấu** (khóa ký): đóng lên mọi thứ node gửi đi, để node khác biết thật hay giả.
- **Nhật ký**: ghi ai làm gì ở node đó.
- **Camera** (bộ phát hiện xâm nhập): chỉ thấy người đang dùng chính node đó.

**Nhân vật:**

| Tài khoản | Là ai | Quyền |
|---|---|---|
| `alice` | Giảng viên môn DS | Xem, sửa, chia sẻ |
| `bob` | Trợ giảng | Chỉ có quyền khi Alice chia sẻ |
| `carol` | Sinh viên | Chỉ có quyền khi được chia sẻ |
| `mallory` | Người lạ, kẻ xấu | Không có quyền |
| `root` | Quản trị hệ thống | Xem trang Quản trị |

Mật khẩu là tên + `123`. Trang đăng nhập có nút đăng nhập nhanh, bấm là vào.

**Câu chuyện 6 bước:** Alice xem điểm và chia quyền cho Bob. Bob chia tiếp cho Carol. Mallory tìm cách xem trộm, bị chặn, và bị phát hiện. Quản trị thấy sự cố. Cuối cùng một máy chủ chết mà hệ thống vẫn chạy.

**Chuẩn bị:** chạy `.\run-sodiem.ps1`, mở 3 tab 9001, 9002, 9003. Dán sẵn (chưa Enter) lệnh tắt node-b vào một cửa sổ PowerShell:

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | ? CommandLine -match "sodiem.main:app --port 9002" | % { Stop-Process -Id $_.ProcessId -Force }
```

Mỗi bước có: **Chuyện gì**, **Bấm**, **Thấy**, **Lý thuyết** (gắn với mục sách), **Nói** (lời nói nguyên văn).

## Bước 1. Giới thiệu 3 node (Trust, mục 9.4)

**Chuyện gì:** cho người xem thấy có 3 máy chủ riêng, mỗi máy một khóa ký riêng.

**Bấm:** chỉ 3 tab. Mở thêm `localhost:9001/identity` và `localhost:9003/identity`.

**Thấy:** trang đăng nhập 3 tab ghi `node-a · cổng 9001`, `node-b · cổng 9002`, `node-c · cổng 9003`. Hai trang identity có hai `fingerprint` khác nhau.

**Lý thuyết:**
- Trong hệ phân tán không có máy nào được tin tuyệt đối. Câu hỏi của mục 9.4 là: tin ai, và dựa trên bằng chứng gì.
- Danh tính của node chính là khóa công khai Ed25519. `fingerprint` là mã băm ngắn của khóa đó. Khóa riêng nằm trong `.data-sodiem\`, không rời khỏi node.
- Mọi thứ node gửi cho nhau (điểm, vé, cảnh báo, request nội bộ) đều có chữ ký. Node nhận kiểm chữ ký bằng khóa đã biết, nên phát hiện được dữ liệu giả hoặc bị sửa trên đường.
- Khóa của peer được học lần đầu qua `/identity` rồi giữ cố định trong keyring (trust on first use, TOFU). Chỉ học khóa của node có trong cấu hình cluster, nên máy lạ không tự chen vào được.
- Giới hạn: TOFU tin lần gặp đầu. Lần đầu bị giả mạo thì sai từ đầu. Hệ thật dùng CA hoặc cài khóa trước.

**Nói:** "Đây là 3 tiến trình máy chủ chạy riêng ở 3 cổng, không phải 3 khung trên một trang. Theo mục 9.4, trong hệ phân tán ta phải trả lời: tin ai và dựa vào đâu. Ở đây danh tính mỗi node là một khóa công khai; fingerprint là mã của khóa đó, hai node có hai mã khác nhau. Mọi dữ liệu node gửi cho nhau đều được ký. Node nhận chỉ chấp nhận chữ ký của khóa thuộc cluster; khóa này được học ở lần gặp đầu và giữ cố định."

## Bước 2. Alice được xem, Mallory bị chặn (Authorization, mục 9.5.1–9.5.2)

**Chuyện gì:** giảng viên xem được điểm; người lạ thì không, kể cả khi tự nhận là admin.

**Bấm:**
1. Tab 9001, đăng nhập `alice`.
2. Khung "Chia sẻ quyền": người nhận Bob, tick Xem + Sửa, tick "Cho phép chia sẻ tiếp", bấm Chia sẻ.
3. Đăng xuất, đăng nhập `mallory`, bấm "Tải lại" 2 lần.

**Thấy:**
- Alice: bảng điểm có ô sửa. Thông báo "Đã chia sẻ ... Ký bởi node-a".
- Mallory: "Bạn không có quyền này (MAC: nhãn public < confidential)".

**Lý thuyết:**
- Mọi request đi qua một điểm kiểm duy nhất trên node (reference monitor). Điểm kiểm xét lần lượt nhiều mô hình:
  - **RBAC**: quyền theo vai trò (giảng viên, sinh viên, khách, quản trị).
  - **MAC**: nhãn mức bảo mật do hệ thống đặt, người dùng không tự đổi. Quy tắc "không đọc lên" (Bell-LaPadula): người mức public không đọc tài liệu confidential.
  - **ABAC**: xét thuộc tính người dùng (vai trò, khoa, môn dạy, mức bảo mật), tài nguyên (nhãn, môn), môi trường (zone). Alice là giảng viên của chính môn DS, đủ mức, nên được đọc và sửa.
- Không luật nào cho phép thì từ chối: nguyên tắc **mặc định an toàn** (fail-safe default).
- Thuộc tính lấy từ directory phía server, là nguồn đáng tin, không lấy từ client. Phiên đăng nhập `{user, exp, node}` có chữ ký node; Mallory sửa thành `root` thì chữ ký sai, bị trả 401. Vì vậy tự khai role admin vô ích.
- Mỗi quyết định được ghi nhật ký và đưa cho sensor. Mallory bị từ chối 3 lần trong 2 phút, nên sensor node-a phát cảnh báo bất thường (AIDS, mục 9.6). Mới một node báo nên chưa thành sự cố.

**Nói:** "Alice là giảng viên môn DS. Theo mục 9.5, mọi request đi qua một điểm kiểm truy cập. Điểm kiểm xét vai trò (RBAC), nhãn bảo mật (MAC) và thuộc tính (ABAC). Alice là giảng viên đúng môn, đủ mức bảo mật, nên ABAC cho phép. Alice chia cho trợ giảng Bob quyền Xem và Sửa; vé do node-a ký. Mallory là khách, nhãn public thấp hơn confidential, nên MAC chặn theo quy tắc không đọc lên. Không luật nào cho phép thì mặc định từ chối. Thuộc tính lấy từ directory của server và phiên đăng nhập có chữ ký, nên Mallory tự sửa thành admin cũng bị phát hiện. Mallory bị chặn 3 lần; sensor node-a nghi ngờ, nhưng một node chưa đủ để kết luận."

## Bước 3. Bob ủy quyền cho Carol (Delegation, mục 9.5.3–9.5.4)

**Chuyện gì:** quyền được ủy tiếp qua nhiều người, nhưng chỉ nhỏ đi, không lớn thêm.

**Bấm:**
1. Tab 9002, đăng nhập `bob`. Chia sẻ cho Carol: tick Xem + Xóa, bấm Chia sẻ.
2. Bỏ tick Xóa, chỉ Xem, bấm Chia sẻ.
3. Tab 9003, đăng nhập `carol`.
4. Bấm "Sao chép vé" (dùng ở bước 4).

**Thấy:**
- Lần 1: "không được mở rộng quyền: ['delete'] không có trong vé cha".
- Lần 2: "Ký bởi node-b".
- Carol: bảng điểm không có ô sửa; dòng "xử lý bởi node-c · bằng quyền được chia sẻ".

**Lý thuyết:**
- Ma trận quyền lưu theo hàng là **capability**: người dùng cầm vé ghi quyền của mình. Vé ở đây là JSON có chữ ký node, gồm `issuer`, `subject`, `resource`, `actions`, `expires`, `may_delegate`, `depth`, `parent`.
- **Ủy quyền không giao mật khẩu**: Alice không đưa mật khẩu cho Bob mà cấp vé có giới hạn, giống access token của OAuth.
- **Thu hẹp quyền** (attenuation): quyền con ⊆ quyền cha, hạn con ≤ hạn cha, chỉ ủy tiếp khi vé cha có `may_delegate`. Bob chỉ có [read, write] nên không cấp được `delete`. Carol nhận [read], `depth = 1`.
- **Kiểm tra phi tập trung**: Carol dùng vé ở node-c. Node-c tự kiểm khóa ký, chữ ký, hạn, người nhận, tài nguyên, hành động; không hỏi lại node-a. Đây là ý tưởng của WAVE: có đủ bằng chứng có chữ ký thì bên cấp quyền không cần online.
- So với OAuth: Alice như resource owner, Bob như bên được ủy quyền, node như resource server kiêm authorization server. OAuth cần authorization server online để cấp token; ở đây node nào cũng tự kiểm vé.
- Giới hạn: `parent` chỉ là hash tham chiếu vé cha, không kiểm đủ chuỗi như WAVE. Vé đã phát khó thu hồi, chỉ chờ hết hạn.

**Nói:** "Theo mục 9.5.3, ủy quyền không phải đưa mật khẩu, mà cấp một vé có chữ ký, giống access token của OAuth. Vé ghi rõ ai cấp, cấp cho ai, được làm gì, hết hạn lúc nào, có được ủy tiếp không. Quy tắc thu hẹp: vé con chỉ được ít quyền hơn hoặc bằng vé cha, hạn không dài hơn. Bob chỉ có Xem và Sửa nên không cấp được Xóa cho Carol. Vé của Carol do node-b ký, nhưng Carol dùng ở node-c. Node-c tự kiểm chữ ký, hạn, người nhận và quyền, không hỏi lại node-a. Đó là ý tưởng của WAVE: đủ bằng chứng có chữ ký thì bên cấp không cần online."

## Bước 4. Mallory dùng vé đánh cắp và vé giả (Capability)

**Chuyện gì:** vé của Carol bị lộ. Mallory thử dùng 3 cách, cách nào cũng bị chặn.

**Bấm:**
1. Tab 9003, đăng xuất, đăng nhập `mallory`.
2. Ctrl+V vé vào ô "Mở bảng điểm bằng vé", bấm "Dùng vé".
3. Trong ô vé, sửa `"subject": "carol"` thành `"subject": "mallory"`, bấm "Dùng vé".
4. Sửa `"node": "node-b"` thành `"node": "mallory-laptop"`, bấm "Dùng vé".

**Thấy:**
- Lần 1: "vé cấp cho carol, không phải mallory".
- Lần 2: "chữ ký không khớp khóa của node-b".
- Lần 3: "khóa ký 'mallory-laptop' không thuộc cluster".

**Lý thuyết:**
- Rủi ro lớn của capability là vé bị lộ. Node kiểm theo thứ tự: khóa ký thuộc cluster → chữ ký khớp → còn hạn → người nhận đúng → đúng tài nguyên → có hành động.
- Lần 1, **vé đánh cắp**: vé gắn với `subject` Carol, người đã xác thực là Mallory. Vé gắn với danh tính nên không phải "ai cầm cũng dùng được" (bearer token).
- Lần 2, **vé bị sửa**: chữ ký tính trên toàn bộ nội dung; đổi một trường là không khớp khóa node-b. Đây là kiểm tra **toàn vẹn**.
- Lần 3, **vé tự ký**: khóa `mallory-laptop` không nằm trong keyring cluster. Đây là **gốc tin cậy**: chỉ tin khóa thuộc nhóm.
- Mallory bị từ chối liên tục nên sensor node-c cũng phát cảnh báo AIDS.
- Giới hạn: chưa có TLS và proof of possession. Kẻ chiếm được phiên đăng nhập của Carol thì dùng được vé của Carol. Chưa chống đánh cắp danh tính đầy đủ.

**Nói:** "Rủi ro của vé là bị lộ. Giả sử Mallory có vé của Carol. Lần một dùng nguyên vé: vé gắn với Carol, người đăng nhập là Mallory, nên bị chặn. Lần hai sửa tên người nhận: chữ ký tính trên toàn bộ vé, sửa một chữ là không khớp khóa node-b; đó là kiểm tra toàn vẹn. Lần ba ghi là vé do máy Mallory ký: khóa đó không thuộc cluster, node-c không tin. Ba lần là ba lớp kiểm khác nhau. Giới hạn là chưa có TLS và proof of possession, nên chưa chống mạo danh đầy đủ."

## Bước 5. Sự cố và nhật ký (IDS và CIDS, mục 9.6; audit)

**Chuyện gì:** quản trị xem hệ thống đã phát hiện gì, và thử xem nhật ký có sửa lén được không.

**Bấm:**
1. Tab 9001, đăng xuất, đăng nhập `root`. Trang Quản trị tự mở, có 3 thẻ node.
2. Chỉ mục "Sự cố đã xác nhận".
3. Bấm "Diễn tập: sửa một bản ghi" ở thẻ node-a.

**Thấy:**
- Sự cố: "AIDS · mallory@127.0.0.1 ... báo bởi node-a, node-c".
- Thẻ node-a: "đứt tại bản ghi #...", dòng tô đỏ. Thẻ node-b, node-c: "hợp lệ".
- Nếu mục sự cố ghi "Chưa có sự cố": về tab 9003 (Mallory), bấm "Tải lại" 3 lần, rồi quay lại tab 9001.

**Lý thuyết:**
- **Firewall chưa đủ**: app có firewall (60 request/10 giây, body 64 KB) nhưng Mallory đi qua bình thường. Firewall lọc lưu lượng, không hiểu quyền và hành vi.
- **SIDS và AIDS**: SIDS khớp mẫu đã biết (`../`, `' or 1=1`, `<script`). AIDS phát hiện lệch hành vi bình thường; ở đây là 3 lần bị từ chối trong 2 phút. AIDS bắt được kiểu mới nhưng dễ báo nhầm. Khi tấn công hiếm, accuracy cao vẫn có thể precision thấp, nên không kết luận từ một tín hiệu.
- **CIDS**: mỗi IDS chỉ thấy cục bộ. Node-a thấy Mallory ở bước 2, node-c thấy ở bước 4. Các node gửi cảnh báo có chữ ký cho nhau. Sự cố chỉ ghi khi **≥ 2 node khác nhau** cùng báo cùng loại, cùng nguồn trong 600 giây. Một node báo lặp không tăng phiếu; SIDS và AIDS không cộng chung.
- Vì sao cần 2 node: **chữ ký xác định nguồn, không chứng minh nội dung đúng**. Node bị chiếm vẫn ký được báo cáo sai.
- Kiến trúc phân tán: không có máy tổng hợp trung tâm nên không có điểm lỗi duy nhất; đổi lại mỗi node phải tự ghép báo cáo.
- **Audit hash chain**: mỗi bản ghi chứa hash bản trước. Diễn tập sửa `allowed: false` thành `true` mà không tính lại hash, nên kiểm lại thấy `valid = false` tại đúng bản ghi. Node-b, node-c giữ nhật ký riêng làm bằng chứng độc lập.
- Giới hạn: hash chain **phát hiện sửa** (tamper-evident), không **chống sửa**. Kẻ viết lại cả chuỗi thì không lộ, trừ khi có điểm kiểm chứng gửi ra ngoài.

**Nói:** "Firewall không chặn được Mallory vì Mallory chỉ gửi request bình thường; firewall không hiểu quyền. Vì vậy mục 9.6 cần IDS. SIDS khớp mẫu tấn công đã biết. AIDS phát hiện hành vi lệch, ở đây là bị từ chối nhiều lần, nhưng dễ báo nhầm. Mỗi node chỉ thấy một phần: node-a thấy Mallory ở bước 2, node-c thấy ở bước 4. Theo mô hình IDS cộng tác, các node gửi cảnh báo có chữ ký cho nhau, và chỉ khi hai node độc lập cùng báo mới thành sự cố. Cần hai node vì chữ ký chỉ cho biết ai báo, không chứng minh báo đúng. Giờ giả sử kẻ xấu chiếm node-a và sửa nhật ký: mỗi bản ghi chứa hash bản trước, nên chuỗi đứt ngay tại bản bị sửa. Node-b và node-c vẫn giữ bằng chứng riêng. Hash chain phát hiện được sửa, nhưng không chống được việc viết lại cả chuỗi."

## Bước 6. Tắt node-b (lỗi từng phần, chịu lỗi)

**Chuyện gì:** một máy chủ chết, hệ thống vẫn chạy.

**Bấm:**
1. Đóng cửa sổ PowerShell của node-b, hoặc chạy lệnh tắt node-b đã dán sẵn.
2. Nhìn trang Quản trị (tự cập nhật 3 giây một lần).
3. Tab 9003, đăng xuất, đăng nhập `bob`, chia sẻ Xem cho Carol.
4. (Tùy chọn) Bật lại: chạy `.\run-sodiem.ps1`, mở `localhost:9002/identity`.

**Thấy:**
- "2/3 node hoạt động", thẻ node-b "không phản hồi".
- Thông báo "Ký bởi node-c".
- Nếu bật lại: quản trị về "3/3"; fingerprint node-b giống bước 1.

**Lý thuyết:**
- **Lỗi từng phần** (partial failure) là đặc trưng của hệ phân tán: một phần chết, phần còn lại vẫn phải chạy.
- Dữ liệu đã nhân bản có chữ ký sang mọi node, nên node-c đủ điểm và vé. Bob vào node-c, node-c ký vé thay node-b. Sự cố và nhật ký vẫn còn ở node-a, node-c.
- Bật lại, node-b dùng **khóa cũ**: peer đã nhớ khóa này (TOFU), khóa mới sẽ bị từ chối. Node-b kéo trạng thái mới nhất từ peer; bản cập nhật cũ bị gửi lại thì bị bỏ qua nhờ số `version`.
- **Lỗi dừng và lỗi Byzantine**: hệ chịu được node chết (crash). Chưa chịu được node còn chạy nhưng nói dối. Muốn chịu k node Byzantine cần n ≥ 3k + 1, tức ít nhất 4 node cho 1 node nói dối.

**Nói:** "Node-b vừa chết. Đây là lỗi từng phần, đặc trưng của hệ phân tán. Dữ liệu đã được nhân bản có chữ ký sang các node, nên Bob vào node-c vẫn ủy quyền được; lần này node-c ký. Sự cố và nhật ký vẫn còn ở node-a và node-c. Khi bật lại, node-b dùng khóa cũ nên các node khác vẫn tin, rồi tự lấy dữ liệu mới. Nhóm chỉ kết luận được: hệ chịu được một node dừng. Hệ chưa chịu lỗi Byzantine, vì muốn chịu k node nói dối cần ít nhất 3k + 1 node."

## Kết luận (mục 9.7)

**Nói:** "Tóm lại, ba lớp của chương 9 phối hợp với nhau. Trust: các node chỉ tin chữ ký của khóa trong cluster. Authorization: mặc định từ chối, quyền tối thiểu, ủy quyền chỉ thu hẹp, kiểm vé phi tập trung. Monitoring: nhiều node cùng xác nhận mới thành sự cố, nhật ký phát hiện được sửa. App theo các nguyên tắc mục 9.7: mặc định an toàn; quyền tối thiểu; tách đặc quyền, không một node nào tự kết luận sự cố; thiết kế mở, mã nguồn công khai. Giới hạn: chưa chịu lỗi Byzantine, chưa có TLS và proof of possession, dữ liệu nằm trong RAM, AIDS chỉ dựa ngưỡng."
