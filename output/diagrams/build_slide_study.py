from pathlib import Path
import pymupdf
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from reportlab.platypus import SimpleDocTemplate, Paragraph, PageBreak, Image, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape

BASE=Path(__file__).resolve().parent.parent
OUT=BASE/'study'
ASSETS=OUT/'slide_images'
ASSETS.mkdir(exist_ok=True)
source=pymupdf.open(BASE/'slides/ptit/TrustMesh_PTIT.pdf')
assert len(source)==22
# Each entry follows the current Canva page order.
DATA=[
('Giới thiệu TrustMesh','Giới thiệu chủ đề bảo mật hệ phân tán gồm Trust, Authorization và Monitoring. TrustMesh là hệ mô phỏng ba node để giải thích cơ chế, không phải sản phẩm bảo mật hoàn chỉnh.','“Nhóm em trình bày các mục 9.4 đến 9.7 qua câu chuyện Mallory muốn sửa bảng điểm. Chúng em dùng ba node để minh họa cách kiểm quyền và phối hợp phát hiện tấn công.”','Ba nhóm cơ chế trả lời những câu hỏi nào?'),
('Nội dung trình bày','Trust xác định bằng chứng nào được chấp nhận. Authorization quyết định chủ thể được làm gì. Monitoring quan sát hoạt động và phát hiện dấu hiệu bất thường. Ba cơ chế liên quan nhưng không thay thế nhau.','“Một chữ ký hợp lệ chưa đủ để cho phép truy cập. Hệ thống còn kiểm policy và giám sát hành vi sau đó. Vì vậy chúng em nối ba phần thành một luồng.”','Vì sao chỉ có authorization vẫn chưa đủ?'),
('Ví dụ xuyên suốt','A, B, C có khóa Ed25519, audit và IDS riêng. Alice có quyền phù hợp; Bob và Carol nhận quyền qua delegation; Mallory là kẻ tấn công. Các node trao đổi HTTP và giữ trạng thái riêng.','“Tài nguyên xuyên suốt là grades-ds. Hãy theo dõi Mallory bị từ chối ở nhiều node: từng lần từ chối vừa là kết quả kiểm quyền vừa là bằng chứng cho giám sát.”','Node A có đọc trực tiếp bộ nhớ của B không?'),
('Trust chọn bằng chứng','Node, mạng và phần mềm đều có thể lỗi hoặc bị chiếm. Chữ ký, hash và khóa đã tin cậy giúp kiểm chứng một số thuộc tính của bằng chứng. Không nên hiểu “tin cả nhóm” là mặc nhiên tin mọi quyết định số đông.','“Thay vì tin lời một node, hệ thống kiểm nguồn ký và tính toàn vẹn. Tuy vậy, node có khóa hợp lệ vẫn có thể nói dối; chữ ký chỉ buộc lời nói với nguồn phát.”','Chữ ký hợp lệ có chứng minh nội dung đúng không?'),
('Lỗi Byzantine','Crash là dừng hoạt động; omission là mất hoặc bỏ qua thông điệp; Byzantine là hành vi tùy ý, có thể gửi thông tin khác nhau cho các peer. Đây là loại lỗi khó vì node vẫn có vẻ đang hoạt động.','“Một node Byzantine có thể nói đồng ý với peer thứ nhất và từ chối với peer thứ hai. Các node trung thực phải xử lý những bằng chứng mâu thuẫn đó theo giả định của giao thức.”','Byzantine khác crash ở đâu?'),
('Giới hạn ba k cộng một','Trong mô hình Byzantine đang xét, muốn chịu k node lỗi cần n ít nhất bằng 3k+1; k=1 cần ít nhất 4 node. Giới hạn phụ thuộc mô hình giao thức, không phải quy tắc cho mọi cơ chế bỏ phiếu. TrustMesh có 3 node và chỉ dùng hai reporter xác nhận cảnh báo.','“Ba node của demo chưa đủ chịu một lỗi Byzantine theo mô hình này. Quorum hai reporter không biến demo thành giao thức đồng thuận Byzantine.”','Với n=3, demo chịu được k=1 theo công thức này không?'),
('Tấn công Sybil','Sybil xảy ra khi một kẻ tạo nhiều danh tính để tăng ảnh hưởng. Đếm danh tính không bảo đảm đếm được các thực thể độc lập. CA hoặc chi phí tạo danh tính là các hướng hạn chế, mỗi hướng có giả định riêng.','“TrustMesh dùng cluster đóng: chỉ khóa peer đã ghim được tin. Vé tự ký bằng khóa lạ bị từ chối. Đổi lại, hệ chưa giải quyết bài toán thành viên mở và quản lý khóa đầy đủ.”','Vì sao tạo nhiều khóa riêng không đủ tham gia cluster?'),
('Hash chain và blockchain','Mỗi bản ghi chứa hash của bản trước. Sửa nội dung mà không tính lại chuỗi sẽ làm kiểm tra thất bại. Blockchain bổ sung nhân bản và đồng thuận theo một mô hình cụ thể; không phải mọi bên đều phải bị sửa đồng thời. Demo chỉ có audit chain riêng.','“Hash chain làm việc sửa log bị phát hiện trong kịch bản demo. Nếu chiếm toàn bộ node và tính lại chuỗi, kẻ tấn công có thể che sửa đổi nếu không có mốc neo độc lập.”','Hash chain có ngăn được mọi cách sửa lịch sử không?'),
('Khó khăn của hệ phân tán','Không có đồng hồ toàn cục, có lỗi cục bộ, thông điệp trễ hoặc đảo thứ tự, truy cập đồng thời và nhiều cửa vào. Mỗi đặc điểm làm việc áp dụng policy hoặc ghép bằng chứng khó hơn.','“Một firewall ở cửa ngoài không thấy hết hoạt động nội bộ. Từng node phải tự kiểm quyền; còn cảnh báo phải được ghép trong điều kiện mạng và đồng hồ không hoàn hảo.”','Hạn token và ghép cảnh báo liên quan đến đồng hồ thế nào?'),
('Mô hình authorization','AuthN trả lời danh tính; AuthZ trả lời quyền. Reference monitor phải kiểm mọi truy cập, chống bị sửa và đủ nhỏ để kiểm chứng. Fail-safe default nghĩa là không có luật cho phép thì từ chối. Demo tra thuộc tính server, không có quy trình đăng nhập hoàn chỉnh.','“Người dùng hợp lệ vẫn có thể không được sửa bảng điểm. Mỗi node là một cửa vào, nên node nào cũng cần bộ kiểm quyền; bỏ qua một cửa là phá complete mediation.”','Ba yêu cầu của reference monitor là gì?'),
('MAC DAC RBAC ABAC','MAC dựa trên nhãn; DAC dựa vào quyết định chủ sở hữu; RBAC dựa vào vai trò; ABAC kết hợp thuộc tính. Ví dụ: nhãn confidential, chủ sở hữu bảng điểm, vai trò admin, hoặc giảng viên đúng khoa và đúng môn. Không có mô hình tốt nhất cho mọi tình huống.','“Bốn mô hình khác nhau ở căn cứ quyết định. ABAC diễn tả điều kiện chi tiết hơn, nhưng policy cũng khó kiểm tra hơn. Trong demo, nhiều mô hình được kết hợp theo thứ tự trong code.”','Hãy lấy một ví dụ bảng điểm cho từng mô hình.'),
('ABAC trong TrustMesh','Thuộc tính chủ thể, tài nguyên và môi trường là đầu vào cho policy. Alice được ABAC cho đọc; Mallory bị MAC chặn trước khi đến ABAC. Thứ tự code: kiểm tồn tại, admin, owner, nhãn MAC, điều kiện ABAC, mặc định từ chối. Môi trường là dữ liệu mô phỏng, chưa phải thuộc tính được hạ tầng xác thực đầy đủ.','“Mallory tự gửi role=admin vẫn không được ưu tiên vì server bỏ qua claims tự khai. Trong hệ thật, thuộc tính và danh tính đầu vào phải đến từ nguồn được xác thực.”','Vì sao Mallory bị MAC chặn dù slide đang nói ABAC?'),
('ACL và capability','ACL lưu quyền theo tài nguyên. Capability là bằng chứng quyền mà người gọi mang theo; TrustMesh ký vé bằng Ed25519. Node nhận kiểm khóa ký, chữ ký, subject, resource, action và expires. Khi khóa đã ghim, việc kiểm vé không cần gọi lại bên cấp.','“ACL giống danh sách ở cửa; capability giống vé mang theo. Vé thuận tiện cho kiểm tại node khác, nhưng thu hồi vé đã phát khó. Demo chưa có cơ chế thu hồi đầy đủ.”','Capability đánh đổi điều gì để giảm phụ thuộc bên cấp?'),
('Delegation và OAuth','Ủy tiếp phải được cho phép; quyền con là tập con quyền cha, hạn con không vượt hạn cha. Các mốc một giờ và 15 phút trên slide là ví dụ minh họa, không phải thời hạn cố định của demo. OAuth cấp token có scope cho ứng dụng thay vì giao mật khẩu cho ứng dụng.','“Bob có read thì không thể cấp write cho Carol. Quyền được truyền qua nhiều bên nhưng phải thu hẹp. OAuth là ví dụ ủy quyền; TrustMesh không triển khai đầy đủ OAuth.”','Nếu Bob có quyền đến 10 giờ, có thể cấp cho Carol đến 11 giờ không?'),
('WAVE và chuỗi delegation','WAVE biểu diễn quan hệ ủy quyền bằng attestation đã ký và đường đi trong đồ thị. Verifier kiểm đường đi từ nguồn quyền đến người nhận, cùng điều kiện thu hẹp. Hình trên slide minh họa ý tưởng bằng chuỗi vé TrustMesh, không mô tả toàn bộ kiến trúc WAVE.','“Người nhận cuối cần đưa ra bằng chứng quyền có nguồn gốc hợp lệ. Mỗi mắt xích phải giữ hoặc thu hẹp quyền; không được tự thêm quyền ở giữa chuỗi.”','Trust anchor có vai trò gì khi kiểm chuỗi quyền?'),
('Firewall và giám sát','Firewall giảm lưu lượng không hợp lệ ở biên nhưng không giải quyết mọi hành vi bên trong. Demo có lọc nguồn, tần suất và kích thước yêu cầu. Tài khoản bị chiếm có thể gửi yêu cầu trông hợp lệ nên cần kiểm quyền và IDS tại từng node.','“Vượt qua firewall chưa có nghĩa là được sửa bảng điểm. Firewall kiểm lưu lượng; authorization kiểm quyền; sensor tiếp tục quan sát dấu hiệu tấn công.”','Ví dụ nào cho thấy firewall không thay authorization?'),
('SIDS và AIDS','SIDS khớp mẫu đã biết, như path traversal. AIDS tìm hành vi bất thường; demo dùng ngưỡng ba lần từ chối trong 30 giây, không huấn luyện mô hình học máy. SIDS có thể bỏ sót mẫu mới; AIDS dễ nhầm hành vi hợp lệ là bất thường.','“Một sensor ở A thấy các lần bị từ chối, còn B thấy đường dẫn đáng ngờ. Chúng có những góc nhìn khác nhau. Một cảnh báo riêng chưa đủ thành incident trong cấu hình demo.”','AIDS trong demo có dùng học máy không?'),
('Collaborative IDS','CIDS tập trung gom về một nơi; phân tán phối hợp giữa nhiều nơi. Không kiến trúc nào tự động chính xác hơn trong mọi trường hợp. Demo ký cảnh báo, kiểm reporter và ghép theo loại cùng nguồn; ít nhất hai reporter khác nhau trong 600 giây mới xác nhận incident.','“Quorum hạn chế ảnh hưởng cảnh báo đơn lẻ, nhưng có thể bỏ sót vụ chỉ một node nhìn thấy. Chữ ký giúp kiểm nguồn, không loại trừ hai reporter cùng báo sai.”','Quorum làm giảm loại rủi ro nào và có thể tăng bỏ sót khi nào?'),
('Đánh giá IDS','TP là bắt đúng; FP là báo nhầm; FN là bỏ sót; TN là bỏ qua đúng. Precision đo tỷ lệ cảnh báo đúng; recall đo tỷ lệ tấn công được bắt. Với 100 tấn công được bắt và 495 báo nhầm, precision là 100/595, khoảng 16,8%. Demo chưa đo trực tiếp các chỉ số này.','“Tấn công hiếm khiến báo nhầm có thể lấn át cảnh báo đúng. Do đó accuracy cao chưa chứng minh IDS tốt; cần xem precision và recall theo mục tiêu vận hành.”','Precision và recall khác nhau ở mẫu số nào?'),
('Bốn màn demo','Màn 1 kiểm policy và bỏ qua claims tự khai. Màn 2 cấp và ủy vé qua node. Màn 3 thử vé đánh cắp, sửa vé, khóa lạ và path traversal. Màn 4 sửa audit. Partial failure kiểm tra hoạt động khi B tắt. Phím 1–4 hoặc phím tiến chạy câu chuyện; R reset.','“Em sẽ cho thấy quyết định kiểm quyền tạo dữ liệu cho sensor. Khi bằng chứng đến từ nhiều node, incident được xác nhận. Sau đó sửa log một node không xóa được bằng chứng riêng ở mọi node còn lại.”','Bạn giải thích được kết quả từng màn trước khi bấm chạy không?'),
('Kết luận mục 9.7','Trust kiểm nguồn và tính toàn vẹn bằng chứng; Authorization thực thi policy; Monitoring quan sát và phối hợp cảnh báo. Partial failure không nhất thiết dừng cả hệ, nhưng giảm khả năng quan sát và năng lực phục vụ. Không nên hiểu node hỏng hoàn toàn không ảnh hưởng bảo mật.','“Các cơ chế bổ sung nhau và đều có giả định. TrustMesh minh họa chúng bằng dữ liệu mô phỏng, chưa có TLS, đồng thuận Byzantine hay các cơ chế quản lý khóa và thu hồi hoàn chỉnh.”','Nêu ba giới hạn demo mà bạn có thể giải thích rõ.'),
('Sơ đồ kiến trúc tổng hợp','Đọc hình từ trái sang phải: client, firewall, authorization, quyết định. Sau đó theo nhánh audit và sensor. Trust cung cấp khóa và kiểm chữ ký. Sensor gửi cảnh báo đã ký sang các node khác; CIDS tại mỗi node ghép bằng chứng. Audit riêng không đồng nghĩa đã nhân bản log.','“Mỗi node có cùng cấu trúc nhưng tự giữ trạng thái. Luồng kiểm quyền hoạt động tại chỗ; luồng giám sát trao đổi bằng chứng qua HTTP. Đây là mối nối giữa các phần 9.4, 9.5 và 9.6.”','Hãy giải thích toàn bộ hình trong 90 giây, không đọc từng ô.'),
('Cảm ơn và hỏi đáp','Dừng ở thông điệp chính và chuyển sang câu hỏi. Nếu chưa biết, phân biệt rõ lý thuyết với phần demo đã làm. Không khẳng định demo có blockchain, chống Byzantine đầy đủ hay xác thực danh tính hoàn chỉnh.','“Nhóm em xin cảm ơn thầy và các bạn. Chúng em sẵn sàng trao đổi về policy, capability, cách ghép cảnh báo và giới hạn của mô hình ba node.”','Tự trả lời: chữ ký có bảo đảm sự thật; hash chain có ngăn mọi sửa đổi; hai reporter có phải đồng thuận Byzantine?'),
]
assert len(DATA)==23
doc=Document()
sec=doc.sections[0]
sec.page_width,sec.page_height=Cm(21),Cm(29.7)
sec.top_margin=sec.bottom_margin=Cm(1.5)
sec.left_margin=sec.right_margin=Cm(1.8)
for name in ['Normal','Title','Heading 1','Heading 2']:
    st=doc.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0);st.font.size=Pt(11 if name=='Normal' else 15 if name in ['Title','Heading 1'] else 12)
    st.paragraph_format.space_after=Pt(5)
