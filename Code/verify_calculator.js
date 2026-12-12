// Checks the calculator's model code against R predictions for all 946 analysed patients.
// Usage: node verify_calculator.js <calculator.html> <validation_reference_predictions.csv>
const fs=require('fs');
const html=fs.readFileSync(process.argv[2]||'GHP_recurrence_calculator.html','utf8');
const code=html.split('/*MODEL-START*/')[1].split('/*MODEL-END*/')[0];
eval(code.replace('const MODEL','globalThis.MODEL').replace(/function (\w+)\(/g,'globalThis.$1=function('));
const rows=fs.readFileSync(process.argv[3]||'validation_reference_predictions.csv','utf8').trim().split('\n');
const hdr=rows[0].split(',').map(s=>s.replace(/"/g,'')); const ix=k=>hdr.indexOf(k);
const g=p=>p<0.10?0:(p<0.25?1:2);
let n=0,d1=0,d2=0,gm=0;
for(const line of rows.slice(1)){
  const c=line.split(',').map(s=>s.replace(/"/g,''));
  const x={male:+c[ix('male')],bmi:+c[ix('A04')],alcohol:+c[ix('A06')],htn:+c[ix('A08')],lipid:+c[ix('A10')],ppi:+c[ix('B05')],anticoag:+c[ix('B12b')],antrum:+c[ix('antrum')],erosion:+c[ix('D08b')],lobulation:+c[ix('D08d')]};
  const p=predict(x), pr=predictRecal(x);
  d1=Math.max(d1,Math.abs(p-(+c[ix('p_R')]))); d2=Math.max(d2,Math.abs(pr-(+c[ix('p_recal_R')]))); if(g(p)!==g(+c[ix('p_R')])) gm++; n++;
}
console.log(`patients ${n}; max |JS-R| main ${d1.toExponential(2)}; recalibrated ${d2.toExponential(2)}; risk-group mismatches ${gm}`);
