suppressMessages({library(rms);library(jsonlite)})
A<-read.csv('analytic.csv'); d<-A[A$G01!=9,]; t<-d[d$cohort=='train',]
P<-c('male','A04','A06','A08','A10','B05','B12b','antrum','D08b','D08d')
M<-readRDS('out/model.rds'); cf<-M$coefs
t$Sex<-factor(t$male,0:1,c('Female','Male')); t$BMI<-t$A04
yn<-function(x) factor(x,0:1,c('No','Yes'))
t$Alcohol<-yn(t$A06); t$Hypertension<-yn(t$A08); t$Dyslipidemia<-yn(t$A10); t$PPI<-yn(t$B05); t$Anticoagulant<-yn(t$B12b)
t$Location<-factor(t$antrum,0:1,c('Non-antral','Antrum/angulus')); t$Erosion<-yn(t$D08b); t$Lobulation<-yn(t$D08d)
dd<-datadist(t); options(datadist='dd')
L<-lrm(G01~Sex+BMI+Alcohol+Hypertension+Dyslipidemia+PPI+Anticoagulant+Location+Erosion+Lobulation,t)
L$coefficients<-setNames(as.numeric(cf),names(L$coefficients))
nom<-nomogram(L,fun=plogis,fun.at=c(.02,.05,.1,.2,.3,.5,.7,.9),funlabel='Risk of recurrence',lp=FALSE,BMI=seq(16,38,2))
pl<-function(){par(mar=c(1,1,1,1),cex=0.9); plot(nom,xfrac=0.30,cex.axis=0.75,cex.var=0.95,col.grid=gray(c(0.85,0.95)),lmgp=0.25)}
png('fig/Figure_nomogram_dev.png',width=4800,height=3420,res=600); pl(); dev.off()
pdf('fig/Figure_nomogram_dev.pdf',width=8,height=5.7); pl(); dev.off()
tiff('fig/Figure_nomogram_dev.tif',width=8,height=5.7,units='in',res=600,compression='lzw'); pl(); dev.off()
sink('out/nomogram_dev_points.txt'); print(nom); sink()
# points scale: rms assigns 100 points to the predictor with the widest LP range
b<-cf[-1]; rng<-c(abs(b[names(b)!='A04']),A04=abs(b['A04'])*22); ppl<-100/max(rng); lp0<-cf[1]+b['A04']*16
ptAt<-function(p) (qlogis(p)-lp0)*ppl
RS<-fromJSON('out/results_sens.json')$recal
out<-list(pts_per_lp=ppl,anchor=names(which.max(rng)),points=round(rng*ppl),pt10=ptAt(.10),pt25=ptAt(.25),recal=RS)
print(out); write_json(out,'out/nomogram_dev.json',auto_unbox=TRUE,digits=8,pretty=TRUE)
# reference predictions for calculator verification (development model and recalibrated)
lp<-as.vector(cbind(1,as.matrix(d[,P]))%*%cf); pr<-plogis(RS$log_update[1]+RS$log_update[2]*lp)
write.csv(data.frame(id=d$A01,d[,P],p_R=plogis(lp),p_recal_R=pr),'out/app_reference_predictions_dev.csv',row.names=FALSE)
