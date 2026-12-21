"""Tự kiểm tra HTML ngoại tuyến. Python 3.8+. Không thực thi mã sinh viên."""
from html.parser import HTMLParser
from pathlib import Path
import sys
import re

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(errors='replace')
base = Path(__file__).resolve().parent
try:
    src = (base/'index.html').read_text(encoding='utf-8-sig')
except (UnicodeError, OSError):
    sys.exit('Hãy lưu index.html dưới dạng UTF-8 cạnh test.py.')

class Node:
    def __init__(self, tag='', attrs=()):
        self.tag, self.a, self.children = tag, dict(attrs), []
    def get(self, k):
        return self.a.get(k) or ''
    def all(self, tags):
        out = []
        for c in self.children:
            if isinstance(c, Node):
                if c.tag in tags.split():
                    out.append(c)
                out.extend(c.all(tags))
        return out
    def first(self, tags):
        return next(iter(self.all(tags)), Node())
    def text(self):
        return ' '.join(' '.join(c.text() if isinstance(c, Node) else c for c in self.children).split())

class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = [Node()]
        self.standard = False
    def handle_decl(self, d):
        self.standard |= d.lower().split() == ['doctype','html']
    def handle_starttag(self, t, a):
        n = Node(t,a)
        self.stack[-1].children.append(n)
        if t not in 'area base br col embed hr img input link meta param source track wbr'.split():
            self.stack.append(n)
    def handle_endtag(self, t):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag == t:
                del self.stack[i:]
                break
    def handle_data(self,d):
        self.stack[-1].children.append(d)

parser = Parser()
try:
    parser.feed(src)
    parser.close()
except (AssertionError, ValueError, RecursionError):
    sys.exit('Kiểm tra lại cú pháp HTML.')
if len(parser.stack)>1:
    print('Gợi ý kiểm tra thẻ chưa đóng:', ', '.join(n.tag for n in parser.stack[1:]))
doc = parser.stack[0]
html = doc.first('html')
head, body = html.first('head'), html.first('body')
header, main, footer = [body.first(t) for t in ('header','main','footer')]
checks = []
def check(ok, hint):
    checks.append(bool(ok))
    print('%02d [%s] %s' % (len(checks),'ĐẠT' if ok else 'XEM LẠI',hint))

check(parser.standard and html.get('lang').lower()=='vi' and head.tag and body.tag,'DOCTYPE html, lang=vi, head và body')
meta = head.all('meta')
check(head.first('title').text()=='Xưởng Gốm Mộc' and any(m.get('charset').lower()=='utf-8' for m in meta) and any(m.get('name')=='viewport' and 'width=device-width' in m.get('content').replace(' ','') for m in meta),'Title, charset và viewport')
sections = main.all('section')
check(header.first('h1').text()=='Xưởng Gốm Mộc' and len(body.all('h1'))==len(body.all('main'))==1 and footer.tag and [n.first('h2').text() for n in sections]==['Chạm tay vào đất','Lịch học cuối tuần','Đăng ký tham gia'],'Các vùng trang, h1 và ba section có h2')
ids = ['gioi-thieu','lich','dang-ky']
check([n.get('id') for n in sections]==ids and [a.get('href') for a in header.first('nav').all('a')]==['#'+i for i in ids],'Ba liên kết nav và id của section theo thứ tự đề')
intro, sched, signup = (sections+[Node()]*3)[:3]
img = intro.first('img')
check(img.get('src') in ('gom.svg','./gom.svg') and (base/'gom.svg').is_file() and img.get('alt').strip() and img.get('width')=='560' and img.get('height')=='130','Ảnh gom.svg, alt và kích thước 560 × 130')
check('12' in intro.first('p').first('strong').text() and len(intro.first('ul').all('li'))==2,'Đoạn giới thiệu có strong và danh sách hai mục')
check(footer.all('hr') and any(a.get('href')=='mailto:gom@example.com' for a in footer.all('a')),'Đường kẻ và liên kết email trong footer')
table = sched.first('table')
rows = table.first('tbody').all('tr')
check([x.text() for x in table.first('thead').first('tr').all('th')]==['Ngày','Khung giờ','Hoạt động','Phí/người'] and len(rows)==2,'Đầu bảng bốn th, thân bảng hai hàng')
cells = [r.all('td th') for r in rows]
check(list(map(len,cells))==[4,3] and cells[0][0].get('rowspan')=='2' and cells[0][0].text()=='Thứ Bảy','Gộp ngày bằng rowspan, bỏ ô thừa ở hàng hai')
def norm(t):
    return re.sub(r'[\s.,]','',t.lower().replace('–','-').replace('₫','đ'))
