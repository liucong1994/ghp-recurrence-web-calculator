suppressMessages(library(jsonlite))
A<-read.csv('analytic.csv'); d<-A[A$G01!=9,]; v<-d[d$cohort=='valid',]
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d')
M<-readRDS('out/model.rds'); cf<-M$coefs
lpv<-as.vector(cbind(1,as.matrix(v[,P]))%*%cf); g<-glm(v$G01~lpv,binomial); rc<-unname(coef(g))
lp<-as.vector(cbind(1,as.matrix(d[,P]))%*%cf)
write.csv(data.frame(id=d$A01,d[,P],cohort=d$cohort,G01=d$G01,p_R=plogis(lp),p_recal_R=plogis(rc[1]+rc[2]*lp)),'out/app_reference_predictions_dev.csv',row.names=FALSE)
out<-list(coefs=setNames(as.list(unname(cf)),names(cf)),recal=rc,shrink=M$shrink)
write_json(out,'out/dev_model_exact.json',auto_unbox=TRUE,digits=NA,pretty=TRUE)
cat(sprintf('%.15g\n',c(cf,rc)))
