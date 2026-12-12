from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
def set_cell_border(cell, **kw):
    tcPr=cell._tc.get_or_add_tcPr(); b=tcPr.find(qn('w:tcBorders'))
    if b is None: b=OxmlElement('w:tcBorders'); tcPr.append(b)
    for edge in ('top','left','bottom','right','insideH','insideV'):
        v=kw.get(edge,{'val':'nil'})
        el=b.find(qn('w:'+edge))
        if el is None: el=OxmlElement('w:'+edge); b.append(el)
        for k,val in v.items(): el.set(qn('w:'+k),str(val))
def three_line(doc, header, rows, title=None, note=None, widths=None, fs=8.5, bold_rows=()):
    if title:
        p=doc.add_paragraph(); r=p.add_run(title); r.bold=True; r.font.size=Pt(10); p.paragraph_format.space_after=Pt(4); p.paragraph_format.keep_with_next=True
    t=doc.add_table(rows=1+len(rows), cols=len(header)); t.alignment=WD_TABLE_ALIGNMENT.CENTER
    tblPr=t._tbl.tblPr; tb=OxmlElement('w:tblBorders')
    for e in ('top','left','bottom','right','insideH','insideV'):
        x=OxmlElement('w:'+e); x.set(qn('w:val'),'nil'); tb.append(x)
    tblPr.append(tb)
    thick={'val':'single','sz':12,'color':'000000'}; thin={'val':'single','sz':6,'color':'000000'}
    for i,row in enumerate([header]+rows):
        for j,txt in enumerate(row):
            c=t.cell(i,j); c.text=''; p=c.paragraphs[0]; run=p.add_run(str(txt)); run.font.size=Pt(fs)
            p.paragraph_format.space_after=Pt(0); p.paragraph_format.space_before=Pt(0); p.paragraph_format.line_spacing=1.0; p.paragraph_format.first_line_indent=Cm(0)
            if i==0: run.bold=True
            if i-1 in bold_rows and i>0: run.bold=True
            p.alignment=WD_ALIGN_PARAGRAPH.LEFT if j==0 else WD_ALIGN_PARAGRAPH.CENTER
            kw={}
            if i==0: kw['top']=thick; kw['bottom']=thin
            if i==len(rows): kw['bottom']=thick
            set_cell_border(c,**kw)
    if widths:
        t.autofit=False
        lay=OxmlElement('w:tblLayout'); lay.set(qn('w:type'),'fixed'); tblPr.append(lay)
        grid=t._tbl.tblGrid
        for j,gc in enumerate(grid.findall(qn('w:gridCol'))): gc.set(qn('w:w'),str(int(widths[j]*567)))
        for j,w in enumerate(widths):
            for i in range(len(rows)+1): t.cell(i,j).width=Cm(w)
    if note:
        p=doc.add_paragraph(); r=p.add_run(note); r.font.size=Pt(8); p.paragraph_format.space_after=Pt(10)
    return t
def base_doc(font='Times New Roman', size=11, east='宋体'):
    d=Document(); st=d.styles['Normal']; st.font.name=font; st.font.size=Pt(size)
    st.element.rPr.rFonts.set(qn('w:eastAsia'),east)
    for s in d.sections: s.left_margin=s.right_margin=Cm(2.2); s.top_margin=s.bottom_margin=Cm(2.2)
    return d
