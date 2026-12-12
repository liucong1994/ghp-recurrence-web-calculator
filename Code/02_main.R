suppressMessages({library(rms);library(pROC);library(glmnet);library(dcurves);library(pmsampsize);library(jsonlite)})
set.seed(20240603)
A<-read.csv('analytic.csv')
A$hp_cur<-as.integer(A$B01==1); A$hp_erad<-as.integer(A$B01==2); A$closed_atr<-as.integer(A$D11==1)
A$cold<-as.integer(A$D13==2); A$hot<-as.integer(A$D13>=3)
d<-A[A$G01!=9,]; t<-d[d$cohort=='train',]; v<-d[d$cohort=='valid',]
R<-list()
## sample size
ss<-pmsampsize(type='b',cstatistic=0.80,parameters=10,prevalence=round(mean(t$G01),3))
R$sampsize<-list(n=ss$sample_size,events=ss$events, epp=ss$EPP, train_epp=sum(t$G01)/10)
## univariable ORs (training)
uni_vars<-c('male','A03','A04','smoke_cur','A06','A08','A09','A10','hp_cur','hp_erad','hp_persist','B05','B08','B12a','B12b','antrum','multi','D06','residual','D07b','D08a','D08b','D08d','closed_atr','open_atr','cold','hot')
or_row<-function(fit,var){b<-coef(fit)[var];se<-sqrt(diag(vcov(fit)))[var];c(OR=exp(b),lo=exp(b-1.96*se),hi=exp(b+1.96*se),p=2*pnorm(-abs(b/se)))}
uni<-t(sapply(uni_vars,function(x){f<-glm(as.formula(paste('G01~',x)),binomial,t);or_row(f,x)}))
write.csv(uni,'out/uni_train.csv')
# per 10 years / per 5 mm reported later via scaling
uni_s<-rbind(age10={t$a10<-t$A03/10;f<-glm(G01~a10,binomial,t);or_row(f,'a10')}, size5={t$s5<-t$D06/5;f<-glm(G01~s5,binomial,t);or_row(f,'s5')})
write.csv(uni_s,'out/uni_scaled.csv')
## final predictors
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d')
fm<-as.formula(paste('G01~',paste(P,collapse='+')))
g<-glm(fm,binomial,t)
mv<-t(sapply(P,function(x) or_row(g,x))); write.csv(mv,'out/multi_train.csv')
# full cohort multivariable (sensitivity)
gF<-glm(fm,binomial,d); write.csv(t(sapply(P,function(x) or_row(gF,x))),'out/multi_full.csv')
# VIF
R$vif<-as.list(car::vif(g))
## internal validation (bootstrap 1000)
dd<-datadist(t); options(datadist='dd')
L<-lrm(fm,t,x=TRUE,y=TRUE)
val<-rms::validate(L,B=1000)
R$boot<-list(C_app=(val['Dxy','index.orig']+1)/2, C_corr=(val['Dxy','index.corrected']+1)/2, slope=val['Slope','index.corrected'],
  intercept=val['Intercept','index.corrected'], brier_app=val['B','index.orig'], brier_corr=val['B','index.corrected'], R2_app=val['R2','index.orig'], R2_corr=val['R2','index.corrected'])
shrink<-val['Slope','index.corrected']
## shrunken model: coefficients * shrink, intercept re-estimated
lp0<-model.matrix(fm,t)[,-1]%*%coef(g)[-1]
b_sh<-coef(g)[-1]*shrink
int_sh<-coef(glm(t$G01~offset(as.vector(model.matrix(fm,t)[,-1]%*%b_sh)),binomial))[1]
coefs<-c(int_sh,b_sh); names(coefs)[1]<-'(Intercept)'
write.csv(data.frame(term=names(coefs),orig=coef(g),shrunk=coefs),'out/coefficients.csv',row.names=FALSE)
lpf<-function(dat) as.vector(cbind(1,as.matrix(dat[,P]))%*%coefs)
t$lp<-lpf(t); v$lp<-lpf(v); d$lp<-lpf(d); t$p<-plogis(t$lp); v$p<-plogis(v$lp)
## performance
perf<-function(y,p,lp){r<-roc(y,p,quiet=TRUE,ci=TRUE); ci<-as.numeric(ci.auc(r,method='delong'))
 ci_int<-glm(y~offset(lp),binomial); cs<-glm(y~lp,binomial)
 cint<-confint.default(ci_int); csl<-confint.default(cs)[2,]
 lo<-loess(y~p,span=0.75,degree=2); ici<-mean(abs(fitted(lo)-p))
 br<-mean((p-y)^2); brmax<-mean(y)*(1-mean(y))^2+(1-mean(y))*mean(y)^2
 list(n=length(y),events=sum(y),auc=ci[2],auc_lo=ci[1],auc_hi=ci[3],cal_int=coef(ci_int)[1],cal_int_lo=cint[1],cal_int_hi=cint[2],
  cal_slope=coef(cs)[2],cal_slope_lo=csl[1],cal_slope_hi=csl[2],EO=sum(p)/sum(y),O=mean(y),E=mean(p),brier=br,scaled_brier=1-br/brmax,ICI=ici)}
