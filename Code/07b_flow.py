import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42})
W,H=7.6,8.6                       # inches; data units = inches for exact measuring
fig=plt.figure(figsize=(W,H)); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,W); ax.set_ylim(0,H); ax.axis('off')
r=fig.canvas.get_renderer()
PADX,PADY,FS=0.14,0.10,8.3
B={}
def box(key,cx,cy,txt,fc='#F2F2F2',minw=0,bold_first=False):
    t=ax.text(cx,cy,txt,ha='center',va='center',fontsize=FS,linespacing=1.35,zorder=3)
    bb=t.get_window_extent(renderer=r).transformed(ax.transData.inverted())
    w=max(bb.width+2*PADX,minw); h=bb.height+2*PADY
    ax.add_patch(Rectangle((cx-w/2,cy-h/2),w,h,fc=fc,ec='black',lw=0.8,zorder=2))
    B[key]=dict(cx=cx,cy=cy,l=cx-w/2,r=cx+w/2,t=cy+h/2,b=cy-h/2)
def arrow(x1,y1,x2,y2):
    ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle='-|>',lw=0.8,color='black',mutation_scale=10,shrinkA=0,shrinkB=0),zorder=1)
def line(x1,y1,x2,y2): ax.plot([x1,x2],[y1,y2],color='black',lw=0.8,zorder=1,solid_capstyle='butt')
MX=2.55          # main column centre
SX=5.75          # side column centre
SW=3.2           # side box min width
box('scr',MX,8.0,'Patients with endoscopically resected gastric\nhyperplastic polyps ≥5 mm, January 2018 – December 2023\n(histology confirmed, adequate images,\ncomplete key variables*)\nn = 1650',minw=4.6)
box('ex1',SX,6.85,'Excluded: high-grade dysplasia or\nintramucosal carcinoma at baseline\nn = 7',fc='white',minw=SW)
box('ex2',SX,5.75,'Excluded: no surveillance EGD within\n6–24 months and no documented\nreason for loss to follow-up†\nn = 639',fc='white',minw=SW)
box('coh',MX,4.55,'Study cohort\nn = 1004',minw=2.6)
box('lost',SX,4.55,'Primary endpoint not assessable\n(documented loss to follow-up)\nn = 58',fc='white',minw=SW)
box('ana',MX,3.35,'Included in the analysis\nn = 946 (148 recurrences, 15.6%)',minw=3.2)
DX,VX=1.35,4.45
box('dev',DX,1.25,'Development cohort\n(2018–2021)\nn = 669\nRecurrence: 101 (15.1%)\n\nLASSO with bootstrap\nstability selection;\nbootstrap internal validation',fc='#DCEAF7',minw=2.45)
box('val',VX,1.25,'Temporal validation cohort\n(2022–2023)\nn = 277\nRecurrence: 47 (17.0%)\n\nDiscrimination, calibration,\nrecalibration and\ndecision curve analysis',fc='#FCE9D9',minw=2.45)
# main vertical flow: screening -> study cohort (side exclusions branch off this trunk)
arrow(MX,B['scr']['b'],MX,B['coh']['t'])
for k in ('ex1','ex2'):
    arrow(MX,B[k]['cy'],B[k]['l'],B[k]['cy'])
# study cohort -> lost (side) and -> analysed
arrow(B['coh']['r'],B['coh']['cy'],B['lost']['l'],B['lost']['cy'])
arrow(MX,B['coh']['b'],MX,B['ana']['t'])
# split to two cohorts
ys=(B['ana']['b']+max(B['dev']['t'],B['val']['t']))/2
line(MX,B['ana']['b'],MX,ys); line(DX,ys,VX,ys)
arrow(DX,ys,DX,B['dev']['t']); arrow(VX,ys,VX,B['val']['t'])
# footnote on lost by period, under the lost box
ax.text(SX,B['lost']['b']-0.12,'By period: 2018–2021, n = 38; 2022–2023, n = 20',ha='center',va='top',fontsize=7.4,style='italic')
# sanity checks: no overlaps and side boxes clear of trunk
for k,v in B.items():
    for k2,v2 in B.items():
        if k<k2 and not (v['r']<=v2['l'] or v2['r']<=v['l'] or v['t']<=v2['b'] or v2['t']<=v['b']): raise SystemExit(f'overlap {k} {k2}')
assert B['ex1']['l']>MX and B['ex2']['l']>MX and B['lost']['l']>B['coh']['r']
assert B['scr']['b']>B['ex1']['t'] and B['ex2']['b']>B['coh']['t']
assert all(v['l']>=0.05 and v['r']<=W-0.05 and v['b']>=0.05 and v['t']<=H-0.05 for v in B.values())
ax.text(0.05,0.12,'*Patients excluded before screening (non-hyperplastic or malignant histology, inadequate images or missing key variables)\n  were not counted in the study database.\n†Includes patients treated in 2023 whose 24-month window had not closed by 31 December 2024; year of resection not retained.',ha='left',va='top',fontsize=6.8,style='italic',transform=ax.transData)
fig.savefig('fig/Figure1_flowchart.png',dpi=600,bbox_inches='tight',pad_inches=0.08)
fig.savefig('fig/Figure1_flowchart.pdf',bbox_inches='tight',pad_inches=0.08)
print({k:{kk:round(vv,2) for kk,vv in v.items()} for k,v in B.items()})
