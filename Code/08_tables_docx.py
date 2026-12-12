import pandas as pd, numpy as np, json
from docx.shared import Pt
from docx.enum.section import WD_ORIENT
from docx_util import three_line, base_doc
R=json.load(open('out/results_main.json')); FB=json.load(open('out/fullboot.json')); EX=json.load(open('out/extra.json')); S=json.load(open('out/results_sens.json')); RV=json.load(open('out/review_analyses.json')); RX=json.load(open('out/review_extra.json')); NB=json.load(open('out/review_nb.json'));
def f2(x): return f"{x:.2f}"
def f3(x): return f"{x:.3f}"
def pf(p): return '<0.001' if p<0.001 else f"{p:.3f}"
def orci(o,l,h): return f"{o:.2f} ({l:.2f}–{h:.2f})"
TABLES={}
# ---- Table 1
T1=pd.read_csv('out/table1.csv',dtype=str).fillna('')
rows=T1.values.tolist()
TABLES['T1']=dict(title='Table 1. Baseline characteristics of patients in the development and temporal validation cohorts',
 header=['Characteristic','Overall (n = 946)','Development cohort, 2018–2021 (n = 669)','Temporal validation cohort, 2022–2023 (n = 277)','P value'],rows=rows,
 note='Data are n (%), mean ± SD or median (interquartile range). P values are from the χ² test for categorical variables (with Yates continuity correction for 2 × 2 tables; Fisher exact test for 2 × 2 tables with any expected count <5), the t test for age and BMI and the Mann–Whitney U test for polyp diameter. Percentages may not sum to 100 because of rounding. Persistent H. pylori after resection: current infection at baseline that was not treated or failed eradication. EGD, oesophagogastroduodenoscopy; EMR, endoscopic mucosal resection; ESD, endoscopic submucosal dissection; NSAID, non-steroidal anti-inflammatory drug; PPI, proton pump inhibitor.',
 widths=[6.2,2.6,3,3,1.6])
# ---- Table 2 univariable + multivariable
uni=pd.read_csv('out/uni_train.csv',index_col=0); uni.columns=['OR','lo','hi','p']
us=pd.read_csv('out/uni_scaled.csv',index_col=0); us.columns=['OR','lo','hi','p']
mv=pd.read_csv('out/multi_train.csv',index_col=0); mv.columns=['OR','lo','hi','p']
st=pd.read_csv('stability.csv').set_index('var').freq
A=pd.read_csv('analytic.csv'); A=A[(A.G01!=9)&(A.cohort=='train')]
A['hp_cur']=(A.B01==1).astype(int); A['hp_erad']=(A.B01==2).astype(int); A['closed_atr']=(A.D11==1).astype(int); A['cold']=(A.D13==2).astype(int); A['hot']=(A.D13>=3).astype(int)
lab=[('male','Male sex'),('A03','Age (per 10 years)'),('A04','BMI (per 1 kg/m²)'),('smoke_cur','Current smoking'),('A06','Regular alcohol drinking'),('A08','Hypertension'),('A09','Diabetes mellitus'),('A10','Dyslipidaemia'),
 ('hp_cur','Current H. pylori infection (vs never infected)'),('hp_erad','H. pylori previously eradicated (vs never infected)'),('hp_persist','Persistent H. pylori after resection'),('B05','PPI use'),('B08','NSAID use'),('B12a','Antiplatelet agent'),('B12b','Anticoagulant'),
 ('antrum','Antral or angular location'),('multi','Multiple polyps (≥2)'),('D06','Largest diameter (per 5 mm)'),('residual','Residual untreated polyps'),('D07b','Yamada type III/IV'),('D08a','Surface redness'),('D08b','Erosion or white coating'),('D08d','Lobulation'),
 ('closed_atr','Closed-type atrophy, C-1 to C-3 (vs none)'),('open_atr','Open-type atrophy, O-1 to O-3 (vs none)'),('cold','Cold snare (vs forceps)'),('hot','Hot snare, EMR or ESD (vs forceps)')]
