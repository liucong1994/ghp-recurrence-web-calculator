# -*- coding: utf-8 -*-
"""Shared helpers for the JGH submission package (US spelling, references, docx formatting)."""
import re, json, copy
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

US = [("Dyslipidaemia", "Dyslipidemia"), ("dyslipidaemia", "dyslipidemia"), ("anaemia", "anemia"), ("Anaemia", "Anemia"),
      ("unpenalised", "unpenalized"), ("Unpenalised", "Unpenalized"), ("penalised", "penalized"), ("Penalised", "Penalized"),
      ("analysed", "analyzed"), ("Analysed", "Analyzed"), ("randomised", "randomized"), ("Randomised", "Randomized"),
      ("oesophago", "esophago"), ("Oesophago", "Esophago"), ("centre", "center"), ("Centre", "Center"),
      ("colour", "color"), ("tumour", "tumor"), ("haemorrhag", "hemorrhag"), ("characterised", "characterized"),
      ("standardised", "standardized"), ("behaviour", "behavior"), ("favour", "favor"), ("modelled", "modeled"),
      ("labelled", "labeled"), ("grey", "gray"), ("organis", "organiz"), ("summaris", "summariz"), ("recognis", "recogniz"), ("anonymis", "anonymiz"), ("Anonymis", "Anonymiz")]

def usify(s):
    if not isinstance(s, str):
        return s
    for a, b in US:
        s = s.replace(a, b)
    return s

# ---------------- references ----------------
KEY = {'carmack': '19491866', 'sonnenberg': '25458775', 'abraham': '11257625', 'markowski': '27833379', 'ferreira': '42363644',
       'zhang': '39554740', 'goddard': '20675692', 'buchner': '41711625', 'forte': '32120411', 'joao': '34604464',
       'turkot': '40489992', 'kim': '37438481', 'cho': '36437035', 'ohkusa': '9841603', 'nam20': '31974914',
       'ouyang': '34333811', 'hongo': '20177714', 'kroupa': '37395234', 'tripod': '38626948', 'kimura': 'KIMURA',
       'esposito': '30577062', 'maps3': '40112834', 'landis': '843571', 'riley19': '30357870', 'riley21': '34031906',
       'pavlou': '26264962', 'steyerberg': '24898551', 'vancalster': '31842878', 'vickers': '17099194', 'ahn': '24929480',
       'nikaido': '34107516', 'maastricht': '35944925', 'meinshausen': 'MEINSHAUSEN'}
META = json.load(open('analysis/pubmed_meta.json'))

def expand_pages(pg):
    m = re.match(r'^([a-zA-Z]?)(\d+)-([a-zA-Z]?)(\d+)(.*)$', pg or '')
    if not m:
        return pg
    p1, a, p2, b, rest = m.groups()
    if not p2 and len(b) < len(a):
        b = a[:len(a) - len(b)] + b
    return f"{p1}{a}–{p2}{b}{rest}"

def jgh_ref(key):
    """Reference in JGH (Vancouver) style: all authors if <=6, else first three + et al.; MEDLINE abbreviations."""
    pm = KEY[key]
    if pm == 'MEINSHAUSEN':
        return 'Meinshausen N, Bühlmann P. Stability selection. J R Stat Soc Series B Stat Methodol 2010; 72: 417–473. doi: 10.1111/j.1467-9868.2010.00740.x'
    if pm == 'KIMURA':
        return 'Kimura K, Takemoto T. An endoscopic recognition of the atrophic border and its significance in chronic gastritis. Endoscopy 1969; 1: 87–97. doi: 10.1055/s-0028-1098086'
    m = META[pm]
    au = [a for a in m['authors'] if a]
    a = ', '.join(au) if len(au) <= 6 else ', '.join(au[:3]) + ' et al'
    title = m['title'].strip().rstrip('.')
    yr = m['date'][:4]
    if pm == '42363644':
        loc = f"{yr}. Published online ahead of print"
    else:
        loc = f"{yr}; {m['vol']}: {expand_pages(m['pages'])}" if m['vol'] else f"{yr}; {expand_pages(m['pages'])}"
    s = f"{a}. {title}. {m['journal']} {loc}."
    doi = m['doi'] or {'843571': '10.2307/2529310'}.get(pm, '')
    if doi:
        s += f" doi: {doi}"
    return usify_title(s)

def usify_title(s):
    # reference titles are reproduced exactly as published (no spelling change)
    return s

