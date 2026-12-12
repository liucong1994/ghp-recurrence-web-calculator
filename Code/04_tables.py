import pandas as pd, numpy as np, json
from scipy import stats
A=pd.read_csv('analytic.csv')
A['hp_cur']=(A.B01==1).astype(int); A['p260']=A.D03.str.contains('260').astype(int)
d=A[A.G01!=9].copy(); t=d[d.cohort=='train']; v=d[d.cohort=='valid']
def mi(s): q=s.quantile([.25,.5,.75]); return f"{q[.5]:.1f} ({q[.25]:.1f}–{q[.75]:.1f})"
def msd(s): return f"{s.mean():.1f} ± {s.std():.1f}"
def npct(s,val): n=(s==val).sum(); return f"{n} ({100*n/len(s):.1f})"
def pfmt(p): return '<0.001' if p<0.001 else f"{p:.3f}"
rows=[]
def cont(lab,col,kind='median',grp='cohort',g1='train',g2='valid',D=d):
    a,b=D[D[grp]==g1][col].dropna(),D[D[grp]==g2][col].dropna()
    p=stats.mannwhitneyu(a,b).pvalue if kind=='median' else stats.ttest_ind(a,b).pvalue
    f=mi if kind=='median' else msd
    rows.append([lab,f(D[col].dropna()),f(a),f(b),pfmt(p)])
def cat(lab,col,levels,grp='cohort',g1='train',g2='valid',D=d):
    ct=pd.crosstab(D[col],D[grp]); 
    try: p=stats.chi2_contingency(ct)[1] if (stats.contingency.expected_freq(ct)>=5).all() else (stats.fisher_exact(ct)[1] if ct.shape==(2,2) else stats.chi2_contingency(ct)[1])
    except Exception: p=np.nan
    if len(levels)==1:
        k,l=levels[0]; rows.append([lab,npct(D[col],k),npct(D[D[grp]==g1][col],k),npct(D[D[grp]==g2][col],k),pfmt(p)])
    else:
        rows.append([lab,'','','',pfmt(p)])
        for k,l in levels: rows.append(['  '+l,npct(D[col],k),npct(D[D[grp]==g1][col],k),npct(D[D[grp]==g2][col],k),''])
def build(D,grp,g1,g2):
    global rows; rows=[]
    kw=dict(grp=grp,g1=g1,g2=g2,D=D)
    cont('Age, years','A03','mean',**kw); cat('Male sex','male',[(1,'')],**kw); cont('BMI, kg/m²','A04','mean',**kw)
    cat('Smoking status','A05',[(0,'Never'),(1,'Current'),(2,'Former')],**kw); cat('Regular alcohol drinking','A06',[(1,'')],**kw)
    cat('Hypertension','A08',[(1,'')],**kw); cat('Diabetes mellitus','A09',[(1,'')],**kw); cat('Dyslipidaemia','A10',[(1,'')],**kw)
    cat('Baseline H. pylori status','B01',[(1,'Current infection'),(2,'Previously eradicated'),(3,'Never infected')],**kw)
    cat('Persistent H. pylori after resection','hp_persist',[(1,'')],**kw)
    cat('PPI use','B05',[(1,'')],**kw); cat('PPI duration','B07',[(0,'None'),(1,'<1 year'),(2,'1–4.9 years'),(3,'≥5 years')],**kw)
    cat('NSAID use','B08',[(1,'')],**kw); cat('Antiplatelet agent','B12a',[(1,'')],**kw); cat('Anticoagulant','B12b',[(1,'')],**kw)
    cat('Polyp location','D04',[(1,'Cardia'),(2,'Fundus'),(3,'Body'),(4,'Antrum'),(5,'Angulus')],**kw)
    cat('Multiple polyps (≥2)','multi',[(1,'')],**kw); cont('Largest polyp diameter, mm','D06','median',**kw)
    cat('Yamada type','D07',[(1,'I'),(2,'II'),(3,'III'),(4,'IV')],**kw)
    cat('Surface redness','D08a',[(1,'')],**kw); cat('Erosion or white coating','D08b',[(1,'')],**kw); cat('Lobulation','D08d',[(1,'')],**kw)
    cat('Kimura–Takemoto atrophy','D11',[(0,'None (C-0)'),(1,'Closed type (C-1 to C-3)'),(2,'Open type (O-1 to O-3)')],**kw)
    cat('Resection method','D13',[(1,'Forceps'),(2,'Cold snare'),(3,'Hot snare'),(4,'EMR'),(5,'ESD')],**kw)
    cat('Endoscope system: EVIS 260 (vs 290)','p260',[(1,'')],**kw)
    cat('Residual untreated polyps','residual',[(1,'')],**kw); cat('Low-grade dysplasia in index polyp','E03',[(1,'')],**kw)
    return pd.DataFrame(rows,columns=['Characteristic','Overall','G1','G2','P'])
T1=build(d,'cohort','train','valid'); T1.to_csv('out/table1.csv',index=False)
d['rec']=d.G01.map({1:'yes',0:'no'})
TS=build(t.assign(rec=t.G01.map({1:'yes',0:'no'})),'rec','yes','no'); TS.to_csv('out/tableS_train_by_outcome.csv',index=False)
# lost vs analysed
A['lostg']=np.where(A.G01==9,'lost','fu')
TL=build(A,'lostg','fu','lost'); TL.to_csv('out/tableS_lost.csv',index=False)
print(T1.to_string()); print(len(d),len(t),len(v))
