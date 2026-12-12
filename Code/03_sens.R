suppressMessages({library(rms);library(pROC);library(glmnet);library(jsonlite)})
set.seed(20240604)
A<-read.csv('analytic.csv')
A$hp_cur<-as.integer(A$B01==1); A$hp_erad<-as.integer(A$B01==2); A$closed_atr<-as.integer(A$D11==1)
A$cold<-as.integer(A$D13==2); A$hot<-as.integer(A$D13>=3); A$metab<-pmin(A$A08+A$A09+A$A10,2)
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d')
M<-readRDS('out/model.rds'); coefs<-M$coefs
lpf<-function(dat) as.vector(cbind(1,as.matrix(dat[,P]))%*%coefs)
fm<-as.formula(paste('G01~',paste(P,collapse='+')))
d<-A[A$G01!=9,]; t<-d[d$cohort=='train',]; v<-d[d$cohort=='valid',]; v$lp<-lpf(v); t$lp<-lpf(t)
R<-list()
orci<-function(f,vars){b<-coef(f)[vars];se<-sqrt(diag(vcov(f)))[vars];data.frame(var=vars,OR=exp(b),lo=exp(b-1.96*se),hi=exp(b+1.96*se),p=2*pnorm(-abs(b/se)))}
## 1 Loss to follow-up comparison
A$lost<-as.integer(A$G01==9)
lostvars<-c('male','A03','A04','A06','smoke_cur','A08','A09','A10','hp_cur','B05','B12b','antrum','multi','D06','D08b','D08d','residual')
R$lost_cmp<-t(sapply(lostvars,function(x){a<-A[[x]];if(length(unique(a))>2){p<-wilcox.test(a~A$lost)$p.value;c(mean(a[A$lost==0]),mean(a[A$lost==1]),p)} else {p<-suppressWarnings(fisher.test(table(a,A$lost))$p.value);c(mean(a[A$lost==0]),mean(a[A$lost==1]),p)}}))
## 2 Sensitivity analyses on training (multivariable ORs), each returns OR table + validation AUC
sens<-list()
fitv<-function(dat,form,lab){ tt<-dat[dat$cohort=='train',]; vv<-dat[dat$cohort=='valid',]
 g<-glm(form,binomial,tt); pv<-predict(g,vv,type='response'); r<-roc(vv[[all.vars(form)[1]]],pv,quiet=TRUE)
 o<-orci(g,P); o$analysis<-lab; o$n<-nrow(tt); o$events<-sum(tt[[all.vars(form)[1]]]); o$valid_auc<-as.numeric(auc(r)); o}