rows=[]
for v,l in lab:
    CAT={'hp_cur':('uni_hp',0),'hp_erad':('uni_hp',1),'closed_atr':('uni_atr',0),'open_atr':('uni_atr',1),'cold':('uni_res',0),'hot':('uni_res',1)}
    if v in ('A03','D06'): u=us.loc['age10' if v=='A03' else 'size5']
    elif v in CAT:
        c=RV[CAT[v][0]][CAT[v][1]]; u=pd.Series({'OR':c[0],'lo':c[1],'hi':c[2],'p':c[3]})
    else: u=uni.loc[v]
    if v in ('A03','D06'): rr='—'
    elif v in ('A04',): rr=f"{A[A[v].notna()].groupby(A[v]>=24).G01.mean().iloc[1]*100:.1f}"
    else:
        s=A[A[v]==1]; rr=f"{s.G01.sum()}/{len(s)} ({100*s.G01.mean():.1f})"
    if v=='A04': rr='—'
    m=mv.loc[v] if v in mv.index else None
    rows.append([l, rr, orci(u.OR,u.lo,u.hi), pf(u.p), f"{st[v]*100:.1f}", orci(m.OR,m.lo,m.hi) if m is not None else '—', pf(m.p) if m is not None else '—'])
TABLES['T2']=dict(title='Table 2. Candidate predictors of recurrence in the development cohort (n = 669; 101 events): univariable analysis, bootstrap LASSO selection frequency and multivariable model',
 header=['Variable','Recurrence among exposed, n/N (%)','Univariable OR (95% CI)','P','Selection frequency, %','Multivariable OR (95% CI)','P'],rows=rows,
 note='Selection frequency is the proportion of 500 bootstrap resamples in which LASSO logistic regression (λ fixed at the 1-SE value from 10-fold cross-validation) retained the variable; variables selected in ≥60% of resamples entered the final multivariable model. Multivariable ORs are unpenalised maximum-likelihood estimates; the published model uses coefficients multiplied by the bootstrap shrinkage factor (0.90). Age and polyp diameter were modelled per 10 years and per 5 mm in univariable analysis and per 1 unit in LASSO. For H. pylori status, atrophy type and resection method, the indicator variables were entered jointly, and univariable ORs are relative to the reference category shown in parentheses. Abbreviations as in Table 1; OR, odds ratio; CI, confidence interval.',
 widths=[5,2.6,2.8,1.3,1.8,2.8,1.3])
