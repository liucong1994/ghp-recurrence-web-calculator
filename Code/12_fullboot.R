suppressMessages({library(glmnet);library(pROC);library(jsonlite)})
A<-read.csv('analytic.csv')
A$hp_cur<-as.integer(A$B01==1); A$hp_erad<-as.integer(A$B01==2); A$closed_atr<-as.integer(A$D11==1); A$cold<-as.integer(A$D13==2); A$hot<-as.integer(A$D13>=3)
cand<-c('male','A03','A04','smoke_cur','A06','A08','A09','A10','hp_cur','hp_erad','hp_persist','B05','B08','B12a','B12b','antrum','multi','D06','residual','D07b','D08a','D08b','D08d','open_atr','closed_atr','cold','hot')
t<-A[A$G01!=9&A$cohort=='train',]; X0<-as.matrix(t[,cand]); y0<-t$G01
pipeline<-function(X,y){ cv<-cv.glmnet(X,y,family='binomial',nfolds=10); lam<-cv$lambda.1se
  sel<-matrix(0,100,ncol(X)); for(b in 1:100){i<-sample(nrow(X),replace=TRUE); f<-glmnet(X[i,],y[i],family='binomial',lambda=lam); sel[b,]<-as.numeric(coef(f)[-1,1]!=0)}
  v<-colnames(X)[colMeans(sel)>=0.6]; if(length(v)==0) v<-colnames(X)[which.max(colMeans(sel))]
  g<-glm(y~.,binomial,data.frame(y=y,X[,v,drop=FALSE])); list(v=v,g=g)}
met<-function(g,X,y){lp<-predict(g,data.frame(X)); c(auc=as.numeric(auc(y,plogis(lp),quiet=TRUE)),slope=coef(glm(y~lp,binomial))[2],brier=mean((plogis(lp)-y)^2))}
set.seed(20240610)
B<-200; opt<-matrix(NA,B,3); nsel<-numeric(B); vs<-list()
for(b in 1:B){i<-sample(nrow(X0),replace=TRUE); p<-pipeline(X0[i,],y0[i]); app<-met(p$g,X0[i,],y0[i]); tst<-met(p$g,X0,y0); opt[b,]<-app-tst; nsel[b]<-length(p$v); vs[[b]]<-p$v}
o<-colMeans(opt); names(o)<-c('auc','slope','brier')
# apparent of the unpenalised 10-predictor model
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d'); g<-glm(G01~.,binomial,t[,c('G01',P)])
app<-met(g,t[,P],t$G01)
R<-list(B=B,optimism=o,apparent=app,corrected=c(auc=app[[1]]-o[[1]],slope=1-o[[2]],brier=app[[3]]-o[[3]]),nsel_median=median(nsel),nsel_range=range(nsel),
  freq=as.list(sort(table(unlist(vs))/B,decreasing=TRUE)))
write_json(R,'out/fullboot.json',auto_unbox=TRUE,digits=5,pretty=TRUE); print(R)
