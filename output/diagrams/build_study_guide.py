from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_JUSTIFY
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / 'study'
OUT.mkdir(exist_ok=True)
PAGES = [
('Tài liệu ôn thuyết trình TrustMesh', [
('Phạm vi và cách học', 'Dành cho Hoàng Văn Huynh, phần bảo mật hệ phân tán từ mục 9.4 đến 9.7. Trọng tâm trình bày là Authorization và Monitoring, tương ứng trang 10–19 của bộ Canva 23 trang. Cần hiểu thêm Trust để nối ý và giải thích demo. Trang 22 là sơ đồ tổng hợp.'),
('Luồng cần nhớ trước tiên', 'Client gửi yêu cầu gồm chủ thể, tài nguyên và thao tác. Firewall lọc lưu lượng ở biên. Node nhận yêu cầu tự kiểm policy hoặc capability, trả quyết định cho phép hay từ chối. Node ghi quyết định vào audit chain; sensor quan sát sự kiện và có thể tạo cảnh báo. Cảnh báo được ký rồi gửi qua HTTP cho các node khác. Mỗi node kiểm chữ ký và ghép cảnh báo để xác nhận incident.'),
('Ví dụ xuyên suốt', 'Tài nguyên là bảng điểm grades-ds. Alice là giảng viên có quyền phù hợp. Bob nhận quyền từ Alice rồi ủy tiếp cho Carol. Mallory tìm cách truy cập trái phép, dùng vé đánh cắp hoặc sửa vé. Ba node A, B, C có cùng cấu trúc nhưng giữ trạng thái riêng; chúng không đọc trực tiếp bộ nhớ của nhau.'),
('Vì sao đây là bài toán phân tán', 'Có nhiều cửa vào nên mỗi node phải tự kiểm. Quyền và bằng chứng đi qua mạng nên cần kiểm nguồn gửi và tính toàn vẹn. Một node có thể hỏng trong khi các node còn lại vẫn phục vụ. Đồng hồ các node có thể lệch, ảnh hưởng đến hạn token và cửa sổ ghép sự kiện. Mỗi sensor chỉ quan sát được một phần hoạt động.'),
('Thứ tự ôn hiệu quả', 'Lượt 1: đọc tài liệu này để hiểu luồng tổng thể. Lượt 2: nhìn từng slide và giải thích bằng ví dụ bảng điểm. Lượt 3: tự kể bốn màn demo mà không đọc lời. Lượt 4: trả lời câu hỏi ở trang cuối. Không cần thuộc từng dòng code; cần nói được cơ chế bảo vệ việc gì và giới hạn của nó.'),
('Câu mở đầu phần của mình', '“Trong hệ phân tán, không có một bộ kiểm soát duy nhất thấy mọi hoạt động. Phần của em trả lời hai câu hỏi: mỗi node quyết định quyền như thế nào, và các node phối hợp để phát hiện tấn công ra sao?”'),
]),
('Authorization kiểm soát quyền truy cập', [
('AuthN và AuthZ', 'Authentication trả lời “bạn là ai”; authorization trả lời “bạn được làm gì”. Một người đăng nhập thành công vẫn có thể không được sửa bảng điểm. Trong demo, thuộc tính được tra từ directory phía server; claims do client tự khai bị bỏ qua. Đây là mô phỏng, chưa phải hệ đăng nhập và xác thực danh tính hoàn chỉnh.'),
('Reference monitor', 'Là bộ kiểm tra nằm trên đường truy cập tài nguyên. Ba yêu cầu chính: không thể bị bỏ qua, chống sửa đổi trái phép và đủ nhỏ để kiểm chứng. Mặc định từ chối khi không có luật cho phép. Với hệ phân tán, mọi node giữ tài nguyên đều phải kiểm; một node bỏ kiểm tra sẽ tạo lỗ hổng.'),
('Phân biệt bốn mô hình', 'MAC: quyết định dựa trên nhãn bảo mật và mức được phép của chủ thể. DAC: chủ sở hữu quyết định quyền. RBAC: quyền gắn với vai trò, ví dụ admin. ABAC: kết hợp thuộc tính chủ thể, tài nguyên và môi trường, ví dụ giảng viên đúng khoa, đúng môn. Đây là bốn cách tổ chức quyết định quyền, không phải bốn bước bắt buộc của mọi hệ thống.'),
('Thứ tự policy thực tế trong TrustMesh', 'Code kiểm chủ thể và tài nguyên tồn tại; sau đó xét admin theo RBAC, chủ sở hữu theo DAC, mức nhãn theo MAC, rồi các điều kiện ABAC; cuối cùng mặc định từ chối. Vì có thứ tự này, không nên nói MAC luôn ưu tiên cao nhất trong demo. Alice đọc bảng điểm nhờ ABAC; Mallory bị MAC chặn vì clearance thấp hơn classification.'),
('ACL và capability', 'ACL là danh sách quyền gắn với tài nguyên: server tra ai được làm gì. Capability là bằng chứng quyền được mang theo yêu cầu: node nhận kiểm chữ ký, người nhận, tài nguyên, thao tác và hạn dùng. TrustMesh dùng vé JSON ký Ed25519. Node kiểm bằng khóa peer trong keyring; nếu khóa đã có thì không cần hỏi lại bên cấp khi kiểm vé.'),
('Delegation và giới hạn', 'Bob chỉ được ủy tiếp nếu vé cho phép. Quyền con phải là tập con quyền cha; hạn con không được vượt hạn cha. Ví dụ Bob có read thì không thể cấp write cho Carol. Vé giúp node khác kiểm quyền tại chỗ, nhưng thu hồi vé đã phát khó: hệ thực tế thường cần hạn ngắn và cơ chế thu hồi. Demo chưa triển khai hệ thu hồi đầy đủ.'),
('OAuth và WAVE', 'OAuth là khuôn khổ ủy quyền: ứng dụng nhận access token có phạm vi để gọi resource server, thay vì giữ mật khẩu người dùng. Cách kiểm token tùy hệ triển khai. WAVE biểu diễn ủy quyền bằng các attestation đã ký và đường đi trong đồ thị quyền. TrustMesh minh họa vé và thu hẹp quyền; không phải triển khai đầy đủ OAuth hoặc WAVE.'),
]),
('Monitoring và nền tảng tin cậy', [
('Firewall không thay thế kiểm quyền', 'Firewall lọc lưu lượng theo các quy tắc mạng hoặc ứng dụng. Demo có giới hạn tần suất, kích thước và kiểm nguồn. Một tài khoản hợp lệ bị chiếm vẫn có thể gửi request trông bình thường; vì vậy phải có authorization và giám sát bên trong từng node.'),
('SIDS và AIDS', 'SIDS so khớp mẫu tấn công đã biết, ví dụ đường dẫn ../../etc/passwd. AIDS phát hiện lệch khỏi hành vi bình thường; trong demo dùng quy tắc ba lần bị từ chối trong cửa sổ 30 giây. Demo không huấn luyện mô hình học máy. SIDS có thể bỏ sót mẫu mới; AIDS có thể báo nhầm hành vi hợp lệ.'),
('CIDS và quorum cảnh báo', 'Mỗi sensor chỉ thấy một phần, nên các node chia sẻ cảnh báo đã ký. Node nhận kiểm khóa reporter và chữ ký, rồi ghép theo loại cảnh báo và nguồn. Khi có ít nhất hai reporter khác nhau trong cửa sổ ghép, node xác nhận incident. Demo dùng thời điểm nhận tại node để ghép trong 600 giây, không dựa vào đồng hồ do bên gửi khai.'),
('Đánh đổi khi yêu cầu nhiều reporter', 'Một node báo riêng chưa đủ tạo incident, giúp hạn chế ảnh hưởng của báo cáo đơn lẻ. Nhưng vụ chỉ một node thấy có thể bị bỏ sót. Quorum không tự động bảo đảm độ chính xác; hai node bị chiếm vẫn có thể cùng báo sai. Mỗi node giữ incident riêng, nên trạng thái có thể tạm khác nhau.'),
('TP FP FN TN và các chỉ số', 'TP: tấn công và có cảnh báo. FP: bình thường nhưng bị cảnh báo. FN: tấn công nhưng không cảnh báo. TN: bình thường và không cảnh báo. Precision = TP / (TP + FP), đo độ đáng tin của cảnh báo. Recall = TP / (TP + FN), đo tỷ lệ bắt được tấn công. Accuracy = (TP + TN) / tổng số mẫu. Demo chưa tính các chỉ số này.'),
('Ví dụ base rate', 'Có 10.000 yêu cầu: 100 tấn công và 9.900 bình thường. Giả sử bắt được 100 vụ tấn công, nhưng báo nhầm 5% yêu cầu bình thường: FP = 495. Precision = 100 / 595, khoảng 16,8%. Dù bắt đủ tấn công trong ví dụ, phần lớn cảnh báo vẫn là báo nhầm vì tấn công hiếm.'),
('Các ý Trust cần nhớ', 'Ed25519 giúp kiểm tính toàn vẹn và nguồn ký; chữ ký không chứng minh nội dung đúng. Keyring ghim khóa peer là nền tảng tin cậy của cluster đóng. Audit chain nối hash để phát hiện log bị sửa mà không tính lại chuỗi. Mỗi node có audit riêng; demo chưa có blockchain, nhân bản audit hay đồng thuận Byzantine. Với mô hình n ≥ 3k + 1 đang trình bày, ba node chưa đủ chịu một lỗi Byzantine.'),
]),
('Demo và câu hỏi cần tự trả lời', [
('Màn 1 Ai được đọc bảng điểm', 'Alice đọc được nhờ ABAC. Mallory bị MAC chặn; tự khai role=admin cũng không thay đổi kết quả vì server bỏ qua claims tự khai. Sau ba lần từ chối, sensor A tạo AIDS. Một reporter chưa đủ xác nhận incident. Câu chốt: quyết định kiểm quyền cũng là đầu vào cho giám sát.'),
('Màn 2 Ủy quyền qua các node', 'Node A ký vé cho Bob; Bob ủy tiếp cho Carol với quyền hẹp hơn. Carol dùng vé ở node C. C kiểm chữ ký bằng khóa đã ghim và kiểm điều kiện vé. Câu chốt: quyền có thể được kiểm tại node nhận mà không phụ thuộc liên tục vào node cấp.'),
('Màn 3 Mallory đổi chiến thuật', 'Vé đánh cắp bị từ chối vì người dùng không khớp người nhận vé. Sửa nội dung vé làm chữ ký sai. Vé tự ký bị từ chối vì khóa lạ không thuộc cluster. Thử path traversal tạo SIDS; các lần từ chối tạo AIDS. Khi đủ reporter cho cùng loại và nguồn, cảnh báo trở thành incident.'),
('Màn 4 Xóa dấu vết và partial failure', 'Mallory sửa bản ghi audit trên A mà không tính lại hash, nên kiểm tra chuỗi báo mất hợp lệ. B và C vẫn giữ bằng chứng riêng của chúng. Khi B tắt, A và C vẫn tự kiểm quyền và có thể đủ hai reporter. Tuy nhiên góc nhìn của B bị mất; các cảnh báo gửi thất bại không được bảo đảm phát lại.'),
('Các câu hỏi phản biện', 'Vì sao không tin chữ ký tuyệt đối? Chữ ký xác định nguồn, nguồn vẫn có thể nói dối. Vì sao 2/3 không phải đồng thuận Byzantine? Demo chỉ đếm reporter, không chạy giao thức thống nhất trạng thái trước lỗi Byzantine. Hash chain có chống sửa hoàn toàn không? Không; kẻ kiểm soát toàn bộ node có thể tính lại chuỗi nếu không có mốc neo độc lập. B chết có dừng hệ không? Không nhất thiết; các node còn lại tiếp tục, nhưng giảm khả năng quan sát.'),
('Lời kết trong khoảng một phút', '“Trust xác định bằng chứng nào được chấp nhận. Authorization dùng bằng chứng và policy để quyết định quyền tại từng node. Monitoring quan sát quyết định, ghi dấu vết và ghép cảnh báo từ nhiều nơi. Các cơ chế bổ sung cho nhau; không cơ chế nào giải quyết toàn bộ bảo mật phân tán. TrustMesh minh họa các nguyên tắc này bằng ba node và dữ liệu mô phỏng.”'),
('Tự kiểm tra trước khi trình bày', 'Không nhìn tài liệu, hãy giải thích: MAC khác ABAC ở đâu; capability khác ACL ra sao; vì sao quyền ủy tiếp không được rộng hơn; SIDS khác AIDS thế nào; quorum có thể bỏ sót trường hợp nào; và tại sao ba node chưa đủ chịu một lỗi Byzantine. Chạy lại demo và đối chiếu kết quả thực tế trước buổi trình bày.'),
])]

