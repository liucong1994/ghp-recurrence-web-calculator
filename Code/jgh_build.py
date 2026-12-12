# -*- coding: utf-8 -*-
"""Build the JGH submission package (Original Article)."""
import re, json, os, shutil, datetime
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.section import WD_ORIENT, WD_SECTION
from PIL import Image
import jgh_text as J
import ms_text as LONG
from jgh_common import *
from docx_util import three_line

PKG = 'deliver/JGH_submission_GHP_recurrence'
FIG = f'{PKG}/04_Figures'
os.makedirs(FIG, exist_ok=True); os.makedirs(f'{FIG}/vector_PDF_optional', exist_ok=True)
TB = json.load(open('out/tables.json'))

# ---------------- numbering ----------------
BODY = J.INTRO + [t for h, t in J.METHODS] + [t for h, t in J.RESULTS] + J.DISCUSSION
ORDER = citation_order(BODY)
NUM = {k: i + 1 for i, k in enumerate(ORDER)}
assert len(ORDER) == len(set(ORDER)) and set(ORDER) <= set(KEY), 'citation keys'
SUP_T, SUP_F = [], []
for t in [t for h, t in J.RESULTS]:
    for k in re.findall(r'\{S:(\w+)\}', t):
        if k not in SUP_T: SUP_T.append(k)
    for k in re.findall(r'\{SF:(\w+)\}', t):
        if k not in SUP_F: SUP_F.append(k)
TS = {k: i + 1 for i, k in enumerate(SUP_T)}; FS = {k: i + 1 for i, k in enumerate(SUP_F)}
def sup(text):
    text = re.sub(r'\{S:(\w+)\}', lambda m: f'Table S{TS[m.group(1)]}', text)
    return re.sub(r'\{SF:(\w+)\}', lambda m: f'Figure S{FS[m.group(1)]}', text)
TABKEY = {'lost': ['S2'], 'kappa': ['S1'], 'byyear': ['SY'], 'byoutcome': ['S3'], 'coefs': ['S5x'], 'period': ['S9'], 'addval': ['S5'],
          'risk': ['T4', 'T4b'], 'sens': ['S4'], 'subgroup': ['S8'], 'dose': ['S6'], 'biomarker': ['S7']}

def strip(s): return re.sub(r'\{[^}]+\}', '', s)
WC_MAIN = sum(len(strip(sup(x)).split()) for x in BODY)
WC_ABS = sum(len(t.split()) for h, t in J.ABSTRACT)
assert WC_MAIN <= 3000 and WC_ABS <= 250 and len(J.TITLE) <= 120 and len(J.RUNNING) < 40

def table_obj(key, label):
    T = dict(TB[key]); T['rows'] = [[usify(c) for c in r] for r in T['rows']]
    T['header'] = [usify(h) for h in T['header']]
    t = re.sub(r'^(Supplementary Table S\w+|Table 4 \(continued\)|Table \d+)\.\s*', '', T['title'])
    T['title'] = f'{label}. ' + usify(t) if not label.endswith('(continued)') else f'{label}. ' + usify(t)
    note = usify(T.get('note') or '')
    note = note.replace('the nomogram (Figure 3)', 'the nomogram (Figure 2) and the web calculator (Data S1)')
    ADD = {'T1': ' BMI, body mass index; SD, standard deviation.',
           'T2': ' BMI, body mass index; LASSO, least absolute shrinkage and selection operator; SE, standard error.',
           'T3': ' BMI, body mass index; CI, confidence interval; PPI, proton pump inhibitor.'}
    note = note.rstrip() + ADD.get(key, '')
    note = note.replace('Disagreements in the final values', 'Disagreements in the final values')
    T['note'] = note
    if key == 'S8':
        rep = {'Hp current': 'Current H. pylori infection', 'Hp negative/eradicated': 'No current H. pylori infection',
               'Complete resection': 'No residual untreated polyps', 'Residual polyps': 'Residual untreated polyps',
               'Age >=60': 'Age ≥60', 'Size >=10 mm': 'Size ≥10 mm'}
        T['rows'] = [[rep.get(r[0], r[0])] + r[1:] for r in T['rows']]
    return T

def scale(widths, total):
    s = sum(widths); return [w * total / s for w in widths]