sens$main<-fitv(d,fm,'Main analysis')
# a) any-size recurrence
fa<-as.formula(paste('G01a~',paste(P,collapse='+'))); sens$any<-fitv(A[A$G01a!=9,],fa,'Recurrence of any size')
# b) exclude residual polyps
sens$nores<-fitv(d[d$residual==0,],fm,'Complete clearance only')
# c) adjusting for baseline Hp status and post-resection Hp persistence
g_hp<-glm(update(fm,.~.+hp_cur+hp_erad+hp_persist),binomial,t); sens$hp<-orci(g_hp,P); sens$hp$analysis<-'Additionally adjusted for H. pylori'
R$hp_adj<-orci(g_hp,c('hp_cur','hp_erad','hp_persist'))
# d) adjusting for polyp size, number, Yamada, resection method, atrophy
g_adj<-glm(update(fm,.~.+D06+multi+D07b+hot+cold+closed_atr+open_atr+A03),binomial,t); sens$adj<-orci(g_adj,P); sens$adj$analysis<-'Additionally adjusted for polyp/atrophy factors'
R$extra_adj<-orci(g_adj,c('D06','multi','D07b','hot','cold','closed_atr','open_atr','A03'))
# e) worst case/best case for lost (all lost=recur / none)
dw<-A; dw$G01w<-ifelse(dw$G01==9,1,dw$G01); dw$G01b<-ifelse(dw$G01==9,0,dw$G01)
gw<-glm(update(fm,G01w~.),binomial,dw[dw$cohort=='train',]); gb<-glm(update(fm,G01b~.),binomial,dw[dw$cohort=='train',])
sens$worst<-orci(gw,P); sens$worst$analysis<-'Lost to follow-up as recurrence'
sens$best<-orci(gb,P); sens$best$analysis<-'Lost to follow-up as no recurrence'
# f) IPW for loss to follow-up
At<-A[A$cohort=='train',]; gl<-glm(I(1-lost)~male+A03+A04+A06+smoke_cur+A08+A10+B05+B12b+antrum+D08b+D08d+D06+multi,binomial,At)
At$w<-1/predict(gl,type='response'); tw<-At[At$lost==0,]; tw$w<-tw$w*nrow(tw)/sum(tw$w)
gip<-suppressWarnings(glm(fm,binomial,tw,weights=w)); V<-sandwich::vcovHC(gip,type='HC0')
b<-coef(gip)[P]; se<-sqrt(diag(V))[P]; sens$ipw<-data.frame(var=P,OR=exp(b),lo=exp(b-1.96*se),hi=exp(b+1.96*se),p=2*pnorm(-abs(b/se)),analysis='Inverse probability of follow-up weighting')
R$ipw_wrange<-range(tw$w)
# g) LASSO lambda.min (penalised) validation AUC
cv<-readRDS('cv_lasso.rds'); cand<-rownames(coef(cv))[-1]
R$lasso_valid_auc<-c(min=as.numeric(auc(v$G01,as.vector(predict(cv,as.matrix(v[,cand]),s='lambda.min',type='response')))),
  se1=as.numeric(auc(v$G01,as.vector(predict(cv,as.matrix(v[,cand]),s='lambda.1se',type='response')))))
# h) Firth-like check skipped; full-cohort model (pooled)
SENS<-do.call(rbind,lapply(sens,function(x){x[,c('analysis','var','OR','lo','hi','p')]}))
write.csv(SENS,'out/sensitivity_ORs.csv',row.names=FALSE)
R$sens_valid_auc<-sapply(sens[c('main','any','nores')],function(x) c(n=x$n[1],events=x$events[1],auc=x$valid_auc[1]))
## 3 Recalibration in validation
ri<-glm(G01~offset(lp),binomial,v); rl<-glm(G01~lp,binomial,v)
v$p_orig<-plogis(v$lp); v$p_int<-plogis(v$lp+coef(ri)); v$p_log<-predict(rl,type='response')
R$recal<-list(int_update=coef(ri),log_update=coef(rl))
write.csv(v[,c('G01','p_orig','p_int','p_log')],'out/valid_recal.csv',row.names=FALSE)
## 4 Validation set: refit with cohort interaction test, and predictor effects in validation
R$cohort_interaction_p<-anova(glm(as.formula(paste('G01~(',paste(P,collapse='+'),')+I(cohort=="valid")')),binomial,d),
  glm(as.formula(paste('G01~(',paste(P,collapse='+'),')*I(cohort=="valid")')),binomial,d),test='Chisq')[2,'Pr(>Chi)']
