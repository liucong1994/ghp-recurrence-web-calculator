suppressMessages(library(rms))
A<-read.csv('analytic.csv'); d<-A[A$G01!=9,]
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d')
F<-readRDS('out/final_model.rds')
d$Sex<-factor(d$male,0:1,c('Female','Male')); d$BMI<-d$A04
yn<-function(x) factor(x,0:1,c('No','Yes'))
d$Alcohol<-yn(d$A06); d$Hypertension<-yn(d$A08); d$Dyslipidaemia<-yn(d$A10); d$PPI<-yn(d$B05); d$Anticoagulant<-yn(d$B12b)
d$Location<-factor(d$antrum,0:1,c('Non-antral','Antrum/angulus')); d$Erosion<-yn(d$D08b); d$Lobulation<-yn(d$D08d)
dd<-datadist(d); options(datadist='dd')
L<-lrm(G01~Sex+BMI+Alcohol+Hypertension+Dyslipidaemia+PPI+Anticoagulant+Location+Erosion+Lobulation,d)
cf<-F$coefs; L$coefficients<-setNames(as.numeric(cf),names(L$coefficients))
label(d$BMI)<-'BMI'
nom<-nomogram(L,fun=plogis,fun.at=c(.02,.05,.1,.2,.3,.5,.7,.9),funlabel='Risk of recurrence',lp=FALSE,
  BMI=seq(16,38,2))
pl<-function(){par(mar=c(1,1,1,1),cex=0.9); plot(nom,xfrac=0.30,cex.axis=0.75,cex.var=0.95,col.grid=gray(c(0.85,0.95)),lmgp=0.25)}
png('fig/Figure3_nomogram.png',width=2400,height=1700,res=300); pl(); dev.off()
pdf('fig/Figure3_nomogram.pdf',width=8,height=5.7); pl(); dev.off()
sink('out/nomogram_points.txt'); print(nom); sink()
cat(readLines('out/nomogram_points.txt'),sep='\n')