doc.styles['Normal'].paragraph_format.line_spacing=1.05
doc.core_properties.author='Hoàng Văn Huynh'
doc.core_properties.last_modified_by='Hoàng Văn Huynh'
doc.core_properties.title='Học thuyết trình TrustMesh theo 23 slide'
doc.core_properties.comments=''
pdfmetrics.registerFont(TTFont('StudyTimes','C:/Windows/Fonts/times.ttf'))
pdfmetrics.registerFont(TTFont('StudyTimesB','C:/Windows/Fonts/timesbd.ttf'))
title_style=ParagraphStyle('title',fontName='StudyTimesB',fontSize=15,leading=18,spaceAfter=9)
heading_style=ParagraphStyle('heading',fontName='StudyTimesB',fontSize=12,leading=14,spaceBefore=7,spaceAfter=4)
body_style=ParagraphStyle('body',fontName='StudyTimes',fontSize=11,leading=14,spaceAfter=6)
story=[]
for i,(title,explain,speech,question) in enumerate(DATA):
    if i:doc.add_page_break();story.append(PageBreak())
    title=f'Slide {i+1}  {title}'
    doc.add_paragraph(title,style='Heading 1');story.append(Paragraph(escape(title),title_style))
    if i==21:
        img=BASE/'diagrams/trustmesh-architecture-9.4-9.7.png'
    else:
        page=source[i if i<21 else 21]
        img=ASSETS/f'slide-{i+1:02}.png'
        page.get_pixmap(matrix=pymupdf.Matrix(1.4,1.4)).save(img)
    doc.add_picture(str(img),width=Cm(17.4))
    story.extend([Image(str(img),width=493,height=277.3),Spacer(1,8)])
    for h,b in [('Ý cần hiểu',explain),('Lời trình bày mẫu',speech),('Tự kiểm tra',question)]:
        doc.add_paragraph(h,style='Heading 2');doc.add_paragraph(b)
        story.extend([Paragraph(h,heading_style),Paragraph(escape(b),body_style)])
doc.save(OUT/'Hoc_TrustMesh_theo_23_slide.docx')
SimpleDocTemplate(str(OUT/'Hoc_TrustMesh_theo_23_slide.pdf'),pagesize=(595.276,841.89),leftMargin=51,rightMargin=51,topMargin=40,bottomMargin=40,title='Học thuyết trình TrustMesh theo 23 slide',author='Hoàng Văn Huynh').build(story)
pdf=pymupdf.open(OUT/'Hoc_TrustMesh_theo_23_slide.pdf')
assert len(pdf)==23, len(pdf)
assert len(Document(OUT/'Hoc_TrustMesh_theo_23_slide.docx').inline_shapes)==23
for i in [0,9,11,17,21,22]:pdf[i].get_pixmap().save(OUT/f'slide-study-check-{i+1}.png')
print('Created DOCX with 23 slide images and PDF with 23 pages')
