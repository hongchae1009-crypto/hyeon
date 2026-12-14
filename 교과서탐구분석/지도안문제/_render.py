import json, re, sys, glob
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

F = '나눔바른고딕'
FIG = '/tmp/claude-0/s/973001187587/scratchpad/jido/fig/'
BLUE = RGBColor(0x1F, 0x3C, 0x88); RED = RGBColor(0xC0, 0x39, 0x2B); GRAY = RGBColor(0x55, 0x55, 0x55)
ORG = RGBColor(0xD3, 0x54, 0x00); PUR = RGBColor(0x7B, 0x1F, 0xA2)


def shade(c, col):
    pr = c._tc.get_or_add_tcPr(); sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear'); sh.set(qn('w:fill'), col); pr.append(sh)


def borders(t, sz=6):
    b = OxmlElement('w:tblBorders')
    for e in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        x = OxmlElement('w:' + e); x.set(qn('w:val'), 'single'); x.set(qn('w:sz'), str(sz)); x.set(qn('w:color'), '000000'); b.append(x)
    t._tbl.tblPr.append(b)


def fixed(t, ws):
    t.autofit = False
    tl = OxmlElement('w:tblLayout'); tl.set(qn('w:type'), 'fixed'); t._tbl.tblPr.append(tl)
    for gc, w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')), ws): gc.set(qn('w:w'), str(int(w * 567)))
    for r in t.rows:
        for c, w in zip(r._tr.findall(qn('w:tc')), ws):
            pr = c.get_or_add_tcPr(); x = pr.find(qn('w:tcW'))
            if x is None: x = OxmlElement('w:tcW'); pr.append(x)
            x.set(qn('w:w'), str(int(w * 567))); x.set(qn('w:type'), 'dxa')


def nosplit(t):
    for r in t.rows:
        pr = r._tr.get_or_add_trPr(); x = OxmlElement('w:cantSplit'); pr.append(x)


TAG = re.compile(r'(<응시자 작성란 ?\d+>|<자료 ?\d+>)')


def runs(p, text, size, bold=False, color=None, italic=False):
    for part in TAG.split(text):
        if not part: continue
        r = p.add_run(part); r.font.size = Pt(size); r.italic = italic
        if part.startswith('<응시자'):
            r.bold = True; r.font.color.rgb = ORG
        elif part.startswith('<자료'):
            r.bold = True; r.font.color.rgb = BLUE
        else:
            r.bold = bold
            if color: r.font.color.rgb = color


def para(container, text='', size=9.5, bold=False, color=None, indent=0, hang=0, align=None, before=0, after=0):
    p = container.add_paragraph() if hasattr(container, 'add_paragraph') else container
    pf = p.paragraph_format; pf.space_before = Pt(before); pf.space_after = Pt(after)
    if indent: pf.left_indent = Cm(indent)
    if hang: pf.first_line_indent = Cm(-hang)
    if align: p.alignment = align
    if text: runs(p, text, size, bold, color)
    return p


def cell_text(cell, text, size=8.5, bold=False, align=None):
    lines = str(text).split('\n')
    for i, ln in enumerate(lines):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        if align: p.alignment = align
        if ln.startswith('•') or ln.startswith('-'):
            p.paragraph_format.left_indent = Cm(0.3); p.paragraph_format.first_line_indent = Cm(-0.3)
        runs(p, ln, size, bold)


def table(doc, rows, ws, size=8.5, head=True, center_cols=()):
    t = doc.add_table(rows=len(rows), cols=len(ws)); borders(t); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j in range(len(ws)):
            v = row[j] if j < len(row) else ''
            c = t.cell(i, j)
            hd = head and i == 0
            cell_text(c, v, size, bold=hd, align=WD_ALIGN_PARAGRAPH.CENTER if (hd or j in center_cols) else None)
            if hd: shade(c, 'E8EEF7')
    fixed(t, ws); nosplit(t)
    return t