# ---- Table 3 performance
pt,pv,b=R['perf_train'],R['perf_valid'],R['boot']; ci=R['valid_boot_ci']; cmp=R['compare']
def auc3(x): return f"{x[1]:.3f} ({x[0]:.3f}–{x[2]:.3f})"
rows=[
 ['Patients / events','669 / 101','—','277 / 47'],
 ['Observed recurrence, %',f"{pt['O']*100:.1f}",'—',f"{pv['O']*100:.1f}"],
 ['Mean predicted risk, %',f"{pt['E']*100:.1f}",'—',f"{pv['E']*100:.1f}"],
 ['Discrimination','','',''],
 ['  AUC, full model (95% CI)',auc3(cmp['train']['full']),f"{b['C_corr']:.3f}",auc3(cmp['valid']['full'])],
 ['  AUC, optimism-corrected including variable selection','—',f"{FB['corrected'][0]:.3f}",'—'],
 ['  AUC, clinical-only model (95% CI)',auc3(cmp['train']['clin']),'—',auc3(cmp['valid']['clin'])],
 ['  AUC, endoscopic-only model (95% CI)',auc3(cmp['train']['endo']),'—',auc3(cmp['valid']['endo'])],
 ['  P, full vs clinical-only (DeLong)',pf(cmp['train']['p_full_clin']),'—',pf(cmp['valid']['p_full_clin'])],
 ['  P, full vs endoscopic-only (DeLong)',pf(cmp['train']['p_full_endo']),'—',pf(cmp['valid']['p_full_endo'])],
 ['Calibration','','',''],
 ['  Calibration-in-the-large (95% CI)','0.00 (−0.23 to 0.23)','—',f"{pv['cal_int']:.2f} ({pv['cal_int_lo']:.2f} to {pv['cal_int_hi']:.2f})".replace("-","−")],
 ['  Calibration slope (95% CI)',f"{pt['cal_slope']:.2f} ({pt['cal_slope_lo']:.2f}–{pt['cal_slope_hi']:.2f})",f"{b['slope']:.2f}",f"{pv['cal_slope']:.2f} ({pv['cal_slope_lo']:.2f}–{pv['cal_slope_hi']:.2f})"],
 ['  Calibration slope including variable selection','—',f"{FB['corrected'][1]:.2f}",'—'],
 ['  Expected/observed ratio (95% CI)',f"{pt['EO']:.2f}",'—',f"{pv['EO']:.2f} ({ci[0][1]:.2f}–{ci[1][1]:.2f})"],
 ['  Integrated calibration index',f"{pt['ICI']:.3f}",'—',f"{pv['ICI']:.3f}"],
 ['Overall performance','','',''],
 ['  Brier score (95% CI)',f"{pt['brier']:.3f}",f"{b['brier_corr']:.3f}",f"{pv['brier']:.3f} ({ci[0][0]:.3f}–{ci[1][0]:.3f})"],
 ['  Scaled Brier score',f"{pt['scaled_brier']:.3f}",'—',f"{pv['scaled_brier']:.3f}"],
 ['Reclassification vs clinical-only model','','',''],
 ['  Continuous NRI (95% CI)','—','—',f"{R['reclass']['NRI']:.2f} ({R['reclass']['NRI_ci'][0]:.2f} to {R['reclass']['NRI_ci'][1]:.2f})"],
 ['  IDI (95% CI)','—','—',f"{R['reclass']['IDI']:.3f} ({R['reclass']['IDI_ci'][0]:.3f} to {R['reclass']['IDI_ci'][1]:.3f})".replace('-','−')],
]
TABLES['T3']=dict(title='Table 3. Performance of the recurrence prediction model in the development and temporal validation cohorts',
 header=['Measure','Development, apparent','Development, bootstrap optimism-corrected','Temporal validation'],rows=rows,bold_rows=(3,10,17,20),
 note='Predictions use the shrunken development-cohort model (uniform shrinkage factor 0.90; intercept re-estimated). Optimism-corrected values in the third column were estimated with 1000 bootstrap resamples for the unpenalised model with the selected (fixed) predictor set; the corrected slope (0.90) was used as the shrinkage factor. Values labelled “including variable selection” repeat the complete selection pipeline (cross-validated LASSO, stability selection and the 60% rule) in 200 bootstrap resamples. Comparator models were not shrunk. The clinical-only model contains male sex, BMI, alcohol drinking, hypertension, dyslipidaemia, PPI use and anticoagulant use; the endoscopic-only model contains antral/angular location, erosion or white coating and lobulation; both were refitted in the development cohort. Confidence intervals for the validation E/O ratio and Brier score, NRI and IDI are bootstrap percentile intervals (1000 resamples). AUC, area under the receiver operating characteristic curve; E/O, expected/observed; IDI, integrated discrimination improvement; NRI, net reclassification improvement.',
 widths=[5.8,3.6,3.2,4])
# ---- Table 4 risk groups & thresholds
rows=[]
for k,lab_ in [('risk_train','Development cohort'),('risk_valid','Temporal validation cohort')]:
    rows.append([lab_,'','','',''])
    for g in R[k]:
        nm={'Low':'  Low risk (<10%)','Intermediate':'  Intermediate risk (10% to <25%)','High':'  High risk (≥25%)'}[g['group']]
        rows.append([nm,f"{g['n']} ({g['pct']*100:.1f})",f"{g['pred']*100:.1f}",f"{g['events']}/{g['n']} ({g['obs']*100:.1f})",f"{g['lo']*100:.1f}–{g['hi']*100:.1f}"])
T4a=rows
thr=R['thr']['valid']
rows2=[[f"≥{int(round(t[0]*100))}%",f"{t[5]*100:.1f}",f"{t[1]*100:.1f}",f"{t[2]*100:.1f}",f"{t[3]*100:.1f}",f"{t[4]*100:.1f}"] for t in thr]
TABLES['T4']=dict(title='Table 4. Risk stratification and threshold-based classification performance',
 header=['Risk group','Patients, n (%)','Mean predicted risk, %','Observed recurrence, n/N (%)','95% CI of observed, %'],rows=T4a,bold_rows=(0,4),
 note='Risk groups were defined by the predicted probability from the development-cohort model. In the temporal validation cohort, the trend in observed recurrence across groups was P < 0.001 (χ² test for trend).',widths=[5.5,2.6,2.6,3.2,2.8])
TABLES['T4b']=dict(title='Table 4 (continued). Classification performance at selected risk thresholds in the temporal validation cohort (n = 277; 47 events)',
 header=['Predicted-risk threshold','Patients flagged, %','Sensitivity, %','Specificity, %','PPV, %','NPV, %'],rows=rows2,
 note='Patients with predicted risk at or above the threshold were classified as high risk. NPV, negative predictive value; PPV, positive predictive value.',widths=[3.6,2.6,2.4,2.4,2.2,2.2])
