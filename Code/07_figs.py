import pandas as pd, numpy as np, json, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from sklearn.metrics import roc_curve
from statsmodels.nonparametric.smoothers_lowess import lowess
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
C={'model':'#0072B2','clin':'#E69F00','endo':'#009E73','all':'#999999','none':'#000000','red':'#D55E00'}
def save(fig,name): fig.savefig(f'fig/{name}.png',dpi=600,bbox_inches='tight'); fig.savefig(f'fig/{name}.pdf',bbox_inches='tight'); plt.close(fig)
R=json.load(open('out/results_main.json')); S=json.load(open('out/results_sens.json'))
# ---------- Fig 2 LASSO
path=pd.read_csv('out/lasso_path.csv'); cv=pd.read_csv('out/lasso_cv.csv'); st=pd.read_csv('stability.csv')
lab={'male':'Male sex','A03':'Age','A04':'BMI','smoke_cur':'Current smoking','A06':'Alcohol drinking','A08':'Hypertension','A09':'Diabetes','A10':'Dyslipidaemia','hp_cur':'Current H. pylori','hp_erad':'Prior eradication','hp_persist':'Persistent H. pylori','B05':'PPI use','B08':'NSAID use','B12a':'Antiplatelet agent','B12b':'Anticoagulant','antrum':'Antral location','multi':'Multiple polyps','D06':'Polyp diameter','residual':'Residual polyps','D07b':'Yamada III/IV','D08a':'Redness','D08b':'Erosion/white coating','D08d':'Lobulation','open_atr':'Open-type atrophy','closed_atr':'Closed-type atrophy','cold':'Cold snare','hot':'Hot snare/EMR/ESD'}
lmin,l1se=0.01101207,0.02791962
fig,axs=plt.subplots(1,3,figsize=(11,3.8),gridspec_kw={'width_ratios':[1,1,1.15]})
a=axs[0]; ll=np.log(cv.lambda_ if 'lambda_' in cv else cv['lambda'])
a.errorbar(ll,cv.cvm,yerr=[cv.cvm-cv.cvlo,cv.cvup-cv.cvm],fmt='o',ms=2.5,color=C['red'],ecolor='#BBBBBB',elinewidth=0.6)
for l in (lmin,l1se): a.axvline(np.log(l),ls='--',lw=0.7,color='k')
a.set_xlabel('log(λ)'); a.set_ylabel('Binomial deviance (10-fold CV)'); a.set_title('A',loc='left',fontweight='bold')
a=axs[1]; L=np.log(path['lambda'])
for c in path.columns[1:]: a.plot(L,path[c],lw=0.8)
for l in (lmin,l1se): a.axvline(np.log(l),ls='--',lw=0.7,color='k')
a.set_xlabel('log(λ)'); a.set_ylabel('Coefficient'); a.set_title('B',loc='left',fontweight='bold')
a=axs[2]; s=st.sort_values('freq'); cols=[C['model'] if f>=0.6 else '#BBBBBB' for f in s.freq]
a.barh([lab[v] for v in s['var']],s.freq,color=cols,height=0.7); a.axvline(0.6,ls='--',lw=0.7,color='k')
a.set_xlabel('Selection frequency (500 bootstrap resamples)'); a.set_xlim(0,1); a.tick_params(axis='y',labelsize=7); a.set_title('C',loc='left',fontweight='bold')
fig.tight_layout(); save(fig,'FigureS1_lasso_selection')
# ---------- Fig 3 forest
mv=pd.read_csv('out/multi_train.csv',index_col=0); mv.columns=['OR','lo','hi','p']
order=['male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d']
names=['Male sex','BMI (per 1 kg/m²)','Regular alcohol drinking','Hypertension','Dyslipidaemia','PPI use','Anticoagulant use','Antral/angular location','Erosion or white coating','Lobulation']
fig,ax=plt.subplots(figsize=(7.5,4.2)); y=np.arange(len(order))[::-1]
for i,v in enumerate(order):
    r=mv.loc[v]; ax.plot([r.lo,r.hi],[y[i],y[i]],color=C['model'],lw=1.2); ax.plot(r.OR,y[i],'s',color=C['model'],ms=5)
    ax.text(26,y[i],f"{r.OR:.2f} ({r.lo:.2f}–{r.hi:.2f})",va='center',fontsize=8); ax.text(80,y[i],'<0.001' if r.p<0.001 else f"{r.p:.3f}",va='center',fontsize=8)