def boxed(doc, title, lines, fill='FFFFFF', size=9.3):
    t = doc.add_table(rows=1, cols=1); borders(t, 8); fixed(t, [18.2])
    c = t.cell(0, 0); shade(c, fill)
    p = c.paragraphs[0]
    if title: runs(p, title, size + 0.5, True)
    first = not title
    for ln in lines:
        p = c.paragraphs[0] if first else c.add_paragraph(); first = False
        s = ln.strip()
        if re.match(r'^[가-하]\.', s):
            para(p, s, size, indent=0.95, hang=0.45)
        elif re.match(r'^\d+\.', s):
            para(p, s, size, indent=0.45, hang=0.45, before=2)
        elif s.startswith('**'):
            para(p, s.strip('* '), size, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=2)
        else:
            para(p, s, size)
    return t


def data_block(doc, d):
    t = doc.add_table(rows=1, cols=1); borders(t, 6); fixed(t, [18.2]); nosplit(t)
    c = t.cell(0, 0)
    p = c.paragraphs[0]
    runs(p, f"{d.get('label','')}  {d.get('title','')}", 9.5, True)
    src = d.get('source', '')
    if src:
        r = p.add_run(f"   ({src})"); r.font.size = Pt(7.5); r.font.color.rgb = GRAY
    body = d.get('body', [])
    i = 0
    while i < len(body):
        ln = body[i]
        if ln.strip().startswith('|'):
            rows = []
            while i < len(body) and body[i].strip().startswith('|'):
                cells = [x.strip() for x in body[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-{2,}:?', x) for x in cells if x):
                    rows.append(cells)
                i += 1
            n = max(len(r) for r in rows)
            ws = [17.6 / n] * n
            it = c.add_table(rows=len(rows), cols=n); borders(it, 4)
            for a, row in enumerate(rows):
                for b in range(n):
                    cc = it.cell(a, b)
                    cell_text(cc, row[b] if b < len(row) else '', 8.3, bold=(a == 0), align=WD_ALIGN_PARAGRAPH.CENTER)
                    if a == 0: shade(cc, 'F2F2F2')
            fixed(it, ws)
            c.add_paragraph().paragraph_format.space_after = Pt(0)
            continue
        s = ln.strip()
        if s.startswith('IMG:') or s.startswith('IMGS:'):
            specs = s.split(':', 1)[1].split('|')
            if len(specs) == 1:
                fn, w = specs[0].rsplit(':', 1)
                p = c.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.add_run().add_picture(FIG + fn, width=Cm(min(float(w), 17.4)))
            else:
                it = c.add_table(rows=1, cols=len(specs))
                for k, sp in enumerate(specs):
                    fn, w = sp.rsplit(':', 1)
                    pp = it.cell(0, k).paragraphs[0]; pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    pp.add_run().add_picture(FIG + fn, width=Cm(min(float(w), 17.4 / len(specs) - 0.2)))
                fixed(it, [17.6 / len(specs)] * len(specs))
            i += 1
            continue
        p = c.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        if re.match(r'^(학생|교사|S|T)\s*[A-Z가-힣0-9]*\s*:', s):
            p.paragraph_format.left_indent = Cm(0.3)
        runs(p, s, 8.8)
        i += 1


def problem(doc, x, first):
    if not first:
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    # 머리 띠
    t = doc.add_table(rows=1, cols=2); borders(t, 8); fixed(t, [13.2, 5.0])
    c0, c1 = t.cell(0, 0), t.cell(0, 1); shade(c0, '1F3C88'); shade(c1, 'FFF4E5')
    p = c0.paragraphs[0]; r = p.add_run(f"주제 {x['no']}. {x['topic']}"); r.bold = True; r.font.size = Pt(12); r.font.color.rgb = RGBColor(255, 255, 255)
    p = c0.add_paragraph(); r = p.add_run(f"{x['model']}  ({x.get('rank','')} 추천)"); r.font.size = Pt(9.5); r.font.color.rgb = RGBColor(0xDD, 0xE6, 0xF5)
    p = c1.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"{x['who']} 담당"); r.bold = True; r.font.size = Pt(12); r.font.color.rgb = ORG
    p = c1.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"스터디 {x.get('date','')}"); r.font.size = Pt(9)
    para(doc, '', 4)
    para(doc, x['problem'], 10, bold=False, after=4)
    boxed(doc, '<응시자 작성요령>', x['yoryeong'], 'FFFDF5')
    para(doc, '', 4)
    # 교수·학습 조건
    para(doc, '[교수·학습 조건]', 10.5, True, BLUE, after=2)
    cond = x.get('conditions', {})
    table(doc, [[k, v] for k, v in cond.items()], [3.4, 14.8], 8.5, head=False, center_cols=(0,))
    up = x.get('unit_plan')
    if up:
        para(doc, '단원 지도 계획', 9.5, True, before=4, after=1)
        n = len(up[0]); ws = [2.0] + [(18.2 - 2.0) / (n - 1)] * (n - 1) if n > 1 else [18.2]
        table(doc, up, ws, 8.3, center_cols=(0,))
    mt = x.get('model_table')
    if mt:
        para(doc, f"{x['model']}의 단계", 9.5, True, before=4, after=1)
        table(doc, mt, [3.4, 14.8], 8.3, center_cols=(0,))
    # 자료
    para(doc, '', 4)
    para(doc, '[자료]', 10.5, True, BLUE, after=2)
    for d in x.get('data', []):
        data_block(doc, d)
        para(doc, '', 3)
    # 지도안 틀
    para(doc, '[본시 교수·학습 지도안]', 10.5, True, BLUE, before=2, after=2)
    jd = x.get('jidoan', [])
    if jd:
        ncol = len(jd[0])
        ws = [2.4, 14.6, 1.2] if ncol == 3 else [2.4] + [15.8 / (ncol - 1)] * (ncol - 1)
        table(doc, jd, ws, 8.5, center_cols=(0, 2))
    para(doc, '', 4)
    if x.get('silyeon'):
        boxed(doc, '<수업 실연 조건>', x['silyeon'], 'F5F9FF', 9)
    # 풀이 포인트 (새 쪽)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    kp = x.get('keypoints', [])
    boxed(doc, f"★ 풀이 포인트 — 주제 {x['no']} {x['who']} ({x['model']})  ※ 먼저 직접 작성한 뒤 확인", kp, 'F3FAF3', 9.2)