# ---- Supplementary
K=S['kappa']; names={'D07':'Yamada type','D08a':'Surface redness','D08b':'Erosion or white coating','D08d':'Lobulation','D09':'Low-risk NBI pattern','D10':'Kimura–Takemoto grade','D12':'EGGIM score'}
rows=[]
for i,k in enumerate(['D07','D08a','D08b','D08d','D09','D10','D12']):
    r=K[i]; kw='—' if r[5] is None or (isinstance(r[5],str)) else f"{r[5]:.2f} ({r[6]:.2f}–{r[7]:.2f})"
    rows.append([names[k],str(int(r[0])),f"{r[1]*100:.1f}",f"{r[2]:.2f} ({r[3]:.2f}–{r[4]:.2f})",kw])
TABLES['S1']=dict(title='Supplementary Table S2. Inter-reader agreement for endoscopic image features (two independent readers)',
 header=['Feature','Images, n','Raw agreement, %','Cohen κ (95% CI)','Linearly weighted κ (95% CI)'],rows=rows,
 note='Images with insufficient NBI views (low-risk NBI pattern) or a non-assessable EGGIM area were excluded from the corresponding analysis. Disagreements in the final values were resolved by consensus (n = 655) or by a third endoscopist (n = 171). For EGGIM, only non-assessable scores were excluded (n = 35; 969 patients analyzed). EGGIM, endoscopic grading of gastric intestinal metaplasia; NBI, narrow-band imaging.',widths=[4.2,2,2.6,3.4,3.8])
TL=pd.read_csv('out/tableS_lost.csv',dtype=str).fillna('')
TABLES['S2']=dict(title='Supplementary Table S1. Baseline characteristics of patients with an assessable primary endpoint and those with documented loss to follow-up',
 header=['Characteristic','Overall (n = 1004)','Endpoint assessable (n = 946)','Lost to follow-up (n = 58)','P value'],rows=TL.values.tolist(),note='Statistical tests and abbreviations as in Table 1.',widths=[6.2,2.6,3,3,1.6])
TS=pd.read_csv('out/tableS_train_by_outcome.csv',dtype=str).fillna('')
TABLES['S3']=dict(title='Supplementary Table S3. Baseline characteristics of the development cohort by recurrence status',
 header=['Characteristic','Overall (n = 669)','Recurrence (n = 101)','No recurrence (n = 568)','P value'],rows=TS.values.tolist(),note='Statistical tests and abbreviations as in Table 1.',widths=[6.2,2.6,3,3,1.6])
SE=pd.read_csv('out/sensitivity_ORs.csv')
order=['Main analysis','Recurrence of any size','Complete clearance only','Additionally adjusted for H. pylori','Additionally adjusted for polyp/atrophy factors','Inverse probability of follow-up weighting','Lost to follow-up as no recurrence','Lost to follow-up as recurrence']
short={'Main analysis':'Main','Recurrence of any size':'Any-size recurrence','Complete clearance only':'No residual untreated polyps','Additionally adjusted for H. pylori':'+ H. pylori','Additionally adjusted for polyp/atrophy factors':'+ Polyp/atrophy factors','Inverse probability of follow-up weighting':'IPW','Lost to follow-up as no recurrence':'Lost = no event','Lost to follow-up as recurrence':'Lost = event'}
vn=dict(lab)
rows=[]
for v in ['male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d']:
    row=[vn[v]]
    for a in order:
        r=SE[(SE.analysis==a)&(SE['var']==v)].iloc[0]; row.append(orci(r.OR,r.lo,r.hi))
    rows.append(row)
TABLES['S4']=dict(title='Supplementary Table S7. Sensitivity analyses: adjusted odds ratios (95% CI) of the ten predictors in the development cohort',
 header=['Predictor']+[short[a] for a in order],rows=rows,fs=7,
 note='Main: primary analysis (n = 669; 101 events). Any-size recurrence: endpoint included new hyperplastic polyps <5 mm (114 events). No residual untreated polyps: patients without residual untreated polyps (n = 589; 86 events). + H. pylori: additionally adjusted for current infection, previous eradication and persistent infection after resection. + Polyp/atrophy factors: additionally adjusted for age, polyp diameter, multiplicity, Yamada III/IV, resection method and Kimura–Takemoto atrophy type. IPW: weighted by the inverse probability of having an assessable endpoint (robust SE; weights 0.95–1.14). Lost = no event / Lost = event: the 38 development-period patients lost to follow-up were assigned no recurrence or recurrence, respectively. Validation-cohort AUCs of models refitted under the first three definitions were 0.682, 0.693 and 0.684.',widths=[3.4]+[1.95]*8)
