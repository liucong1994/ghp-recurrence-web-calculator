A<-read.csv('analytic.csv'); d<-A[A$G01!=9,]; t<-d[d$cohort=='train',]; v<-d[d$cohort=='valid',]
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d')
o<-function(f,x){b<-coef(f)[x];se<-sqrt(vcov(f)[x,x]);c(exp(b),exp(b-1.96*se),exp(b+1.96*se))}
fm<-as.formula(paste('G01~',paste(P,collapse='+'))); gv<-glm(fm,binomial,v)
res<-t(sapply(P,function(x){ft<-glm(as.formula(paste('G01~',x)),binomial,t);fv<-glm(as.formula(paste('G01~',x)),binomial,v)
 pi<-summary(glm(as.formula(paste('G01~',x,'*cohort')),binomial,d))$coef[4,4]
 c(o(ft,x),o(fv,x),o(gv,x),pi)}))
colnames(res)<-c('ut','utl','uth','uv','uvl','uvh','mv','mvl','mvh','pint'); write.csv(res,'out/period_effects.csv'); print(round(res,2))