ax.axvline(1,ls='--',color='grey',lw=0.7); ax.set_xscale('log'); ax.set_xlim(0.5,18); ax.set_xticks([0.5,1,2,4,8,16]); ax.set_xticklabels(['0.5','1','2','4','8','16'])
ax.set_yticks(y); ax.set_yticklabels(names); ax.set_xlabel('Adjusted odds ratio (95% CI), log scale')
ax.text(26,len(order)-0.3,'aOR (95% CI)',fontweight='bold',fontsize=8); ax.text(80,len(order)-0.3,'P',fontweight='bold',fontsize=8)
ax.set_ylim(-0.7,len(order)); ax.spines['left'].set_visible(False); ax.tick_params(axis='y',length=0)
save(fig,'Figure2_forest_multivariable')
# ---------- Fig 5 ROC
pt=pd.read_csv('out/pred_train.csv'); pv=pd.read_csv('out/pred_valid.csv')
cmpd=R['compare']
fig,axs=plt.subplots(1,2,figsize=(9,4.2))
for a,df,key,tt in [(axs[0],pt,'train','A  Development cohort (2018–2021)'),(axs[1],pv,'valid','B  Temporal validation cohort (2022–2023)')]:
    for col,lb,cc in [('p','Full model','model'),('clin','Clinical-only model','clin'),('endo','Endoscopic-only model','endo')]:
        f,tpr,_=roc_curve(df.y,df[col]); k={'p':'full','clin':'clin','endo':'endo'}[col]; ci=cmpd[key][k]
        a.plot(f,tpr,color=C[cc],lw=1.4,label=f"{lb}: AUC {ci[1]:.3f} ({ci[0]:.3f}–{ci[2]:.3f})")
    a.plot([0,1],[0,1],ls=':',color='grey',lw=0.8); a.set_xlabel('1 – Specificity'); a.set_ylabel('Sensitivity'); a.set_title(tt,loc='left',fontsize=9,fontweight='bold')
    a.legend(loc='lower right',fontsize=7,frameon=False); a.set_aspect('equal')
fig.tight_layout(); save(fig,'Figure4_ROC')
# ---------- Fig 6 calibration
ct=pd.read_csv('out/cal_train.csv'); rc=pd.read_csv('out/valid_recal.csv')
fig,axs=plt.subplots(1,2,figsize=(9,4.4))
a=axs[0]; a.plot(ct.pred,ct.app,color=C['clin'],lw=1.2,label='Apparent'); a.plot(ct.pred,ct['corr'],color=C['model'],lw=1.4,label='Bootstrap bias-corrected (B = 1000)')
a.plot([0,0.8],[0,0.8],ls=':',color='grey',label='Ideal')
pb=R['perf_train']; bt=R['boot']
FB=json.load(open('out/fullboot.json'))
a.text(0.02,0.58,f"Optimism-corrected C = {bt['C_corr']:.3f}\n  (including variable selection: {FB['corrected'][0]:.3f})\nCalibration slope (bootstrap) = {bt['slope']:.2f}\n  (including variable selection: {FB['corrected'][1]:.2f})\nBrier score = {bt['brier_corr']:.3f}",fontsize=7.2)
a.set_xlim(0,0.8); a.set_ylim(0,0.8); a.set_xlabel('Predicted probability'); a.set_ylabel('Observed proportion'); a.legend(fontsize=7,frameon=False,loc='lower right'); a.set_title('A  Development cohort',loc='left',fontsize=9,fontweight='bold')
a=axs[1]
for col,lb,cc in [('p_orig','Original model','model'),('p_int','Intercept-recalibrated','clin'),('p_log','Logistic recalibration','endo')]:
    lo=pd.read_csv(f'out/loess_{col}.csv'); a.plot(lo.p,lo.fit,color=C[cc],lw=1.4,label=lb)
q=pd.qcut(rc.p_orig,5,labels=False); g=rc.groupby(q).agg(p=('p_orig','mean'),o=('G01','mean'),n=('G01','size'))
se=np.sqrt(g.o*(1-g.o)/g.n); a.errorbar(g.p,g.o,yerr=1.96*se,fmt='o',color=C['model'],ms=4,capsize=2,lw=0.8,label='Quintiles (original model)')
a.plot([0,0.8],[0,0.8],ls=':',color='grey')
pv_=R['perf_valid']
a.text(0.02,0.58,f"Calibration-in-the-large = {pv_['cal_int']:.2f} ({pv_['cal_int_lo']:.2f} to {pv_['cal_int_hi']:.2f})\nCalibration slope = {pv_['cal_slope']:.2f} ({pv_['cal_slope_lo']:.2f}–{pv_['cal_slope_hi']:.2f})\nE/O = {pv_['EO']:.2f}; ICI = {pv_['ICI']:.3f}",fontsize=7.5)
ax2=a.twinx(); ax2.hist(rc.p_orig,bins=40,range=(0,0.8),color='#DDDDDD',alpha=0.8); ax2.set_ylim(0,200); ax2.axis('off'); a.set_zorder(ax2.get_zorder()+1); a.patch.set_visible(False)
a.set_xlim(0,0.8); a.set_ylim(0,0.8); a.set_xlabel('Predicted probability'); a.set_ylabel('Observed proportion'); a.legend(fontsize=7,frameon=False,loc='lower right'); a.set_title('B  Temporal validation cohort',loc='left',fontsize=9,fontweight='bold')
fig.tight_layout(); save(fig,'Figure5_calibration')
# ---------- Fig 7 DCA
fig,axs=plt.subplots(1,2,figsize=(9,4))
for a,f,tt in [(axs[0],'out/dca_train.csv','A  Development cohort'),(axs[1],'out/dca_valid.csv','B  Temporal validation cohort')]:
    d=pd.read_csv(f); d=d[d.threshold<=0.45]
    for lb,nm,cc,ls in [('model','Full model','model','-'),('clin','Clinical-only model','clin','-'),('endo','Endoscopic-only model','endo','-'),('Treat All','Intensified surveillance for all','all','--'),('Treat None','Routine surveillance for all','none',':')]:
        s=d[d.label==lb]; a.plot(s.threshold,s.net_benefit,color=C[cc],ls=ls,lw=1.3,label=nm)
    a.set_ylim(-0.03,0.15); a.set_xlabel('Threshold probability'); a.set_ylabel('Net benefit'); a.set_title(tt,loc='left',fontsize=9,fontweight='bold'); a.legend(fontsize=7,frameon=False)