fc=pd.read_csv('out/final_model_coefs.csv'); dc=pd.read_csv('out/coefficients.csv')
nm2={'(Intercept)':'Intercept','male':'Male sex','A04':'BMI (per 1 kg/m²)','A06':'Regular alcohol drinking','A08':'Hypertension','A10':'Dyslipidaemia','B05':'PPI use','B12b':'Anticoagulant use','antrum':'Antral or angular location','D08b':'Erosion or white coating','D08d':'Lobulation'}
NA9=dict(zip(['(Intercept)','male','A04','A06','A08','A10','B05','antrum','D08b','D08d'],RV['noanticoag_coef']))
rows=[]
for i in range(len(fc)):
    t=fc.term[i]; rows.append([nm2[t],f"{dc.shrunk[i]:.4f}",(f"{NA9[t]:.4f}" if t in NA9 else '—'),f"{fc.shrunk[i]:.4f}"])
na=RV['noanticoag']
rows+= [['Shrinkage factor','0.90',f"{na['shrink']:.2f}",'0.92'],
        ['Validation AUC (95% CI), 2022–2023 cohort',f"{R['perf_valid']['auc']:.3f} ({R['perf_valid']['auc_lo']:.3f}–{R['perf_valid']['auc_hi']:.3f})",f"{na['auc']:.3f} ({na['lo']:.3f}–{na['hi']:.3f})",'Not validated'],
        ['Validation calibration slope (95% CI)',f"{R['perf_valid']['cal_slope']:.2f} ({R['perf_valid']['cal_slope_lo']:.2f}–{R['perf_valid']['cal_slope_hi']:.2f})",f"{na['slope']:.2f} ({na['slo']:.2f}–{na['shi']:.2f})",'Not validated']]
rc=S['recal']['log_update']
TABLES['S5x']=dict(title='Supplementary Table S4. Model equations: development model (primary), development model without anticoagulant use and model refitted to the combined cohort',
 header=['Term','Development model, primary (n = 669), shrunken β','Development model without anticoagulant use (n = 669), shrunken β','Model refitted to combined cohort (n = 946), shrunken β'],rows=rows,bold_rows=(11,),
 note=f'Predicted risk = 1/[1 + exp(−LP)], where LP = intercept + Σ(β × predictor value); binary predictors are coded 1 if present and 0 otherwise, and BMI is in kg/m². Coefficients were multiplied by bootstrap shrinkage factors and the intercept was re-estimated. The primary development model was fixed before temporal validation and is implemented in the nomogram (Figure 2) and the web calculator (Data S1). Logistic recalibration in the validation cohort gave LP′ = {rc[0]:.3f} + {rc[1]:.3f} × LP. The model without anticoagulant use was examined after validation, and the model refitted to the combined cohort (optimism-corrected C statistic 0.753) has not been tested in independent data; both are provided for future external validation.',widths=[5,3.8,3.8,3.8])
# dose-response
M=S; Rm=R['metab']; Rp=R['ppi_dur']
rows=[['Metabolic comorbidities (hypertension, diabetes, dyslipidaemia)','','',''],
 ['  0','21/239 (8.8)','1.00 (reference)',''],['  1','52/312 (16.7)',orci(*Rm['OR'][0]),''],['  ≥2','28/118 (23.7)',orci(*Rm['OR'][1]),pf(Rm['ptrend'])],
 ['PPI duration','','',''],['  None','47/404 (11.6)','1.00 (reference)',''],['  <1 year','23/121 (19.0)',orci(*Rp['OR'][0]),''],['  1–4.9 years','23/101 (22.8)',orci(*Rp['OR'][1]),''],['  ≥5 years','8/43 (18.6)',orci(*Rp['OR'][2]),pf(Rp['ptrend'])]]