def put_table(d, T, total_w=16.0, fs=9, ls=1.0, newpage=False):
    n0 = len(d.paragraphs)
    three_line(d, T['header'], T['rows'], T['title'], T.get('note'), scale(T['widths'], total_w), min(fs, T.get('fs', fs) + 0.5), tuple(T.get('bold_rows', ())), ls)
    if newpage: d.paragraphs[n0].paragraph_format.page_break_before = True

# ---------------- figures for review (300 dpi copies embedded) ----------------
for n in range(1, 5):
    shutil.copy(f'fig_jgh/Figure{n}.tif', f'{FIG}/Figure{n}.tif')
    shutil.copy(f'fig_jgh/Figure{n}.pdf', f'{FIG}/vector_PDF_optional/Figure{n}.pdf')
    im = Image.open(f'fig_jgh/Figure{n}.png').convert('RGB'); w, h = im.size
    im.resize((w // 2, h // 2), Image.LANCZOS).save(f'/tmp/jgh_fig{n}_review.png', dpi=(300, 300))
for k, f in J.SUPP_FIG_FILES.items():
    im = Image.open(f'fig/{f}.png').convert('RGB'); w, h = im.size
    im.resize((w // 2, h // 2), Image.LANCZOS).save(f'/tmp/jgh_sfig_{k}.png', dpi=(300, 300))

# ---------------- title page content ----------------
def title_page(d, standalone=False):
    p = d.add_paragraph(); r = p.add_run('Original Article'); r.italic = True
    p = d.add_paragraph(); p.paragraph_format.space_before = Pt(6); r = p.add_run(J.TITLE); r.bold = True; r.font.size = Pt(14)
    labeled(d, 'Short running title:', J.RUNNING + f' ({len(J.RUNNING)} characters including spaces)')
    labeled(d, 'Authors:', '[First name Family name]¹, [First name Family name]¹, … [First name Family name]¹*')
    labeled(d, 'Institutional addresses:', '¹ [Department of Gastroenterology, Hospital name, University, City, Province, Postal code, China]. The work was carried out at this institution.')
    labeled(d, 'Corresponding author:', '*[Full name, degree], [Department, Hospital, full postal address, City, Postal code, China]. Email: [address]; Telephone: [+86 …]; Fax: [+86 …].')
    labeled(d, 'ORCID:', '[Corresponding author ORCID iD] (all authors are encouraged to provide ORCID iDs in the submission system).')
    labeled(d, 'Word count:', f'Abstract {WC_ABS} words; main text (Introduction to Discussion) {WC_MAIN} words.')
    labeled(d, 'Display items:', f'3 tables and 4 figures in the main text; Supporting Information contains Methods S1, Tables S1–S{len(SUP_T)}, Figures S1–S{len(SUP_F)} and Data S1 (web calculator).')
    labeled(d, 'References:', f'{len(ORDER)}.')
    labeled(d, 'Keywords:', J.KEYWORDS + ' (MeSH terms).')
    if standalone:
        for h, t in J.ACK:
            if h in ('Funding', 'Conflict of interest', 'Ethics statement', 'Data availability statement'):
                labeled(d, h + ':', t)

# ---------------- 03 main document ----------------
d = base(size=12, spacing=2.0)
add_line_numbers(d.sections[0])
title_page(d)
heading(d, 'Abstract', before=0).paragraph_format.page_break_before = True
for h, t in J.ABSTRACT:
    p = d.add_paragraph(); r = p.add_run(h + ': '); r.bold = True; add_runs(p, t)
p = d.add_paragraph(); p.paragraph_format.space_before = Pt(6); r = p.add_run('Keywords: '); r.bold = True; p.add_run(J.KEYWORDS)
heading(d, 'Introduction', before=0).paragraph_format.page_break_before = True
for x in J.INTRO: para(d, x, NUM)
heading(d, 'Methods')
for h, t in J.METHODS:
    if h: heading(d, h, size=12, italic=True, before=8)
    para(d, sup(t), NUM)
heading(d, 'Results')
for h, t in J.RESULTS:
    if h: heading(d, h, size=12, italic=True, before=8)
    para(d, sup(t), NUM)
heading(d, 'Discussion')
for x in J.DISCUSSION: para(d, x, NUM)
heading(d, 'Acknowledgments and potential conflicts of interest')
for h, t in J.ACK:
    labeled(d, h + '.', t)
heading(d, 'References', before=0).paragraph_format.page_break_before = True
REFS = []
for k in ORDER:
    s = jgh_ref(k); REFS.append(s)
    p = d.add_paragraph(f'{NUM[k]} {s}'); p.paragraph_format.left_indent = Cm(0.75); p.paragraph_format.first_line_indent = Cm(-0.75)
heading(d, 'Figure legends', before=0).paragraph_format.page_break_before = True
for h, t in J.FIG_LEGENDS:
    labeled(d, h + '.', t)
for key, label in [('T1', 'Table 1'), ('T2', 'Table 2'), ('T3', 'Table 3')]:
    put_table(d, table_obj(key, label), 16.0, fs=9, ls=1.5, newpage=True)
for n in range(1, 5):
    p = d.add_paragraph(); p.paragraph_format.page_break_before = True; p.add_run(f'Figure {n}').bold = True
    d.add_picture(f'/tmp/jgh_fig{n}_review.png', width=Cm(15.5 if n != 1 else 12.5))
italicize_doc(d)
d.save(f'{PKG}/03_Main_document.docx')

# ---------------- 02 title page ----------------
d = base(size=12, spacing=2.0); title_page(d, True)
for h, t in J.ACK:
    if h not in ('Funding', 'Conflict of interest', 'Ethics statement', 'Data availability statement'):
        labeled(d, h + ':', t)
italicize_doc(d); d.save(f'{PKG}/02_Title_page.docx')

# ---------------- 05 Supporting Information ----------------
def cite_br(text):
    return re.sub(r'\s?\{([a-z0-9,]+)\}', lambda m: ' [' + compress([NUM[k] for k in m.group(1).split(',')]) + ']', text)
d = base(size=11, spacing=1.5)
p = d.add_paragraph(); r = p.add_run('Supporting Information'); r.bold = True; r.font.size = Pt(14)
p = d.add_paragraph(); r = p.add_run(J.TITLE); r.italic = True
para(d, f'Contents: Methods S1 (detailed methods); Tables S1–S{len(SUP_T)}; Figures S1–S{len(SUP_F)}. Data S1 (web calculator) is supplied as a separate HTML file. Reference numbers in square brackets refer to the reference list of the main article.', indent=False)
heading(d, 'Methods S1. Detailed methods')
for h, t in J.METHODS_S1:
    if h: heading(d, usify(h), size=11, italic=True, before=8)
    para(d, usify(sup(cite_br(t))), None)
order_tabs = []
for k in SUP_T:
    order_tabs += [(TABKEY[k][0], f'Table S{TS[k]}')]
    if k == 'risk':
        order_tabs += [('T4b', f'Table S{TS[k]} (continued)')]
for key, label in order_tabs:
    T = table_obj(key, label)
    if key in ('S4', 'SY'):
        sec = d.add_section(WD_SECTION.NEW_PAGE); sec.orientation = WD_ORIENT.LANDSCAPE; sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
        put_table(d, T, 24.5, fs=8)
        sec = d.add_section(WD_SECTION.NEW_PAGE); sec.orientation = WD_ORIENT.PORTRAIT; sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    else:
        put_table(d, T, 16.0, fs=9, newpage=(key != 'T4b'))
for k in SUP_F:
    p = d.add_paragraph(); p.paragraph_format.page_break_before = True; r = p.add_run(f'Figure S{FS[k]}. '); r.bold = True; p.add_run(usify(J.SUPP_FIG_LEGENDS[k]))
    d.add_picture(f'/tmp/jgh_sfig_{k}.png', width=Cm(16 if k == 'lasso' else 14))
italicize_doc(d); d.save(f'{PKG}/05_Supporting_Information.docx')

# ---------------- 06 Data S1 calculator ----------------
shutil.copy('deliver/WebCalculator/GHP_recurrence_calculator.html', f'{PKG}/06_Data_S1_web_calculator.html')

# ---------------- 07 TRIPOD+AI checklist ----------------
TR = json.load(open('tripod_items.json'))
LOC = {'1': 'Title page (title)', '2': 'Abstract; see TRIPOD+AI for Abstracts below',
 '3a': 'Introduction, paragraphs 1–3 (no existing model for GHP recurrence)', '3b': 'Introduction, paragraph 3; Methods, Predictors and outcome (intended use and users)',
 '3c': f'Not examined; performance by sex and age in Table S{TS["subgroup"]}', '4': 'Introduction, paragraph 3',
 '5a': f'Methods, Study design and participants; Methods S1; Table S{TS["byyear"]} (cohort and follow-up by year)', '5b': 'Methods, Study design and participants (2018–2023; follow-up to 31 December 2024)',
 '6a': 'Methods, Study design and participants (single [tertiary referral] center, China)', '6b': 'Methods, Study design and participants; Figure 1',
 '6c': 'Methods, Endoscopic assessment (resection methods); Results, Study population (H. pylori eradication)',
 '7': 'Methods S1 (double reading, adjudication, coding); not assessed by sociodemographic group',
 '8a': 'Methods, Predictors and outcome; Methods S1', '8b': 'Methods, Predictors and outcome (three adjudicating gastroenterologists, experience stated); demographic characteristics of assessors not reported',
 '8c': 'Methods, Predictors and outcome (adjudicators blinded to predictors)', '9a': 'Methods, Predictors and outcome; Methods S1',
 '9b': 'Methods, Predictors and outcome; Methods S1 (definitions and timing)', '9c': f'Methods, Endoscopic assessment (two endoscopists, experience stated); Table S{TS["kappa"]} (inter-reader agreement); demographic characteristics of readers not reported',
 '10': 'Methods, Sample size', '11': 'Methods, Study design and participants (pre-screening exclusions not counted; 639 patients without in-window endoscopy); Statistical analysis (unknown post-eradication status); Discussion (selection and verification bias)',
 '12a': 'Methods, Study design and participants (temporal split); Statistical analysis', '12b': 'Methods, Statistical analysis (linear terms); Methods S1 (restricted cubic spline check for BMI)',
 '12c': 'Methods, Statistical analysis; Methods S1', '12d': 'Not applicable (single center)', '12e': 'Methods, Statistical analysis',
 '12f': f'Methods, Statistical analysis (logistic recalibration of the development model); Methods S1 and Table S{TS["coefs"]} (model updated in the combined cohort)', '12g': f'Methods, Statistical analysis; Table S{TS["coefs"]} (equations); Data S1 (calculator)',
 '13': 'Not applicable (no class-imbalance methods used)', '14': f'No specific fairness methods; subgroup performance in Table S{TS["subgroup"]}',
 '15': 'Methods, Statistical analysis (predicted probabilities; risk groups and rationale for cut-points)',
 '16': 'Results, Study population; Table 1 (differences between periods, including endoscope system)', '17': 'Methods, Study design and participants; Ethics statement',
 '18a': 'Funding statement', '18b': 'Conflict of interest statement', '18c': 'Registration and patient involvement statement (no prospective protocol; analysis plan documented after the analyses, available from the corresponding author); Methods S1 (hierarchy of analyses)',
 '18d': 'Registration and patient involvement statement; Abstract (not registered)', '18e': 'Data availability statement', '18f': 'Data availability statement',
 '19': 'Registration and patient involvement statement', '20a': 'Results, Study population and Recurrence; Figure 1',
 '20b': f'Results, Study population; Table 1; Tables S{TS["lost"]} and S{TS["byyear"]}', '20c': 'Table 1', '21': 'Results; Tables 2 and 3',
 '22': f'Table S{TS["coefs"]}; Figure 2 (nomogram of the development model); Data S1', '23a': f'Table 3; Figure 3; Table S{TS["subgroup"]}', '23b': 'Not applicable (single center)',
 '24': f'Results, Internal and temporal validation; Tables S{TS["coefs"]} and S{TS["addval"]}', '25': 'Discussion', '26': 'Discussion (limitations paragraph)',
 '27a': 'Data S1 (all inputs required; warning for BMI outside the development range)', '27b': 'Methods, Predictors and outcome (intended users); Data S1',
 '27c': 'Discussion (external validation and prospective evaluation)'}
ALOC = {'1': 'Title', '2': 'Background and Aim', '3': 'Background and Aim', '4': 'Methods', '5': 'Methods (single-center Chinese cohort)', '6': 'Methods',
 '7': 'Methods (penalized regression, bootstrap stability selection, bootstrap shrinkage)',
 '8': 'Results (AUC, calibration slope, net benefit)', '9': 'Results', '10': 'Results',
 '11': 'Results (AUC and calibration slope with 95% confidence intervals)', '12': 'Conclusions', '13': 'Methods (study not registered)'}
d = base(size=10, spacing=1.15, margins=2.0)
p = d.add_paragraph(); r = p.add_run('TRIPOD+AI checklist'); r.bold = True; r.font.size = Pt(13)
para(d, f'Manuscript: {J.TITLE}. Checklist items reproduced from Collins GS et al. BMJ 2024;385:e078378 (CC BY). D, development; E, evaluation. Locations refer to section headings because page numbers change during typesetting.', indent=False, size=9)
rows, sect = [], ''
for r_ in TR[0][1:]:
    if len(r_) == 1: sect = r_[0]; rows.append([r_[0], '', '', '', '']); continue
    if len(r_) == 4: topic, item, de, txt = r_
    else: topic, (item, de, txt) = '', r_[-3:]
    rows.append([topic, item, de, txt, LOC.get(item, '')])
FOOT = json.load(open('tripod_foot.json'))
three_line(d, ['Section/topic', 'Item', 'D/E', 'Checklist item', 'Location in manuscript'], rows, None, ' '.join(FOOT['1']), [2.6, 1.0, 1.1, 7.4, 4.9], 8)
p = d.add_paragraph(); p.paragraph_format.space_before = Pt(12); r = p.add_run('TRIPOD+AI for Abstracts'); r.bold = True
rows = []
for r_ in TR[1][1:]:
    if len(r_) == 1: rows.append([r_[0], '', '']); continue
    rows.append([r_[0], r_[1], ALOC.get(r_[0], '')])
three_line(d, ['Item', 'Checklist item', 'Location in abstract'], rows, None, ' '.join(FOOT['2']), [1.6, 11.0, 4.4], 8)
d.save(f'{PKG}/07_TRIPOD_AI_checklist.docx')

# ---------------- 08 suggested reviewers ----------------
d = base(size=11, spacing=1.3)
p = d.add_paragraph(); r = p.add_run('Suggested reviewers'); r.bold = True; r.font.size = Pt(13)
para(d, 'The following experts have published on recurrence, neoplastic transformation or H. pylori-related regression of gastric hyperplastic polyps. Affiliations are taken from the PubMed records of the cited articles. The authors must confirm current e-mail addresses and that none of the suggested reviewers has collaborated with any author in recent years.', indent=False)
REV = [('Ji Yong Ahn', 'Department of Gastroenterology, Asan Medical Center, University of Ulsan College of Medicine, Seoul, Korea', 'ji110@hanmail.net (listed in PMID 37438481)', 'Corresponding author of the largest cohort on recurrence of resected GHPs >1 cm (Surg Endosc 2023) and first author of a study on neoplasms in large GHPs (Gastrointest Endosc 2014).'),
       ('Su Youn Nam', 'Department of Gastroenterology, Kyungpook National University Hospital Chilgok, Daegu, Korea', 'nam20131114@gmail.com (listed in PMID 31974914)', 'Randomized trial of H. pylori eradication and GHP regression (Dig Dis Sci 2020) and a cohort on eradication and GHP recurrence (Korean J Intern Med 2023).'),
       ('Mathieu Pioche', 'Hospices Civils de Lyon, Hôpital Edouard Herriot, Department of Hepato-Gastroenterology and Digestive Endoscopy, Lyon, France', '[to be added]', 'Senior author of the European multicenter study of neoplastic change and recurrence in large GHPs (Endoscopy 2020).'),
       ('Wladyslaw Januszewicz', 'Department of Gastroenterology, Hepatology and Clinical Oncology, Centre of Postgraduate Medical Education, Warsaw, Poland', '[to be added]', 'Senior author of a registry-linked cohort on malignant progression and recurrence after treatment of GHPs (Endoscopy 2025).'),
       ('Irene Gullo', 'Department of Pathology, Faculty of Medicine of the University of Porto, Porto, Portugal', '[to be added]', 'Senior author of a systematic review and meta-analysis of neoplastic transformation of GHPs (Histopathology 2026).')]
three_line(d, ['Name', 'Affiliation', 'E-mail', 'Relevant expertise'], [list(x) for x in REV], None, None, [2.8, 5.2, 3.6, 5.4], 9)
italicize_doc(d); d.save(f'{PKG}/08_Suggested_reviewers.docx')

# ---------------- 01 cover letter ----------------
d = base(size=11.5, spacing=1.25, margins=2.5)
for line in ['[Corresponding author name]', '[Department of Gastroenterology, Hospital, address, City, Postal code, China]', '[Email] · [Telephone]', '', '11 December 2026', '',
             'Editor-in-Chief', 'Journal of Gastroenterology and Hepatology', '']:
    d.add_paragraph(line)
d.add_paragraph('Dear Editor-in-Chief,')
CL = [
 f'We submit our manuscript entitled "{J.TITLE}" for consideration as an Original Article in the Journal of Gastroenterology and Hepatology.',
 'Gastric hyperplastic polyps are commonly resected, and recurrence after resection is frequent, yet surveillance after resection is not tailored to recurrence risk and no validated risk tool exists. Previous studies were small, restricted to large polyps or to H. pylori-infected patients, and reported individual risk factors rather than a multivariable prediction model.',
 'In a cohort of 1004 patients who underwent endoscopic resection of hyperplastic polyps ≥5 mm, we developed a model for recurrence at the first surveillance endoscopy and tested it in a later period at the same center. Ten routinely available clinical, medication and endoscopic features stratified risk: observed recurrence was 8.1%, 20.0% and 33.3% in the low-, intermediate- and high-risk groups of the validation cohort, and the model gave a higher net benefit than uniform surveillance. We also found associations of recurrence with proton pump inhibitor use and with metabolic burden, whereas H. pylori status, polyp size and resection method contributed little. To our knowledge, this is the first prediction model and web calculator for recurrence of gastric hyperplastic polyps.',
 'We have reported the limitations openly. Discrimination fell from 0.78 to 0.68 at temporal validation, and the calibration slope of 0.60 showed overly extreme predictions. The nomogram and the web calculator (Data S1) therefore present the development model that was actually validated, together with its recalibrated estimate; the model updated in the combined cohort is reported only in the Supporting Information, for future external validation. Because follow-up ended before every 2023 patient had completed the 24-month surveillance window, we report the cohort by year of resection and show in a simulation that this truncation hardly changes discrimination. Anticoagulant use was retained as a predictor because the validation data played no part in its selection; a model without it performed similarly and is reported as a sensitivity analysis. We state that external validation is needed. The study follows the TRIPOD+AI statement (checklist enclosed), and the calculator reproduces the published predictions exactly.',
 'We believe the work will interest the Journal\'s readers in Asia-Pacific and beyond, where gastric polyps are frequently found at endoscopy and endoscopy capacity for surveillance is limited.',
 'This manuscript is original, has not been published previously and is not under consideration elsewhere. All authors have read and approved the submission and agree with its contents. The study was approved by [ethics committee] (approval no. [XXXX]) with a waiver of informed consent. The authors declare no conflicts of interest. Statistical code, figures and a draft of the manuscript were prepared with the assistance of an AI research assistant (ClawsGO Science Agent); the authors verified all analyses and take full responsibility for the content. Suggested reviewers are listed in a separate file.',
 'Thank you for considering our manuscript.']
for x in CL:
    p = d.add_paragraph(); add_runs(p, x); p.paragraph_format.space_after = Pt(8)
for line in ['Yours sincerely,', '', '[Signature]', '[Full name, degree]', '[Title, Department, Hospital]', 'On behalf of all authors']:
    d.add_paragraph(line)
italicize_doc(d); d.save(f'{PKG}/01_Cover_letter.docx')

json.dump({'order': ORDER, 'refs': REFS, 'wc_main': WC_MAIN, 'wc_abs': WC_ABS, 'supT': SUP_T, 'supF': SUP_F}, open('out/jgh_build.json', 'w'), ensure_ascii=False, indent=1)
print('refs', len(ORDER), 'main words', WC_MAIN, 'abstract', WC_ABS, 'title chars', len(J.TITLE))
print('supp tables', [(k, TS[k]) for k in SUP_T]); print('supp figs', [(k, FS[k]) for k in SUP_F])
