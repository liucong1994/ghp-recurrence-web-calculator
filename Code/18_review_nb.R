suppressMessages({library(pROC);library(jsonlite)})
A<-read.csv('analytic.csv'); d<-A[A$G01!=9,]; v<-d[d$cohort=='valid',]
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d'); P9<-setdiff(P,'B12b')
M<-readRDS('out/model.rds'); RV<-fromJSON('out/review_analyses.json')
p10<-plogis(as.vector(cbind(1,as.matrix(v[,P]))%*%M$coefs)); p9<-plogis(as.vector(cbind(1,as.matrix(v[,P9]))%*%unlist(RV$noanticoag_coef)))
nb<-function(p,y,h) sum(p>=h&y==1)/length(y)-sum(p>=h&y==0)/length(y)*h/(1-h)
th<-seq(0.01,0.5,0.01); y<-v$G01; prev<-mean(y)
rng<-function(p){m<-sapply(th,function(h)nb(p,y,h)); a<-prev-(1-prev)*th/(1-th); range(th[m>pmax(a,0)+1e-12])}
X<-list(nb10_primary=nb(p10,y,.1),nb10_noanticoag=nb(p9,y,.1),nb10_all=prev-(1-prev)*.1/.9,range_primary=rng(p10),range_noanticoag=rng(p9),
 sens10_9=mean(p9[y==1]>=.1),npv10_9=mean(y[p9<.1]==0),flag10_9=mean(p9>=.1))
print(X); write_json(X,'out/review_nb.json',auto_unbox=TRUE,digits=6,pretty=TRUE)