TABLES['S6']=dict(title='Supplementary Table S9. Exploratory dose–response analyses in the development cohort',
 header=['Exposure','Recurrence, n/N (%)','Adjusted OR (95% CI)','P for trend'],rows=rows,bold_rows=(0,4),
 note='The metabolic-burden model replaced hypertension and dyslipidaemia with the number of metabolic comorbidities (0, 1, ≥2) and was adjusted for the other eight predictors. The PPI-duration model replaced PPI use with duration categories and was adjusted for the other nine predictors.',widths=[6.5,3,3.5,2])
bm=S['biomarker']
rows=[['Patients / events',f"{bm['n']} / {bm['events']}"],['AUC, model linear predictor alone',f"{bm['auc0']:.3f}"],['AUC, plus log gastrin-17 and log PGI/II ratio',f"{bm['auc1']:.3f}"],
 ['Likelihood-ratio test for added biomarkers',f"P = {bm['lrt_p']:.3f}"],['OR per 1-unit increase in log gastrin-17 (95% CI)',orci(*bm['OR'][0])],['OR per 1-unit increase in log PGI/II ratio (95% CI)',orci(*bm['OR'][1])],
 ['Serum pepsinogen-positive (PGI ≤70 ng/mL and PGI/II ≤3.0), n',str(bm['pgpos'])],['Median gastrin-17, PPI users vs non-users, pmol/L',f"{bm['g17_by_ppi'][1]:.2f} vs 3.18 (P < 0.001)"]]
TABLES['S7']=dict(title='Supplementary Table S10. Exploratory analysis of serum biomarkers in patients with available pepsinogen and gastrin-17 measurements',
 header=['Measure','Value'],rows=rows,note='Serum biomarkers were measured in 385 of 1004 patients (38.3%) and were therefore not considered as candidate predictors. Analyses combine both cohorts (n = 363 with an assessable endpoint). PG, pepsinogen.',widths=[9,6])
sg=pd.read_csv('out/subgroup_auc.csv'); sg=sg[sg.set=='valid']
sg['sub']=sg['sub'].replace({'Complete resection':'No residual untreated polyps','Residual polyps':'Residual untreated polyps'})
rows=[[r['sub'],str(r.n),str(r.events),f"{r.auc:.3f} ({r.lo:.3f}–{r.hi:.3f})"] for _,r in sg.iterrows()]
TABLES['S8']=dict(title='Supplementary Table S8. Discrimination of the model in subgroups of the temporal validation cohort',header=['Subgroup','Patients, n','Events, n','AUC (95% CI)'],rows=rows,note='DeLong 95% CIs. Subgroups with fewer than 10 events give imprecise estimates.',widths=[5.5,2.5,2.5,4])
pe=pd.read_csv('out/period_effects.csv',index_col=0)
rows=[[vn[v],orci(r.ut,r.utl,r.uth),orci(r.uv,r.uvl,r.uvh),orci(r.mv,r.mvl,r.mvh),pf(r.pint),f'{r.q:.2f}'] for v,r in pe.iterrows()]
TABLES['S9']=dict(title='Supplementary Table S6. Predictor effects by period: development (2018–2021) versus temporal validation (2022–2023) cohorts',
 header=['Predictor','Unadjusted OR, development (n = 669)','Unadjusted OR, validation (n = 277)','Adjusted OR refitted in validation cohort','P for interaction with period','q value'],rows=rows,
 note='P for interaction from univariable logistic models including a predictor × period term in the combined cohort. The global likelihood-ratio test for all ten predictor × period interactions gave P = 0.077. q values are Benjamini–Hochberg false discovery rate-adjusted P values across the ten interaction tests. These analyses are exploratory. Estimates in the validation cohort are imprecise (47 events).',widths=[3.8,3.0,3.0,3.0,1.9,1.4])
