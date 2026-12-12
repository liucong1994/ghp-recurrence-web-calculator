suppressMessages(library(jsonlite))
A<-read.csv('analytic.csv'); d<-A[A$G01!=9,]
F<-readRDS('out/final_model.rds'); cf<-F$coefs; P<-F$P
lp<-as.vector(cbind(1,as.matrix(d[,P]))%*%cf); p<-plogis(lp)
write.csv(data.frame(id=d$A01,d[,P],p_R=p),'out/app_reference_predictions.csv',row.names=FALSE)
g<-cut(p,c(-Inf,.10,.25,Inf),labels=c('low','mid','high'),right=FALSE)
grp<-lapply(levels(g),function(l){y<-d$G01[g==l];bt<-binom.test(sum(y),length(y));list(group=l,n=length(y),pct=length(y)/nrow(d),events=sum(y),obs=mean(y),lo=bt$conf.int[1],hi=bt$conf.int[2])})
fb<-list(C_corr=0.7532659,shrink=F$shrink)
write_json(list(coefs=as.list(cf),groups=grp,final=fb,range_bmi=range(d$A04)),'out/app_ref.json',auto_unbox=TRUE,digits=10,pretty=TRUE)
print(do.call(rbind,lapply(grp,as.data.frame))); print(range(d$A04)); print(summary(p))
