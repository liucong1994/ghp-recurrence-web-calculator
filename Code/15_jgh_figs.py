import pandas as pd, numpy as np, json, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve
from PIL import Image
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
C={'model':'#0072B2','clin':'#E69F00','endo':'#009E73','all':'#999999','none':'#000000'}
R=json.load(open('out/results_main.json')); FB=json.load(open('out/fullboot.json'))
OUT='fig_jgh'
def save(fig,name):
    fig.savefig(f'{OUT}/{name}.png',dpi=600,bbox_inches='tight'); fig.savefig(f'{OUT}/{name}.pdf',bbox_inches='tight'); plt.close(fig)
    Image.open(f'{OUT}/{name}.png').convert('RGB').save(f'{OUT}/{name}.tif',dpi=(600,600),compression='tiff_lzw')
# ---------- Figure 3: discrimination (A,B) and calibration (C,D)
pt=pd.read_csv('out/pred_train.csv'); pv=pd.read_csv('out/pred_valid.csv'); cmpd=R['compare']
fig,axs=plt.subplots(2,2,figsize=(9.2,9.0))
for a,df,key,tt in [(axs[0,0],pt,'train','A  Discrimination, development cohort'),(axs[0,1],pv,'valid','B  Discrimination, temporal validation cohort')]:
    for col,lb,cc in [('p','Full model','model'),('clin','Clinical-only model','clin'),('endo','Endoscopic-only model','endo')]:
        f,tpr,_=roc_curve(df.y,df[col]); k={'p':'full','clin':'clin','endo':'endo'}[col]; ci=cmpd[key][k]
        a.plot(f,tpr,color=C[cc],lw=1.4,label=f"{lb}: AUC {ci[1]:.3f} ({ci[0]:.3f}–{ci[2]:.3f})")
    a.plot([0,1],[0,1],ls=':',color='grey',lw=0.8); a.set_xlabel('1 – Specificity'); a.set_ylabel('Sensitivity')
    a.set_title(tt,loc='left',fontsize=9,fontweight='bold'); a.legend(loc='lower right',fontsize=7,frameon=False); a.set_aspect('equal')
ct=pd.read_csv('out/cal_train.csv'); rc=pd.read_csv('out/valid_recal.csv'); bt=R['boot']; pv_=R['perf_valid']
a=axs[1,0]
a.plot(ct.pred,ct.app,color=C['clin'],lw=1.2,label='Apparent'); a.plot(ct.pred,ct['corr'],color=C['model'],lw=1.4,label='Bootstrap bias-corrected (B = 1000)')
a.plot([0,0.8],[0,0.8],ls=':',color='grey',label='Ideal')
a.text(0.02,0.56,f"Optimism-corrected C = {bt['C_corr']:.3f}\n  (including variable selection: {FB['corrected'][0]:.3f})\nCalibration slope (bootstrap) = {bt['slope']:.2f}\n  (including variable selection: {FB['corrected'][1]:.2f})\nBrier score = {bt['brier_corr']:.3f}",fontsize=7.2)
a.set_xlim(0,0.8); a.set_ylim(0,0.8); a.set_xlabel('Predicted probability'); a.set_ylabel('Observed proportion'); a.legend(fontsize=7,frameon=False,loc='lower right')
a.set_title('C  Calibration, development cohort',loc='left',fontsize=9,fontweight='bold'); a.set_aspect('equal',adjustable='box')
a=axs[1,1]
for col,lb,cc in [('p_orig','Original model','model'),('p_int','Intercept-recalibrated','clin'),('p_log','Logistic recalibration','endo')]:
    lo=pd.read_csv(f'out/loess_{col}.csv'); q99=rc[col].quantile(0.99); lo=lo[lo.p<=q99]
    a.plot(lo.p,lo.fit,color=C[cc],lw=1.4,label=lb)