E=EX; V22,V23=E['valid_2022only'],E['valid_2023only']
def a3(x): return f"{x[2]:.3f} ({x[3]:.3f}–{x[4]:.3f})"
pl0,pl1=E['auc_by_platform']['0'],E['auc_by_platform']['1']
pa=E['p260_adj']; ia=E['interval_adj_valid']
rows=[['Original model, validation cohort','277 / 47',f"{R['perf_valid']['auc']:.3f} ({R['perf_valid']['auc_lo']:.3f}–{R['perf_valid']['auc_hi']:.3f})",f"{R['perf_valid']['cal_slope']:.2f}",f"CITL {R['perf_valid']['cal_int']:.2f}; ICI {E['ici_R'][0]:.3f}; Brier {E['brier_R'][0]:.3f}"],
 ['  2022 resections only',f"{int(V22[0])} / {int(V22[1])}",a3(V22),f"{V22[5]:.2f}",f"CITL {V22[6]:.2f}"],
 ['  2023 resections only',f"{int(V23[0])} / {int(V23[1])}",a3(V23),f"{V23[5]:.2f}",f"CITL {V23[6]:.2f}"],
 ['Intercept recalibration','277 / 47','unchanged','0.60',f"CITL 0.00; ICI {E['ici_R'][1]:.3f}; Brier {E['brier_R'][1]:.3f}"],
 ['Logistic recalibration','277 / 47','unchanged','1.00',f"CITL 0.00; ICI {E['ici_R'][2]:.3f}; Brier {E['brier_R'][2]:.3f}"],
 ['Selection-aware shrinkage factor (0.83)','277 / 47','unchanged',f"{E['alt_shrink'][1]:.2f}",f"CITL {E['alt_shrink'][2]:.2f}; E/O {E['alt_shrink'][3]:.2f}"],
 ['Development model refitted without anticoagulant use (shrunken)','277 / 47',f"{RV['noanticoag']['auc']:.3f} ({RV['noanticoag']['lo']:.3f}–{RV['noanticoag']['hi']:.3f})",f"{RV['noanticoag']['slope']:.2f} ({RV['noanticoag']['slo']:.2f}–{RV['noanticoag']['shi']:.2f})",f"DeLong P = {RX['delong_10_vs_9']:.2f} vs primary model; net benefit at 10% {NB['nb10_noanticoag']:.3f} vs {NB['nb10_primary']:.3f}"],
 ['Excluding the 11 recurrences without histological confirmation (development 658 / 90)','277 / 47',f"{RV['nohist_excl']['auc']:.3f} ({RV['nohist_excl']['lo']:.3f}–{RV['nohist_excl']['hi']:.3f})",f"{RV['nohist_excl']['slope']:.2f}",f"CITL {RV['nohist_excl']['citl']:.2f}"],
 ['Recoding these 11 recurrences as no recurrence (development 669 / 90)','277 / 47',f"{RV['nohist_asneg']['auc']:.3f} ({RV['nohist_asneg']['lo']:.3f}–{RV['nohist_asneg']['hi']:.3f})",f"{RV['nohist_asneg']['slope']:.2f}",f"CITL {RV['nohist_asneg']['citl']:.2f}"],
 ['2023 follow-up window applied to the development cohort (200 simulations)',f"{int(RX['trunc_sim']['n_med'])} (median)",f"{RX['trunc_sim']['auc_med']:.3f} ({RX['trunc_sim']['auc_q'][0]:.3f}–{RX['trunc_sim']['auc_q'][1]:.3f})",'—',f"Recurrence {100*RX['trunc_sim']['rec_med']:.1f}% vs {100*RX['trunc_sim']['rec_full']:.1f}%; AUC with complete window {RX['trunc_sim']['auc_full']:.3f}"],
 ['Endoscope system EVIS 290, all analysed patients',f"{int(pl0[0])} / {int(pl0[1])}",a3(pl0),f"{pl0[5]:.2f}",'Development-model predictions'],
 ['Endoscope system EVIS 260, all analysed patients',f"{int(pl1[0])} / {int(pl1[1])}",a3(pl1),f"{pl1[5]:.2f}",'Development-model predictions'],
 ['EVIS 260 vs 290, adjusted for linear predictor (development)','669 / 101','—','—',f"OR {np.exp(pa[0]):.2f} ({np.exp(pa[0]-1.96*pa[1]):.2f}–{np.exp(pa[0]+1.96*pa[1]):.2f})"],
 ['Surveillance interval per month, adjusted for linear predictor (validation)','277 / 47','—','—',f"OR {np.exp(ia[2][0]):.2f} ({np.exp(ia[2][0]-1.96*ia[2][1]):.2f}–{np.exp(ia[2][0]+1.96*ia[2][1]):.2f})"],
 ['Unknown post-eradication status coded as persistent (development)','669 / 101','—','—',f"aOR for persistent infection {E['hp_p9'][0]:.2f} ({E['hp_p9'][1]:.2f}–{E['hp_p9'][2]:.2f})"]]
