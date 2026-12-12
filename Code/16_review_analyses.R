suppressMessages({library(rms);library(pROC);library(jsonlite);library(dcurves)})
set.seed(20261211)
A<-read.csv('analytic.csv'); A$year<-as.integer(substr(A$D01,1,4))
F<-as.data.frame(readxl::read_excel('input/胃息肉复发研究_原始数据_V1.2.xlsx',sheet='表4_随访记录表')); names(F)[1:3]<-c('id','date','int'); F$int<-suppressWarnings(as.numeric(F$int))
w<-F[!is.na(F$int)&F$int>=6&F$int<=24,]; w<-w[order(w$id,w$int),]; w<-w[!duplicated(w$id),]; A$first_int<-w$int[match(A$A01,w$id)]
O<-as.data.frame(readxl::read_excel('input/胃息肉复发研究_原始数据_V1.2.xlsx',sheet='表5_结局锁定表')); A$nohist<-as.integer(grepl('未取病理',O[[10]][match(A$A01,O[[1]])]))
d<-A[A$G01!=9,]; t<-d[d$cohort=='train',]; v<-d[d$cohort=='valid',]
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d'); P9<-setdiff(P,'B12b')
R<-list()
orci<-function(f,x){b<-coef(f)[x];se<-sqrt(diag(vcov(f)))[x];cbind(OR=exp(b),lo=exp(b-1.96*se),hi=exp(b+1.96*se),p=2*pnorm(-abs(b/se)))}
## A. univariable ORs with explicit reference categories (development cohort)
t$hp3<-relevel(factor(c('cur','erad','never')[t$B01]),'never'); t$atr3<-relevel(factor(c('none','closed','open')[t$D11+1]),'none')
t$res3<-relevel(factor(ifelse(t$D13==1,'forceps',ifelse(t$D13==2,'cold','hot'))),'forceps')
R$uni_hp<-orci(glm(G01~hp3,binomial,t),c('hp3cur','hp3erad')); R$uni_atr<-orci(glm(G01~atr3,binomial,t),c('atr3closed','atr3open')); R$uni_res<-orci(glm(G01~res3,binomial,t),c('res3cold','res3hot'))
R$n_ref<-list(hp=as.data.frame.matrix(table(t$hp3,t$G01)),atr=as.data.frame.matrix(table(t$atr3,t$G01)),res=as.data.frame.matrix(table(t$res3,t$G01)))
print(R[c('uni_hp','uni_atr','uni_res')]); 
## B. model performance helper (shrunken, fixed predictor set)
fitshrink<-function(vars,dat){fm<-as.formula(paste('G01~',paste(vars,collapse='+'))); dd <<- datadist(dat); options(datadist="dd")
 L<-lrm(fm,dat,x=TRUE,y=TRUE); val<-rms::validate(L,B=500); s<-val['Slope','index.corrected']; g<-glm(fm,binomial,dat)
 b<-coef(g)[-1]*s; i<-coef(glm(dat$G01~offset(as.vector(as.matrix(dat[,vars])%*%b)),binomial))[1]
 list(coef=c(i,b),shrink=s,Capp=(val['Dxy','index.orig']+1)/2,Ccorr=(val['Dxy','index.corrected']+1)/2)}
vperf<-function(m,vars,dat){lp<-as.vector(cbind(1,as.matrix(dat[,vars]))%*%m$coef); p<-plogis(lp); y<-dat$G01
 r<-roc(y,p,quiet=TRUE); ci<-as.numeric(ci.auc(r)); cs<-glm(y~lp,binomial); cl<-glm(y~offset(lp),binomial)
 lo<-loess(y~p,span=0.75,degree=2); g<-cut(p,c(-Inf,.10,.25,Inf),right=FALSE)
 thr<-0.10; tp<-sum(p>=thr&y==1); fp<-sum(p>=thr&y==0); nb<-tp/length(y)-fp/length(y)*thr/(1-thr)
 th<-seq(0.01,0.5,0.01); prev<-mean(y)
 nbm<-sapply(th,function(h) sum(p>=h&y==1)/length(y)-sum(p>=h&y==0)/length(y)*h/(1-h)); nba<-prev-(1-prev)*th/(1-th)
 better<-th[nbm>pmax(nba,0)+1e-12]
 list(auc=ci[2],lo=ci[1],hi=ci[3],slope=coef(cs)[2],slo=confint.default(cs)[2,1],shi=confint.default(cs)[2,2],citl=coef(cl)[1],EO=sum(p)/sum(y),brier=mean((p-y)^2),ici=mean(abs(fitted(lo)-p)),
  groups=as.data.frame.matrix(table(g,y)),nb10=nb,dca_range=range(better),n_dca=length(better))}