def compress(ns):
    ns = sorted(set(ns)); out = []; i = 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
            j += 1
        out.append(f"{ns[i]}–{ns[j]}" if j - i >= 2 else (f"{ns[i]},{ns[j]}" if j > i else f"{ns[i]}"))
        i = j + 1
    return ','.join(out)

def citation_order(paragraphs):
    order = []
    for para in paragraphs:
        for grp in re.findall(r'\{([a-z0-9,]+)\}', para):
            for k in grp.split(','):
                if k not in order:
                    order.append(k)
    return order

# ---------------- docx helpers ----------------
ITAL = [r'Helicobacter pylori', r'H\. pylori']

def add_runs(p, text, num=None, size=None, bold=False, italic_terms=True):
    """Add text to paragraph p: {key,key} -> superscript citation numbers; italicize H. pylori."""
    parts = re.split(r'(\{[a-z0-9,]+\})', text)
    for part in parts:
        if not part:
            continue
        m = re.match(r'^\{([a-z0-9,]+)\}$', part)
        if m and num is not None:
            r = p.add_run(compress([num[k] for k in m.group(1).split(',')]))
            r.font.superscript = True
            if size: r.font.size = Pt(size)
            continue
        segs = re.split('(' + '|'.join(ITAL) + ')', part) if italic_terms else [part]
        for sg in segs:
            if not sg:
                continue
            r = p.add_run(sg)
            r.bold = bold
            if italic_terms and re.fullmatch('|'.join(ITAL), sg):
                r.italic = True
            if size: r.font.size = Pt(size)
    return p

def italicize_doc(doc):
    """Split runs in all paragraphs (incl. table cells) so that H. pylori appears in italics."""
    pat = re.compile('(' + '|'.join(ITAL) + ')')
    def paras():
        for p in doc.paragraphs:
            yield p
        for t in doc.tables:
            for row in t.rows:
                for c in row.cells:
                    for p in c.paragraphs:
                        yield p
    for p in paras():
        for r in list(p.runs):
            if not pat.search(r.text) or r.italic:
                continue
            segs = [s for s in pat.split(r.text) if s]
            r.text = segs[0]
            if pat.fullmatch(segs[0]):
                r.italic = True
            anchor = r._r
            for sg in segs[1:]:
                nr = copy.deepcopy(r._r)
                anchor.addnext(nr)
                anchor = nr
                from docx.text.run import Run
                run = Run(nr, p)
                run.text = sg
                run.italic = True if pat.fullmatch(sg) else r.italic
    return doc

def base(size=12, font='Times New Roman', spacing=2.0, margins=2.5):
    d = Document()
    st = d.styles['Normal']; st.font.name = font; st.font.size = Pt(size)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    st.paragraph_format.line_spacing = spacing; st.paragraph_format.space_after = Pt(0)
    for s in d.sections:
        s.page_height = Cm(29.7); s.page_width = Cm(21.0)
        s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(margins)
    add_page_numbers(d.sections[0])
    return d

def add_page_numbers(section):
    p = section.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(); f1 = OxmlElement('w:fldChar'); f1.set(qn('w:fldCharType'), 'begin')
    it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = 'PAGE'
    f2 = OxmlElement('w:fldChar'); f2.set(qn('w:fldCharType'), 'end')
    r._r.append(f1); r._r.append(it); r._r.append(f2)

def add_line_numbers(section):
    sp = section._sectPr
    ln = OxmlElement('w:lnNumType'); ln.set(qn('w:countBy'), '1'); ln.set(qn('w:restart'), 'continuous'); ln.set(qn('w:distance'), '284')
    # lnNumType must precede pgNumType/cols etc.; inserting after pgMar keeps schema order valid
    pgmar = sp.find(qn('w:pgMar'))
    if pgmar is not None:
        pgmar.addnext(ln)
    else:
        sp.append(ln)

def heading(d, text, size=12, italic=False, before=12, center=False):
    p = d.add_paragraph(); r = p.add_run(text); r.bold = True; r.italic = italic; r.font.size = Pt(size)
    p.paragraph_format.space_before = Pt(before); p.paragraph_format.keep_with_next = True
    if center: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p

def para(d, text, num=None, indent=True, size=None, align=None):
    p = d.add_paragraph()
    add_runs(p, text, num, size)
    if indent: p.paragraph_format.first_line_indent = Cm(0.75)
    if align == 'c': p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p

def labeled(d, label, text, num=None, size=None):
    p = d.add_paragraph(); r = p.add_run(label + ' '); r.bold = True
    if size: r.font.size = Pt(size)
    add_runs(p, text, num, size)
    return p
