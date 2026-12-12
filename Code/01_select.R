suppressMessages({library(glmnet)})
d<-read.csv('analytic.csv'); d<-d[d$G01!=9,]
d$hp_cur<-as.integer(d$B01==1); d$hp_erad<-as.integer(d$B01==2); d$closed_atr<-as.integer(d$D11==1)
d$cold<-as.integer(d$D13==2); d$hot<-as.integer(d$D13>=3)
cand<-c('male','A03','A04','smoke_cur','A06','A08','A09','A10','hp_cur','hp_erad','hp_persist','B05','B08','B12a','B12b','antrum','multi','D06','residual','D07b','D08a','D08b','D08d','open_atr','closed_atr','cold','hot')
t<-d[d$cohort=='train',]; X<-as.matrix(t[,cand]); y<-t$G01
set.seed(20240601); cv<-cv.glmnet(X,y,family='binomial',nfolds=10)
saveRDS(cv,'cv_lasso.rds')
B<-500; sel<-matrix(0,B,length(cand),dimnames=list(NULL,cand))
set.seed(20240602)
for(b in 1:B){i<-sample(nrow(X),replace=TRUE); fit<-glmnet(X[i,],y[i],family='binomial',lambda=cv$lambda.1se); sel[b,]<-as.numeric(coef(fit)[-1,1]!=0)}
freq<-sort(colMeans(sel),decreasing=TRUE); print(round(freq,3))
write.csv(data.frame(var=names(freq),freq=freq),'stability.csv',row.names=FALSE)
cat('lambda.min',cv$lambda.min,'lambda.1se',cv$lambda.1se,'\n')