m10<-fitshrink(P,t); m9<-fitshrink(P9,t)
R$primary<-c(list(shrink=m10$shrink,Ccorr=m10$Ccorr),vperf(m10,P,v)); R$noanticoag<-c(list(shrink=m9$shrink,Ccorr=m9$Ccorr),vperf(m9,P9,v))
R$noanticoag_coef<-m9$coef
## C. excluding the 11 events without histological confirmation (all in development cohort)
R$nohist_n<-as.data.frame.matrix(table(d$nohist,d$cohort))
tx<-t[t$nohist==0,]; mx<-fitshrink(P,tx); R$nohist_excl<-c(list(n=nrow(tx),ev=sum(tx$G01),OR=orci(glm(as.formula(paste('G01~',paste(P,collapse='+'))),binomial,tx),P)),vperf(mx,P,v)[c('auc','lo','hi','slope','citl')])
tn<-t; tn$G01[tn$nohist==1]<-0; mn<-fitshrink(P,tn); R$nohist_asneg<-c(list(ev=sum(tn$G01)),vperf(mn,P,v)[c('auc','lo','hi','slope','citl')])
## D. truncation of the 6-24-month window by year of resection
A$maxobs<-as.numeric(as.Date('2024-12-31')-as.Date(A$D01))/30.4375
yr<-do.call(rbind,lapply(sort(unique(A$year)),function(y){a<-A[A$year==y,]; s<-a[a$G01!=9,]
 data.frame(year=y,cohort=nrow(a),lost=sum(a$G01==9),analysed=nrow(s),events=sum(s$G01),rec=mean(s$G01),
  int_med=median(s$first_int),int_q1=quantile(s$first_int,.25),int_q3=quantile(s$first_int,.75),gt12=mean(s$first_int>12),gt18=mean(s$first_int>18),
  maxobs_min=min(a$maxobs),maxobs_max=max(a$maxobs),window_complete=mean(a$maxobs>=24))}))
R$by_year<-yr; print(yr,digits=3)
d$p<-plogis(as.vector(cbind(1,as.matrix(d[,P]))%*%m10$coef))
aucg<-function(s){if(sum(s$G01)<5) return(NA); r<-roc(s$G01,s$p,quiet=TRUE); ci<-as.numeric(ci.auc(r)); c(n=nrow(s),ev=sum(s$G01),auc=ci[2],lo=ci[1],hi=ci[3])}
R$auc_by_interval<-list(all_le12=aucg(d[d$first_int<=12,]),all_gt12=aucg(d[d$first_int>12,]),val_le12=aucg(d[d$cohort=='valid'&d$first_int<=12,]),val_gt12=aucg(d[d$cohort=='valid'&d$first_int>12,]),
  dev_le12=aucg(d[d$cohort=='train'&d$first_int<=12,]),dev_gt12=aucg(d[d$cohort=='train'&d$first_int>12,]))
R$rec_by_interval<-as.list(tapply(d$G01,d$first_int>12,mean))
v22<-d[d$cohort=='valid'&d$year==2022,]; v23<-d[d$cohort=='valid'&d$year==2023,]
R$val2022<-vperf(m10,P,v22)[c('auc','lo','hi','slope','citl','EO')]; R$val2023<-vperf(m10,P,v23)[c('auc','lo','hi','slope','citl','EO')]
# development cohort with 2023-like truncation: keep only those whose first in-window EGD falls within each patient's 2023-equivalent observable window (resection date shifted to 2023)
tt<-d[d$cohort=='train',]; set.seed(7); sh<-sample(A$maxobs[A$year==2023],nrow(tt),replace=TRUE); keep<-tt$first_int<=sh
R$dev_trunc_sim<-c(kept=sum(keep),ev=sum(tt$G01[keep]),auc=as.numeric(auc(tt$G01[keep],tt$p[keep],quiet=TRUE)),auc_all=as.numeric(auc(tt$G01,tt$p,quiet=TRUE)))
print(R[c('primary','noanticoag')][[1]][c('auc','slope','citl','EO','brier','ici','nb10','dca_range')]); print(R$noanticoag[c('shrink','Ccorr','auc','lo','hi','slope','slo','shi','citl','EO','brier','ici','nb10','dca_range','groups')])
print(R$primary$groups); print(R[c('nohist_n','nohist_excl','nohist_asneg','auc_by_interval','rec_by_interval','val2022','val2023','dev_trunc_sim')])
write_json(R,'out/review_analyses.json',auto_unbox=TRUE,digits=6,pretty=TRUE)
