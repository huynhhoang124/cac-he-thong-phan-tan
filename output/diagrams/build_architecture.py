from pathlib import Path
import html
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
W, H = 1600, 900
im = Image.new('RGB', (W * 2, H * 2), 'white')
d = ImageDraw.Draw(im)
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="white"/>']
mx = ET.Element('mxfile', host='app.diagrams.net')
diagram = ET.SubElement(mx, 'diagram', name='TrustMesh 9.4–9.7')
model = ET.SubElement(diagram, 'mxGraphModel', page='1', pageWidth=str(W), pageHeight=str(H))
root = ET.SubElement(model, 'root')
ET.SubElement(root, 'mxCell', id='0')
ET.SubElement(root, 'mxCell', id='1', parent='0')

def cell(value, style, x, y, w, h):
    c = ET.SubElement(root, 'mxCell', id=str(len(root)), value=value, style=style, vertex='1', parent='1')
    ET.SubElement(c, 'mxGeometry', x=str(x), y=str(y), width=str(w), height=str(h), **{'as':'geometry'})

def text(x, y, value, size=22, bold=False, color='#222222'):
    font = ImageFont.truetype('C:/Windows/Fonts/' + ('arialbd.ttf' if bold else 'arial.ttf'), size*2)
    d.text((x*2,y*2), value, font=font, fill=color)
    svg.append(f'<text x="{x}" y="{y+size}" font-family="Arial" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{html.escape(value)}</text>')
    cell(value, f'text;html=0;align=left;verticalAlign=top;fontFamily=Arial;fontSize={size};fontStyle={1 if bold else 0};fontColor={color};', x,y,1500-x,size+8)

def box(x,y,w,h,title,lines=(),fill='#f3f3f3'):
    fill, accent = next((colors for prefix, colors in {
        '9.4': ('#eff6ff', '#2459a6'),
        '9.5': ('#f3efff', '#6845a1'),
        '9.6': ('#edf8f5', '#187764'),
        'QUYẾT': ('#f3efff', '#6845a1'),
    }.items() if title.startswith(prefix)), ('#f3f5f8', '#475569'))
    d.rounded_rectangle((x*2,y*2,(x+w)*2,(y+h)*2), radius=14, fill=fill, outline=accent, width=3)
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}" stroke="{accent}" stroke-width="1.5"/>')
    cell('',f'rounded=1;arcSize=5;fillColor={fill};strokeColor={accent};',x,y,w,h)
    text(x+18,y+14,title,23,True,accent)
    for i,line in enumerate(lines): text(x+18,y+49+i*29,line,21)

def arrow(points, dashed=False):
    xy=[(x*2,y*2) for x,y in points]
    for a,b in zip(xy,xy[1:]): d.line((a,b), fill='#555555',width=4)
    x,y=points[-1]; px,py=points[-2]
    import math
    angle=math.atan2(y-py,x-px)
    tips=[(x,y),(x-12*math.cos(angle-.5),y-12*math.sin(angle-.5)),(x-12*math.cos(angle+.5),y-12*math.sin(angle+.5))]
    d.polygon([(a*2,b*2) for a,b in tips],fill='#555555')
    svg.append('<polyline points="'+' '.join(f'{a},{b}' for a,b in points)+'" fill="none" stroke="#555" stroke-width="2"/>')
    svg.append('<polygon points="'+' '.join(f'{a},{b}' for a,b in tips)+'" fill="#555"/>')
    c=ET.SubElement(root,'mxCell',id=str(len(root)),edge='1',parent='1',style='endArrow=block;html=1;strokeColor=#555555;')
    g=ET.SubElement(c,'mxGeometry',relative='1',**{'as':'geometry'})
    for name,p in [('sourcePoint',points[0]),('targetPoint',points[-1])]: ET.SubElement(g,'mxPoint',x=str(p[0]),y=str(p[1]),**{'as':name})
    if len(points)>2:
        a=ET.SubElement(g,'Array',**{'as':'points'})
        for p in points[1:-1]: ET.SubElement(a,'mxPoint',x=str(p[0]),y=str(p[1]))

text(55,30,'KIẾN TRÚC BẢO MẬT PHÂN TÁN — TRUSTMESH',36,True,'#18334f')
text(55,82,'Tổng hợp 9.4–9.7  |  Mỗi node tự kiểm quyền, ghi bằng chứng và phối hợp giám sát.',23)
box(345,142,1200,126,'9.4 · TRUST — NỀN TẢNG TIN CẬY',[
    'Keyring ghim khóa peer • Ed25519 xác minh chữ ký capability và cảnh báo',
    'Cluster đóng: khóa lạ bị từ chối • Chữ ký xác nhận nguồn gửi, không bảo đảm nội dung đúng'])
text(345,287,'BÊN TRONG MỖI NODE A / B / C',21,True)
box(55,352,240,120,'CLIENT', ['Chủ thể + thao tác', 'Tài nguyên / vé ký'])
box(345,352,270,120,'9.6 · FIREWALL',['Lọc nguồn, tần suất', 'và kích thước yêu cầu'])
box(675,334,460,157,'9.5 · AUTHORIZATION', ['Reference monitor: kiểm mọi yêu cầu', 'Policy MAC / DAC / RBAC / ABAC', 'Hoặc kiểm capability + chuỗi ủy quyền'])
box(1195,352,350,120,'QUYẾT ĐỊNH TRUY CẬP',['Cho phép / từ chối', 'Không có luật hợp lệ: từ chối'])
arrow([(295,412),(345,412)])
arrow([(615,412),(675,412)])
arrow([(1135,412),(1195,412)])
arrow([(905,268),(905,334)])
box(345,555,340,135,'9.4 · AUDIT CHAIN',['Ghi quyết định và cảnh báo', 'SHA-256 nối từng bản ghi', 'Kiểm tra dấu vết bị sửa'])
box(755,555,380,135,'9.6 · SENSOR CỤC BỘ',['SIDS: nhận diện mẫu đã biết', 'AIDS: phát hiện bất thường', 'Ký cảnh báo bằng Ed25519'])
arrow([(865,491),(865,523),(515,523),(515,555)])
arrow([(945,491),(945,555)])
box(1195,555,350,135,'9.6 · CIDS',['Kiểm chữ ký, ghép cảnh báo', '≥ 2 reporter khác nhau', 'Xác nhận incident'])
arrow([(1135,620),(1195,620)])
box(755,745,790,70,'CÁC NODE CÒN LẠI · cùng cấu trúc, trao đổi qua HTTP',[], '#ffffff')
arrow([(945,690),(945,745)])
arrow([(1370,745),(1370,690)])
text(960,703,'gửi cảnh báo',19)
text(1385,703,'nhận cảnh báo',18)
text(55,750,'9.7 · KẾT LUẬN',23,True,'#18334f')
text(55,787,'Tin cậy • Kiểm quyền • Giám sát',22)
text(55,848,'Phạm vi demo: mô phỏng quyết định truy cập; audit riêng từng node; quorum cảnh báo không phải đồng thuận Byzantine.',20)

im.save(OUT/'trustmesh-architecture-9.4-9.7.png')
(OUT/'trustmesh-architecture-9.4-9.7.svg').write_text(''.join(svg)+'</svg>',encoding='utf-8')
ET.ElementTree(mx).write(OUT/'trustmesh-architecture-9.4-9.7.drawio',encoding='utf-8',xml_declaration=True)
assert im.size == (3200,1800)
assert len(ET.parse(OUT/'trustmesh-architecture-9.4-9.7.drawio').findall('.//mxCell')) > 30
print('Created PNG, SVG, draw.io (16:9).')