TABLES['S5']=dict(title='Supplementary Table S5. Additional validation and model-updating analyses',header=['Analysis','Patients / events','AUC (95% CI)','Calibration slope','Other measures'],rows=rows,
 note='Unless stated otherwise, predictions use the shrunken development-cohort model. ICI was estimated with loess (span 0.75). The selection-aware shrinkage factor is the calibration slope obtained when the full selection pipeline was repeated in 200 bootstrap samples. In the truncation simulation, each development-cohort patient was assigned the observable follow-up of a randomly drawn patient treated in 2023 and retained only if the in-window endoscopy fell within it; the interval in parentheses is the 2.5th–97.5th percentile across simulations. CITL, calibration-in-the-large; E/O, expected/observed; ICI, integrated calibration index.',widths=[6,2.2,3,1.8,4])
rows=[[str(y['year']),str(y['cohort']),str(y['lost']),str(y['analysed']),f"{y['events']} ({y['rec']:.1f})",y['int'],f"{y['gt18']:.1f}",y['maxobs'],y['complete']] for y in RX['by_year']]
TABLES['SY']=dict(title='Supplementary Table SY. Study cohort, follow-up and recurrence by year of resection',
 header=['Year of resection','Study cohort, n','Documented loss to follow-up, n','Analyzed, n','Recurrence, n (%)','Interval to in-window endoscopy, median (IQR), months','In-window endoscopy after 18 months, %','Observable follow-up to 31 December 2024, months','6–24-month window'],rows=rows,fs=7.5,
 note=f'Observable follow-up is the time from resection to the end of data collection. The 639 patients excluded because they had neither an in-window endoscopy nor a documented reason for loss to follow-up are not in the study database, so their distribution by year is unknown. Across the analyzed cohort, recurrence increased with the interval to the in-window endoscopy (odds ratio {RX["interval_or"][0]:.2f} per month, 95% CI {RX["interval_or"][1]:.2f}–{RX["interval_or"][2]:.2f}). IQR, interquartile range.',widths=[1.6,1.6,1.9,1.5,1.9,2.6,2.0,2.3,1.8])
json.dump({k:dict(v) for k,v in TABLES.items()},open('out/tables.json','w'),ensure_ascii=False)
# ---- write docs
from docx.enum.section import WD_SECTION
def write(keys,fname,head,land=('S4',)):
    keys=list(keys)
    d=base_doc(size=10); p=d.add_paragraph(); r=p.add_run(head); r.bold=True; r.font.size=Pt(12)
    for i,k in enumerate(keys):
        T=TABLES[k]
        if k in land:
            sec=d.add_section(WD_SECTION.NEW_PAGE); sec.orientation=WD_ORIENT.LANDSCAPE; w,h=sec.page_width,sec.page_height
            if w<h: sec.page_width,sec.page_height=h,w
            T=dict(T); T['widths']=[4.2]+[2.75]*8; T['fs']=7.5
        three_line(d,T['header'],T['rows'],T['title'],T.get('note'),T.get('widths'),T.get('fs',8.5),T.get('bold_rows',()))
        if k in land:
            sec=d.add_section(WD_SECTION.NEW_PAGE); sec.orientation=WD_ORIENT.PORTRAIT; w,h=sec.page_width,sec.page_height
            if w>h: sec.page_width,sec.page_height=h,w
        elif k not in ('T4',) and i<len(keys)-1 and keys[i+1] not in land: d.add_page_break()
    d.save(fname)
# numbering follows the JGH submission (Table 4 moved to the Supporting Information as Table S8)
import re as _re
SUPP=[('S2','S1'),('S1','S2'),('SY','S3'),('S3','S4'),('S5x','S5'),('S9','S6'),('S5','S7'),('T4','S8'),('T4b','S8 (continued)'),('S4','S9'),('S8','S10'),('S6','S11'),('S7','S12')]
for k,lab in SUPP:
    t=_re.sub(r'^(Supplementary Table S\w+|Table 4 \(continued\)|Table \d+)\.\s*','',TABLES[k]['title'])
    TABLES[k]=dict(TABLES[k],title=f'Supplementary Table {lab}. {t}')
for k in ('S8',):
    rep={'Age >=60':'Age ≥60','Size >=10 mm':'Size ≥10 mm'}
    TABLES[k]['rows']=[[rep.get(r[0],r[0])]+r[1:] for r in TABLES[k]['rows']]
write(['T1','T2','T3'],'deliver/Tables_main_three-line.docx','Main tables')
write([k for k,_ in SUPP],'deliver/Tables_supplementary_three-line.docx','Supplementary tables',land=('S4','SY'))
print('ok')