R$perf_train<-perf(t$G01,t$p,t$lp); R$perf_valid<-perf(v$G01,v$p,v$lp)
# bootstrap CIs for validation Brier, E/O, ICI
bs<-replicate(1000,{i<-sample(nrow(v),replace=TRUE);y<-v$G01[i];p<-v$p[i];lp<-v$lp[i]
 c(brier=mean((p-y)^2), EO=sum(p)/sum(y), slope=coef(glm(y~lp,binomial))[2])})
R$valid_boot_ci<-apply(bs,1,quantile,c(.025,.975))
## thresholds performance (validation & training)
thr_tab<-function(y,p,th){tp<-sum(p>=th&y==1);fp<-sum(p>=th&y==0);fn<-sum(p<th&y==1);tn<-sum(p<th&y==0)
 c(th=th,sens=tp/(tp+fn),spec=tn/(tn+fp),ppv=tp/(tp+fp),npv=tn/(tn+fn),flag=mean(p>=th))}
R$thr<-list(train=t(sapply(c(.10,.15,.20,.25),function(h)thr_tab(t$G01,t$p,h))),valid=t(sapply(c(.10,.15,.20,.25),function(h)thr_tab(v$G01,v$p,h))))
# Youden in training
rt<-roc(t$G01,t$p,quiet=TRUE); yb<-coords(rt,'best',best.method='youden',ret=c('threshold','sensitivity','specificity')); R$youden<-yb
## risk groups
cutg<-function(p) cut(p,c(-Inf,.10,.25,Inf),labels=c('Low','Intermediate','High'),right=FALSE)
t$grp<-cutg(t$p); v$grp<-cutg(v$p)
rg<-function(dat){do.call(rbind,lapply(levels(dat$grp),function(l){s<-dat[dat$grp==l,];bt<-binom.test(sum(s$G01),nrow(s))
 data.frame(group=l,n=nrow(s),pct=nrow(s)/nrow(dat),events=sum(s$G01),obs=mean(s$G01),lo=bt$conf.int[1],hi=bt$conf.int[2],pred=mean(s$p))}))}
R$risk_train<-rg(t); R$risk_valid<-rg(v)
R$trend_valid<-prop.trend.test(table(v$grp,v$G01)[,2],table(v$grp))$p.value
R$risk_ORs<-exp(coef(glm(G01~grp,binomial,v)))
## comparator models (refit in training, evaluate in validation)
Pc<-c('male','A04','A06','A08','A10','B05','B12b'); Pe<-c('antrum','D08b','D08d')
gc<-glm(as.formula(paste('G01~',paste(Pc,collapse='+'))),binomial,t); ge<-glm(as.formula(paste('G01~',paste(Pe,collapse='+'))),binomial,t)
pc_v<-predict(gc,v,type='response'); pe_v<-predict(ge,v,type='response'); pf_v<-predict(g,v,type='response')
pc_t<-predict(gc,type='response'); pe_t<-predict(ge,type='response')
rv<-roc(v$G01,v$p,quiet=TRUE); rcv<-roc(v$G01,pc_v,quiet=TRUE); rev<-roc(v$G01,pe_v,quiet=TRUE)
rtt<-roc(t$G01,t$p,quiet=TRUE); rct<-roc(t$G01,pc_t,quiet=TRUE); ret<-roc(t$G01,pe_t,quiet=TRUE)
ciA<-function(r) as.numeric(ci.auc(r))
R$compare<-list(valid=list(full=ciA(rv),clin=ciA(rcv),endo=ciA(rev),p_full_clin=roc.test(rv,rcv)$p.value,p_full_endo=roc.test(rv,rev)$p.value),
 train=list(full=ciA(rtt),clin=ciA(rct),endo=ciA(ret),p_full_clin=roc.test(rtt,rct)$p.value,p_full_endo=roc.test(rtt,ret)$p.value))