gv<-glm(fm,binomial,v); write.csv(orci(gv,P),'out/multi_valid.csv',row.names=FALSE)
## 5 Final updated model on full cohort (n=946) with bootstrap shrinkage -> nomogram
dd<-datadist(d); options(datadist='dd')
Lf<-lrm(fm,d,x=TRUE,y=TRUE); vf<-rms::validate(Lf,B=1000)
R$final_boot<-list(C_app=(vf['Dxy','index.orig']+1)/2,C_corr=(vf['Dxy','index.corrected']+1)/2,slope=vf['Slope','index.corrected'],brier_corr=vf['B','index.corrected'],R2_corr=vf['R2','index.corrected'])
shf<-vf['Slope','index.corrected']; gF<-glm(fm,binomial,d); bf<-coef(gF)[-1]*shf
intf<-coef(glm(d$G01~offset(as.vector(as.matrix(d[,P])%*%bf)),binomial))[1]
cf<-c(intf,bf); names(cf)[1]<-'(Intercept)'
write.csv(data.frame(term=names(cf),orig=coef(gF),shrunk=cf,OR=exp(coef(gF)),OR_lo=exp(confint.default(gF))[,1],OR_hi=exp(confint.default(gF))[,2]),'out/final_model_coefs.csv',row.names=FALSE)
saveRDS(list(coefs=cf,P=P,shrink=shf),'out/final_model.rds')
calF<-rms::calibrate(Lf,B=1000); write.csv(data.frame(pred=calF[,'predy'],app=calF[,'calibrated.orig'],corr=calF[,'calibrated.corrected']),'out/cal_final.csv',row.names=FALSE)
# simple integer points: 1 point per 0.5 logit approx — derive points proportional to shrunk coefficient, BMI per 5 units
pts<-round(bf/ (bf['A04']*5) ) # BMI 5 units = 1 point reference
R$points_raw<-bf/(bf['A04']*5)
## 6 Biomarker subgroup: incremental value of PG/G17 on top of model (n with PG)
db<-d[!is.na(d$C01),]; db$lp<-lpf(db); db$lg17<-log(db$C04); db$lpgr<-log(db$C03)
g0<-glm(G01~lp,binomial,db); g1<-glm(G01~lp+lg17+lpgr,binomial,db)
R$biomarker<-list(n=nrow(db),events=sum(db$G01),lrt_p=anova(g0,g1,test='Chisq')[2,'Pr(>Chi)'],auc0=as.numeric(auc(db$G01,fitted(g0))),auc1=as.numeric(auc(db$G01,fitted(g1))),
  OR=exp(cbind(coef(g1),confint.default(g1)))[3:4,], pgpos=sum(db$C01<=70&db$C03<=3), g17_by_ppi=tapply(db$C04,db$B05,median),
  g17_ppi_p=wilcox.test(C04~B05,db)$p.value)
db$g17c<-cut(db$C04,c(-Inf,1.5,5.7,Inf),right=FALSE); R$biomarker$g17_tab<-as.data.frame.matrix(table(db$g17c,db$G01))
## 7 Secondary composite endpoint (any dysplasia/adenoma/cancer during follow-up) descriptive by risk group
A$lp<-lpf(A); A$p<-plogis(A$lp); A$grp<-cut(A$p,c(-Inf,.10,.25,Inf),labels=c('Low','Intermediate','High'),right=FALSE)
R$composite<-as.data.frame.matrix(table(A$grp,A$G03))
R$composite_total<-sum(A$G03)
## 8 Kappa table (recompute with CI)
r<-readxl::read_excel('input/胃息肉复发研究_原始数据_V1.2.xlsx',sheet='表3_内镜图像双读表'); r<-as.data.frame(r)
names(r)<-c('id','img','reader','D07','D08a','D08b','D08d','D09','D10','D12','note')
r1<-r[r$reader=='EP01',]; r2<-r[r$reader=='EP02',]; r2<-r2[match(r1$id,r2$id),]
kap<-function(a,b,w){DescTools::CohenKappa(table(a,b),weights=w,conf.level=0.95)}
K<-list()
for(x in c('D07','D08a','D08b','D08d','D09','D10','D12')){a<-r1[[x]];b<-r2[[x]];ok<-!((x=="D09"&(a==9|b==9))|(x=="D12"&(a==99|b==99)))
 if(x=='D07'||x=='D10'||x=='D12'){lev<-sort(unique(c(a[ok],b[ok])));aa<-factor(a[ok],lev);bb<-factor(b[ok],lev)} else {aa<-factor(a[ok]);bb<-factor(b[ok])}
 k0<-kap(aa,bb,'Unweighted'); kw<-if(x%in%c('D07','D10','D12')) kap(aa,bb,'Equal-Spacing') else c(NA,NA,NA)
 K[[x]]<-c(n=sum(ok),agree=mean(a[ok]==b[ok]),k=k0[1],klo=k0[2],khi=k0[3],kw=kw[1],kwlo=kw[2],kwhi=kw[3])}
R$kappa<-do.call(rbind,K)
## 9 Resolution summary
write_json(R,'out/results_sens.json',auto_unbox=TRUE,digits=6,pretty=TRUE)
print(R[c('lost_cmp','hp_adj','extra_adj','sens_valid_auc','lasso_valid_auc','recal','cohort_interaction_p','final_boot','points_raw','biomarker','composite','kappa','ipw_wrange')])