fig.tight_layout(); save(fig,'Figure7_DCA')
# ---------- Fig 8 risk groups
fig,ax=plt.subplots(figsize=(6.2,3.8)); w=0.36; x=np.arange(3)
for k,(key,lb,cc) in enumerate([('risk_train','Development','model'),('risk_valid','Temporal validation','clin')]):
    g=pd.DataFrame(R[key]); xs=x+(k-0.5)*w
    ax.bar(xs,g.obs*100,w,color=C[cc],label=lb+' (observed)',alpha=0.9)
    ax.errorbar(xs,g.obs*100,yerr=[(g.obs-g.lo)*100,(g.hi-g.obs)*100],fmt='none',ecolor='k',capsize=2,lw=0.7)
    ax.plot(xs,g.pred*100,'D',color='k',ms=3.5,label='Mean predicted' if k==0 else None)
    for xi,n,e,h in zip(xs,g.n,g.events,g.hi): ax.text(xi,h*100+1.5,f"{e}/{n}",ha='center',fontsize=7)
ax.set_xticks(x); ax.set_xticklabels(['Low\n(<10%)','Intermediate\n(10% to <25%)','High\n(≥25%)']); ax.set_ylabel('Recurrence at first surveillance EGD (%)')
ax.legend(fontsize=7,frameon=False,loc='upper left'); ax.set_ylim(0,60)
save(fig,'Figure6_risk_groups')
# ---------- Supplementary: subgroup AUC forest
sg=pd.read_csv('out/subgroup_auc.csv'); sg=sg[sg.set=='valid'].reset_index(drop=True); sg['sub']=sg['sub'].replace({'Complete resection':'No residual untreated polyps','Residual polyps':'Residual untreated polyps'})
fig,ax=plt.subplots(figsize=(6.5,4.2)); y=np.arange(len(sg))[::-1]
ax.errorbar(sg.auc,y,xerr=[sg.auc-sg.lo,sg.hi-sg.auc],fmt='s',color=C['model'],ms=4,capsize=2,lw=0.9)
ax.axvline(R['perf_valid']['auc'],ls='--',color='grey',lw=0.7); ax.axvline(0.5,ls=':',color='k',lw=0.6)
ax.set_yticks(y); ax.set_yticklabels([f"{s} (n={n}, events={e})" for s,n,e in zip(sg['sub'],sg.n,sg.events)],fontsize=7.5)
ax.set_xlabel('AUC (95% CI) in the temporal validation cohort'); ax.set_xlim(0.4,1.0); ax.spines['left'].set_visible(False); ax.tick_params(axis='y',length=0)
save(fig,'FigureS2_subgroup_AUC')
# ---------- Supplementary: metabolic dose-response
M=S if 'metab' in S else R
fig,ax=plt.subplots(figsize=(4.6,3.4)); tab=pd.DataFrame(R['metab']['tab']) if 'metab' in R else None
A=pd.read_csv('analytic.csv'); A=A[A.G01!=9]; A['m']=np.minimum(A.A08+A.A09+A.A10,2)
for k,(coh,cc) in enumerate([('train','model'),('valid','clin')]):
    g=A[A.cohort==coh].groupby('m').G01.agg(['mean','count','sum']); se=np.sqrt(g['mean']*(1-g['mean'])/g['count'])
    ax.errorbar(g.index+(k-0.5)*0.12,g['mean']*100,yerr=1.96*se*100,fmt='o-',color=C[cc],capsize=2,lw=1,ms=4,label={'train':'Development','valid':'Temporal validation'}[coh])
ax.set_xticks([0,1,2]); ax.set_xticklabels(['0','1','≥2']); ax.set_xlabel('Number of metabolic comorbidities'); ax.set_ylabel('Recurrence (%)'); ax.legend(fontsize=7,frameon=False)
save(fig,'FigureS3_metabolic_gradient')
print('done')