# NRI/IDI full vs clinical in validation
idi<-function(y,pn,po){ (mean(pn[y==1])-mean(po[y==1]))-(mean(pn[y==0])-mean(po[y==0]))}
cnri<-function(y,pn,po){ up<-pn>po; dn<-pn<po; (mean(up[y==1])-mean(dn[y==1]))+(mean(dn[y==0])-mean(up[y==0]))}
nb<-replicate(1000,{i<-sample(nrow(v),replace=TRUE);c(idi(v$G01[i],v$p[i],pc_v[i]),cnri(v$G01[i],v$p[i],pc_v[i]))})
R$reclass<-list(IDI=idi(v$G01,v$p,pc_v),IDI_ci=quantile(nb[1,],c(.025,.975)),NRI=cnri(v$G01,v$p,pc_v),NRI_ci=quantile(nb[2,],c(.025,.975)))
## DCA
dv<-data.frame(y=v$G01,model=v$p,clin=pc_v,endo=pe_v); dt<-data.frame(y=t$G01,model=t$p,clin=pc_t,endo=pe_t)
dca_v<-dca(y~model+clin+endo,data=dv,thresholds=seq(0.01,0.5,0.01))$dca; dca_t<-dca(y~model+clin+endo,data=dt,thresholds=seq(0.01,0.5,0.01))$dca
write.csv(dca_v,'out/dca_valid.csv',row.names=FALSE); write.csv(dca_t,'out/dca_train.csv',row.names=FALSE)
## save predictions for figures
write.csv(data.frame(set='train',y=t$G01,p=t$p,lp=t$lp,grp=t$grp,clin=pc_t,endo=pe_t),'out/pred_train.csv',row.names=FALSE)
write.csv(data.frame(set='valid',y=v$G01,p=v$p,lp=v$lp,grp=v$grp,clin=pc_v,endo=pe_v),'out/pred_valid.csv',row.names=FALSE)
# bootstrap optimism-corrected calibration curve for training
cal<-rms::calibrate(L,B=1000,method="boot"); saveRDS(cal,'out/cal_train.rds')
write.csv(data.frame(pred=cal[,'predy'],app=cal[,'calibrated.orig'],corr=cal[,'calibrated.corrected']),'out/cal_train.csv',row.names=FALSE)
## points score (nomogram on shrunken coefficients): points = coef/max(abs) * 100 for binary, BMI per unit
saveRDS(list(coefs=coefs,P=P,shrink=shrink),'out/model.rds')
## subgroup AUC in validation and pooled
sub<-function(dat,lab){out<-list()
 for(s in list(c('Male','male==1'),c('Female','male==0'),c('Age <60','A03<60'),c('Age >=60','A03>=60'),c('Hp current','B01==1'),c('Hp negative/eradicated','B01!=1'),c('Single polyp','multi==0'),c('Multiple polyps','multi==1'),c('Size <10 mm','D06<10'),c('Size >=10 mm','D06>=10'),c('Complete resection','residual==0'),c('Residual polyps','residual==1'))){
  s2<-dat[with(dat,eval(parse(text=s[2]))),]; if(sum(s2$G01)>=5){r<-roc(s2$G01,s2$p,quiet=TRUE);ci<-as.numeric(ci.auc(r))
  out[[s[1]]]<-data.frame(set=lab,sub=s[1],n=nrow(s2),events=sum(s2$G01),auc=ci[2],lo=ci[1],hi=ci[3])}}
 do.call(rbind,out)}
d$p<-plogis(d$lp)
write.csv(rbind(sub(v,'valid'),sub(d,'all')),'out/subgroup_auc.csv',row.names=FALSE)
## metabolic burden dose-response (full complete-case, adjusted for other model vars except A08,A10)
d$metab<-d$A08+d$A10+d$A09; d$metab3<-pmin(d$metab,2)
gm<-glm(G01~factor(metab3)+male+A04+A06+B05+B12b+antrum+D08b+D08d,binomial,d[d$cohort=='train',])
R$metab<-list(tab=as.data.frame.matrix(table(d$metab3,d$G01)), OR=exp(cbind(coef(gm),confint.default(gm)))[2:3,],
 ptrend=summary(glm(G01~metab3+male+A04+A06+B05+B12b+antrum+D08b+D08d,binomial,d[d$cohort=='train',]))$coefficients['metab3',4])
## PPI duration dose-response
gp<-glm(G01~factor(B07)+male+A04+A06+A08+A10+B12b+antrum+D08b+D08d,binomial,t)
R$ppi_dur<-list(tab=as.data.frame.matrix(table(t$B07,t$G01)),OR=exp(cbind(coef(gp),confint.default(gp)))[2:4,],
 ptrend=summary(glm(G01~B07+male+A04+A06+A08+A10+B12b+antrum+D08b+D08d,binomial,t))$coefficients['B07',4])
## save
R$coefs<-coefs; R$shrink<-shrink
saveRDS(list(t=t,v=v,d=d,g=g,gc=gc,ge=ge),'out/objs.rds')
write_json(R,'out/results_main.json',auto_unbox=TRUE,digits=6,pretty=TRUE)
print(R[c('sampsize','boot','perf_train','perf_valid','compare','reclass','risk_valid','trend_valid','metab','ppi_dur')])