q=pd.qcut(rc.p_orig,5,labels=False); g=rc.groupby(q).agg(p=('p_orig','mean'),o=('G01','mean'),n=('G01','size'))
se=np.sqrt(g.o*(1-g.o)/g.n); a.errorbar(g.p,g.o,yerr=1.96*se,fmt='o',color=C['model'],ms=4,capsize=2,lw=0.8,label='Quintiles (original model)')
a.plot([0,0.8],[0,0.8],ls=':',color='grey')
cnt,edges=np.histogram(rc.p_orig,bins=40,range=(0,0.8)); a.bar(edges[:-1],cnt/cnt.max()*0.08,width=edges[1]-edges[0],align='edge',color='#DDDDDD',zorder=0)
a.text(0.02,0.58,f"Calibration-in-the-large = {pv_['cal_int']:.2f} ({pv_['cal_int_lo']:.2f} to {pv_['cal_int_hi']:.2f})\nCalibration slope = {pv_['cal_slope']:.2f} ({pv_['cal_slope_lo']:.2f}–{pv_['cal_slope_hi']:.2f})\nE/O = {pv_['EO']:.2f}; ICI = {pv_['ICI']:.3f}".replace('-0.','−0.'),fontsize=7.2)
a.set_xlim(0,0.8); a.set_ylim(0,0.8); a.set_xlabel('Predicted probability'); a.set_ylabel('Observed proportion'); a.legend(fontsize=7,frameon=False,loc='lower right')
a.set_title('D  Calibration, temporal validation cohort',loc='left',fontsize=9,fontweight='bold'); a.set_aspect('equal',adjustable='box')
fig.tight_layout(h_pad=2.2,w_pad=2.0); save(fig,'Figure3')
# ---------- Figure 4: risk groups (A) and decision curves (B,C)
fig=plt.figure(figsize=(9.2,7.6)); gs=fig.add_gridspec(2,2,height_ratios=[1,1.05],hspace=0.42,wspace=0.28)
ax=fig.add_subplot(gs[0,:]); w=0.36; x=np.arange(3)
for k,(key,lb,cc) in enumerate([('risk_train','Development cohort','model'),('risk_valid','Temporal validation cohort','clin')]):
    g=pd.DataFrame(R[key]); xs=x+(k-0.5)*w
    ax.bar(xs,g.obs*100,w,color=C[cc],label=lb+' (observed)',alpha=0.9)
    ax.errorbar(xs,g.obs*100,yerr=[(g.obs-g.lo)*100,(g.hi-g.obs)*100],fmt='none',ecolor='k',capsize=2,lw=0.7)
    ax.plot(xs,g.pred*100,'D',color='k',ms=3.5,label='Mean predicted risk' if k==0 else None)
    for xi,n,e,h in zip(xs,g.n,g.events,g.hi): ax.text(xi,h*100+1.5,f"{e}/{n}",ha='center',fontsize=7)
ax.set_xticks(x); ax.set_xticklabels(['Low risk (<10%)','Intermediate risk (10% to <25%)','High risk (≥25%)']); ax.set_ylabel('Recurrence (%)')
ax.legend(fontsize=7,frameon=False,loc='upper left'); ax.set_ylim(0,62)
ax.set_title('A  Observed and predicted recurrence by risk group',loc='left',fontsize=9,fontweight='bold')
for pos,f,tt,leg in [(gs[1,0],'out/dca_train.csv','B  Decision curves, development cohort',True),(gs[1,1],'out/dca_valid.csv','C  Decision curves, temporal validation cohort',False)]:
    a=fig.add_subplot(pos); d=pd.read_csv(f); d=d[d.threshold<=0.50]
    for lb,nm,cc,ls in [('model','Full model','model','-'),('clin','Clinical-only model','clin','-'),('endo','Endoscopic-only model','endo','-'),('Treat All','Intensified surveillance for all','all','--'),('Treat None','Routine surveillance for all','none',':')]:
        s=d[d.label==lb]; a.plot(s.threshold,s.net_benefit,color=C[cc],ls=ls,lw=1.3,label=nm)
    a.set_ylim(-0.03,0.15); a.set_xlim(0,0.50); a.set_xlabel('Threshold probability'); a.set_ylabel('Net benefit')
    a.set_title(tt,loc='left',fontsize=9,fontweight='bold')
    if leg: a.legend(fontsize=6.8,frameon=False,loc='upper right')
save(fig,'Figure4')
# ---------- TIFF for Figures 1 and 2 (from existing 600-dpi renders)
for src,dst in [('fig/Figure1_flowchart.png','Figure1'),('fig/Figure_nomogram_dev.png','Figure2')]:
    im=Image.open(src).convert('RGB'); im.save(f'{OUT}/{dst}.png',dpi=(600,600)); 
import shutil
shutil.copy('fig/Figure1_flowchart.pdf',f'{OUT}/Figure1.pdf'); shutil.copy('fig/Figure_nomogram_dev.pdf',f'{OUT}/Figure2.pdf')
Image.open('fig/Figure1_flowchart.png').convert('RGB').save(f'{OUT}/Figure1.tif',dpi=(600,600),compression='tiff_lzw')
Image.open('fig/Figure_nomogram_dev.tif').convert('RGB').save(f'{OUT}/Figure2.tif',dpi=(600,600),compression='tiff_lzw')
for n in range(1,5):
    im=Image.open(f'{OUT}/Figure{n}.tif'); print(n,im.size,im.info.get('dpi'),im.mode)