doc = Document()
sec = doc.sections[0]
sec.top_margin = sec.bottom_margin = Cm(1.65)
sec.left_margin = sec.right_margin = Cm(2)
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
for name in ['Normal', 'Title', 'Heading 1', 'Heading 2']:
    st = doc.styles[name]
    st.font.name = 'Times New Roman'
    st.font.color.rgb = RGBColor(0,0,0)
    st.font.size = Pt(12 if name == 'Normal' else 16 if name == 'Title' else 14)
doc.styles['Normal'].paragraph_format.space_after = Pt(5)
doc.styles['Normal'].paragraph_format.line_spacing = 1.08
doc.core_properties.author = 'Hoàng Văn Huynh'
doc.core_properties.last_modified_by = 'Hoàng Văn Huynh'
doc.core_properties.title = 'Tài liệu ôn thuyết trình TrustMesh'
doc.core_properties.comments = ''

pdfmetrics.registerFont(TTFont('TNR','C:/Windows/Fonts/times.ttf'))
pdfmetrics.registerFont(TTFont('TNRB','C:/Windows/Fonts/timesbd.ttf'))
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='VNTitle',fontName='TNRB',fontSize=16,leading=19,spaceAfter=12))
styles.add(ParagraphStyle(name='VNHead',fontName='TNRB',fontSize=12,leading=14,spaceBefore=6,spaceAfter=3))
styles.add(ParagraphStyle(name='VNBody',fontName='TNR',fontSize=11,leading=13.4,spaceAfter=5,alignment=TA_JUSTIFY))
story=[]
for i,(title,sections) in enumerate(PAGES):
    if i:
        doc.add_page_break()
        story.append(PageBreak())
    doc.add_paragraph(title,style='Title' if i==0 else 'Heading 1')
    story.append(Paragraph(escape(title),styles['VNTitle']))
    for heading,body in sections:
        doc.add_paragraph(heading,style='Heading 2')
        p=doc.add_paragraph(body)
        p.paragraph_format.widow_control=True
        story.extend([Paragraph(escape(heading),styles['VNHead']),Paragraph(escape(body),styles['VNBody'])])
doc.save(OUT/'On_tap_TrustMesh_HoangVanHuynh.docx')
SimpleDocTemplate(str(OUT/'On_tap_TrustMesh_HoangVanHuynh.pdf'),pagesize=(595.276,841.89),rightMargin=48,leftMargin=48,topMargin=42,bottomMargin=42,title='Tài liệu ôn thuyết trình TrustMesh',author='Hoàng Văn Huynh').build(story)
print(OUT)
