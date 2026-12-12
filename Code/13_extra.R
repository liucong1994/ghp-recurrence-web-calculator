suppressMessages({library(pROC);library(jsonlite);library(pmsampsize);library(DescTools)})
A<-read.csv('analytic.csv'); A$year<-as.integer(substr(A$D01,1,4))
F<-readxl::read_excel('input/胃息肉复发研究_原始数据_V1.2.xlsx',sheet='表4_随访记录表'); F<-as.data.frame(F); names(F)[1:3]<-c("id","date","int"); F$int<-suppressWarnings(as.numeric(F$int))
w<-F[!is.na(F$int)&F$int>=6&F$int<=24,]; w<-w[order(w$id,w$int),]; w<-w[!duplicated(w$id),]
A$first_int<-w$int[match(A$A01,w$id)]
early<-unique(F$id[!is.na(F$int)&F$int<6]); R<-list(n_early_egd=length(early))
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d')
M<-readRDS('out/model.rds'); cf<-M$coefs; lpf<-function(d) as.vector(cbind(1,as.matrix(d[,P]))%*%cf)
d<-A[A$G01!=9,]; d$lp<-lpf(d); d$p<-plogis(d$lp); v<-d[d$cohort=='valid',]; t<-d[d$cohort=='train',]
vm<-function(s){r<-roc(s$G01,s$p,quiet=TRUE);ci<-as.numeric(ci.auc(r));c(n=nrow(s),ev=sum(s$G01),auc=ci[2],lo=ci[1],hi=ci[3],slope=coef(glm(G01~lp,binomial,s))[2],citl=coef(glm(G01~offset(lp),binomial,s))[1])}
R$valid_2022only<-vm(v[v$year==2022,]); R$valid_2023only<-vm(v[v$year==2023,])
# interval association & adjusted
R$interval_assoc<-summary(glm(G01~first_int,binomial,d))$coef[2,]
R$interval_adj_valid<-summary(glm(G01~lp+first_int,binomial,v))$coef
R$interval_by_year<-tapply(d$first_int,d$year,function(x) c(median(x),max(x)))
# platform
A$p260<-as.integer(grepl('260',A$D03)); d$p260<-A$p260[match(d$A01,A$A01)]
R$p260_by_cohort<-tapply(A$p260,A$cohort,function(x)c(sum(x),length(x),mean(x)))
R$p260_rec<-tapply(d$G01,d$p260,mean)
R$auc_by_platform<-lapply(split(d,d$p260),function(s)vm(s))
t$p260<-d$p260[match(t$A01,d$A01)]; R$p260_adj<-summary(glm(G01~lp+p260,binomial,t))$coef['p260',]
# model without anticoagulant
P2<-setdiff(P,'B12b'); g2<-glm(as.formula(paste('G01~',paste(P2,collapse='+'))),binomial,t); lp2<-predict(g2,v)
R$noanticoag_valid<-c(auc=as.numeric(auc(v$G01,plogis(lp2),quiet=TRUE)),slope=coef(glm(v$G01~lp2,binomial))[2])
# shrink 0.826 alternative (selection-aware)
fb<-fromJSON('out/fullboot.json'); s2<-fb$corrected[2]; g<-glm(as.formula(paste('G01~',paste(P,collapse='+'))),binomial,t)
b2<-coef(g)[-1]*s2; i2<-coef(glm(t$G01~offset(as.vector(as.matrix(t[,P])%*%b2)),binomial))[1]
lp3<-as.vector(i2+as.matrix(v[,P])%*%b2); R$alt_shrink<-c(s=s2,slope=coef(glm(v$G01~lp3,binomial))[2],citl=coef(glm(v$G01~offset(lp3),binomial))[1],EO=sum(plogis(lp3))/sum(v$G01))
# ICI with R loess for recalibrations
rc<-read.csv('out/valid_recal.csv'); ici<-function(p,y){lo<-loess(y~p,span=0.75,degree=2);mean(abs(fitted(lo)-p))}
R$ici_R<-sapply(c('p_orig','p_int','p_log'),function(c)ici(rc[[c]],rc$G01)); R$brier_R<-sapply(c('p_orig','p_int','p_log'),function(c)mean((rc[[c]]-rc$G01)^2))
# Hp persistence unknown coded as persistent
t$hp_p9<-as.integer(t$B13%in%c(1,9)); t$hp_cur<-as.integer(t$B01==1); t$hp_erad<-as.integer(t$B01==2)
gh<-glm(G01~male+A04+A06+A08+A10+B05+B12b+antrum+D08b+D08d+hp_cur+hp_erad+hp_p9,binomial,t); R$hp_p9<-exp(c(coef(gh)['hp_p9'],confint.default(gh)['hp_p9',]))
R$hp9_n<-c(all=sum(A$B13==9),analysed=sum(d$B13==9))
# sample size with 27 params
s27<-pmsampsize(type='b',cstatistic=0.80,parameters=27,prevalence=0.151); R$ss27<-c(n=s27$sample_size,ev=s27$events)
# EGGIM kappa excluding only 99
r<-as.data.frame(readxl::read_excel('input/胃息肉复发研究_原始数据_V1.2.xlsx',sheet='表3_内镜图像双读表')); names(r)<-c('id','img','reader','D07','D08a','D08b','D08d','D09','D10','D12','note')
r1<-r[r$reader=='EP01',]; r2<-r[r$reader=='EP02',]; r2<-r2[match(r1$id,r2$id),]; ok<-r1$D12!=99&r2$D12!=99
lev<-sort(unique(c(r1$D12[ok],r2$D12[ok]))); tb<-table(factor(r1$D12[ok],lev),factor(r2$D12[ok],lev))
R$eggim<-list(n=sum(ok),agree=mean(r1$D12[ok]==r2$D12[ok]),k=CohenKappa(tb,conf.level=.95),kw=CohenKappa(tb,weights='Equal-Spacing',conf.level=.95))
# adjudicators
o<-as.data.frame(readxl::read_excel('input/胃息肉复发研究_原始数据_V1.2.xlsx',sheet='表5_结局锁定表')); R$adj_disagree<-sum(o[[8]]=='否')
# PPI RR
R$ppi_rr<-c(mean(t$G01[t$B05==1]),mean(t$G01[t$B05==0]))
R$low_risk_recur_valid<-sum(v$G01[v$p<0.10]); 
write_json(R,'out/extra.json',auto_unbox=TRUE,digits=5,pretty=TRUE); print(R)