def build(items, out, cover):
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(1.4); s.top_margin = Cm(1.2); s.bottom_margin = Cm(1.2)
    st = doc.styles['Normal']; st.font.name = F; st.font.size = Pt(9.5)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), F)
    st.paragraph_format.space_after = Pt(0); st.paragraph_format.line_spacing = 1.12
    # 표지·목차
    p = para(doc, cover, 16, True, BLUE, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
    para(doc, '판서 스터디용 — 주제별 2차 지도안 작성 문제 (서원·가현 모형 각 1문제, 모든 단계 작성란)', 9.5, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)
    rows = [['주제', '날짜', '담당', '모형', '작성란']]
    for x in items:
        n = len(set(re.findall(r'<응시자 작성란 ?(\d+)>', ' '.join(x['yoryeong']))))
        rows.append([f"{x['no']}. {x['topic']}", x.get('date', ''), x['who'], f"{x.get('rank','')} {x['model']}", f"{n}개"])
    table(doc, rows, [7.0, 2.4, 1.6, 5.6, 1.6], 8.8, center_cols=(1, 2, 4))
    para(doc, '', 4)
    para(doc, '※ 각 문제 뒤쪽에 ‘풀이 포인트’가 따로 있습니다. 먼저 만능틀에 판서·지도안을 작성한 뒤 확인하세요.', 8.8, color=GRAY)
    for i, x in enumerate(items):
        problem(doc, x, False)
    doc.save(out)


if __name__ == '__main__':
    src, out, cover = sys.argv[1], sys.argv[2], sys.argv[3]
    nos = None; sel = []
    if len(sys.argv) > 4:
        sel = sys.argv[4].split(',')
        nos = set(int(a) for a in sel if a.isdigit()) or {-1}
    items = []
    for f in sorted(glob.glob(src)):
        items += json.load(open(f))
    if nos: items = [x for x in items if x['no'] in nos or f"{x['no']}{x['who']}" in sel]
    if nos and len(sys.argv) > 5 and sys.argv[5] == 'keep':
        order = {k: i for i, k in enumerate(sel)}
        items = [x for x in items if f"{x['no']}{x['who']}" in order]
        seen = {}
        for x in items: seen[f"{x['no']}{x['who']}"] = x
        items = [seen[k] for k in sel if k in seen]
    else:
        items.sort(key=lambda x: (x['no'], 0 if x['who'] == '서원' else 1))
    build(items, out, cover)
    print(out, len(items))
