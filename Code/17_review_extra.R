suppressMessages({library(pROC);library(jsonlite)})
A<-read.csv('analytic.csv'); A$year<-as.integer(substr(A$D01,1,4))
F<-as.data.frame(readxl::read_excel('input/胃息肉复发研究_原始数据_V1.2.xlsx',sheet='表4_随访记录表')); names(F)[1:3]<-c('id','date','int'); F$int<-suppressWarnings(as.numeric(F$int))
w<-F[!is.na(F$int)&F$int>=6&F$int<=24,]; w<-w[order(w$id,w$int),]; w<-w[!duplicated(w$id),]; A$first_int<-w$int[match(A$A01,w$id)]
A$maxobs<-as.numeric(as.Date('2024-12-31')-as.Date(A$D01))/30.4375
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d'); P9<-setdiff(P,'B12b')
M<-readRDS('out/model.rds'); RV<-fromJSON('out/review_analyses.json')
d<-A[A$G01!=9,]; d$p10<-plogis(as.vector(cbind(1,as.matrix(d[,P]))%*%M$coefs)); d$p9<-plogis(as.vector(cbind(1,as.matrix(d[,P9]))%*%unlist(RV$noanticoag_coef)))
v<-d[d$cohort=='valid',]; t<-d[d$cohort=='train',]
r10<-roc(v$G01,v$p10,quiet=TRUE); r9<-roc(v$G01,v$p9,quiet=TRUE); X<-list()
X$delong_10_vs_9<-roc.test(r10,r9,paired=TRUE)$p.value
X$dev_auc_9<-as.numeric(auc(t$G01,t$p9,quiet=TRUE))
# group-level validation with no-anticoag model
g9<-cut(v$p9,c(-Inf,.10,.25,Inf),right=FALSE); X$groups9<-as.data.frame.matrix(table(g9,v$G01))
# repeated truncation simulation (200 replicates)
set.seed(20261212); mx23<-A$maxobs[A$year==2023]
sims<-replicate(200,{sh<-sample(mx23,nrow(t),replace=TRUE); k<-t$first_int<=sh; c(as.numeric(auc(t$G01[k],t$p10[k],quiet=TRUE)),mean(t$G01[k]),sum(k))})
X$trunc_sim<-list(auc_med=median(sims[1,]),auc_q=quantile(sims[1,],c(.025,.975)),rec_med=median(sims[2,]),n_med=median(sims[3,]),auc_full=as.numeric(auc(t$G01,t$p10,quiet=TRUE)),rec_full=mean(t$G01))
X$interval_or<-exp(c(coef(glm(G01~first_int,binomial,d))[2],confint.default(glm(G01~first_int,binomial,d))[2,]))
X$interval_p<-summary(glm(G01~first_int,binomial,d))$coef[2,4]
# by-year table
X$by_year<-do.call(rbind,lapply(2018:2023,function(y){a<-A[A$year==y,]; s<-a[a$G01!=9,]
 data.frame(year=y,cohort=nrow(a),lost=sum(a$G01==9),analysed=nrow(s),events=sum(s$G01),rec=round(100*mean(s$G01),1),
  int=sprintf('%.1f (%.1f–%.1f)',median(s$first_int),quantile(s$first_int,.25),quantile(s$first_int,.75)),gt18=round(100*mean(s$first_int>18),1),
  maxobs=sprintf('%.0f–%.0f',floor(min(a$maxobs)),floor(max(a$maxobs))),complete=ifelse(min(a$maxobs)>=24,'Complete','Truncated'))}))
print(X); write_json(X,'out/review_extra.json',auto_unbox=TRUE,digits=6,pretty=TRUE)
