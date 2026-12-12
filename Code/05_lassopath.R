suppressMessages(library(glmnet))
cv<-readRDS('cv_lasso.rds'); f<-cv$glmnet.fit
B<-as.matrix(f$beta); write.csv(data.frame(lambda=f$lambda,t(B)),'out/lasso_path.csv',row.names=FALSE)
write.csv(data.frame(lambda=cv$lambda,cvm=cv$cvm,cvup=cv$cvup,cvlo=cv$cvlo,nz=cv$nzero),'out/lasso_cv.csv',row.names=FALSE)
cat(cv$lambda.min,cv$lambda.1se,'\n')