check([[norm(c.text()) for c in row[-3:]] for row in cells]==[['08:00-10:00','nặncốc','120000đ'],['14:00-16:00','vẽđĩa','150000đ']],'Giờ, hoạt động và phí từng ca')
note = table.first('tfoot').first('tr').all('td th')
check(len(note)==1 and note[0].get('colspan')=='4' and 'nung gốm' in note[0].first('em').text(),'Chân bảng có một ô colspan và ghi chú em')
form = signup.first('form')
check(form.get('method').lower()=='post' and form.get('action')=='/dang-ky' and 'novalidate' not in form.a,'Form POST đúng địa chỉ, bật xác thực')
def fields(name,kind,tag='input'):
    return [n for n in form.all(tag) if n.get('name')==name and (not kind or (n.get('type') or 'text').lower()==kind) and 'disabled' not in n.a]
def required(name,kind,**attrs):
    items = fields(name,kind)
    return len(items)==1 and 'required' in items[0].a and all(items[0].get(k)==v for k,v in attrs.items())
check(required('ho_ten','text',minlength='2',maxlength='50') and required('email','email'),'Họ tên và email bắt buộc, đúng kiểu và độ dài')
tel = next(iter(fields('sdt','tel')),Node())
check(required('sdt','tel') and tel.get('placeholder') and tel.get('pattern').lstrip('^').rstrip('$') in (r'0\d{9}','0[0-9]{9}'),'Điện thoại bắt buộc, placeholder và pattern 10 chữ số bắt đầu bằng 0')
check(required('so_nguoi','number',min='1',max='4',value='1'),'Số người bắt buộc, giới hạn và mặc định')
radios = fields('ca','radio')
check(sorted(n.get('value') for n in radios)==['chieu','sang'] and any('required' in n.a for n in radios) and not any('checked' in n.a for n in radios),'Hai radio cùng nhóm, bắt buộc chọn, ban đầu để trống')
sel = next(iter(fields('kinh_nghiem',None,'select')),Node())
check([(o.get('value'),o.text()) for o in sel.all('option')]==[('moi','Lần đầu'),('da_hoc','Đã từng học')] and any(n.get('maxlength')=='150' for n in fields('ghi_chu',None,'textarea')),'Danh sách kinh nghiệm và giới hạn ghi chú')
check(required('dong_y','checkbox') and 'checked' not in fields('dong_y','checkbox')[0].a,'Ô đồng ý bắt buộc, chưa tích sẵn')
controls = [n for n in form.all('input select textarea') if n.get('type') not in ('submit','reset','hidden','button')]
keys = [n.get('id') for n in controls]
check(len(keys)==len(set(keys))==9 and all(keys) and all(any(l.get('for')==k and l.text() for l in form.all('label')) for k in keys),'Chín ô có id riêng và label for tương ứng')
check({'submit','reset'} <= {(n.get('type') or ('submit' if n.tag=='button' else 'text')).lower() for n in form.all('button input') if 'disabled' not in n.a},'Có nút gửi và nhập lại')
print('\nĐạt %d/20 nhóm kiểm tra. Đối chiếu thêm Mau.png và thử trên trình duyệt.' % sum(checks))
sys.exit(0 if all(checks) else 1)
