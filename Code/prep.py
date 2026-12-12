import pandas as pd, numpy as np, re
def clean(c):
    m=re.search(r'\(([A-Z]\d+[a-z]?)',c); return m.group(1) if m else c
def load():
    x=pd.ExcelFile('input/胃息肉复发研究_原始数据_V1.2.xlsx')
    b=x.parse('表2_基线信息采集表'); b.columns=[clean(c) for c in b.columns]
    e=x.parse('表3b_双读终值'); e.columns=[clean(c) for c in e.columns]
    o=x.parse('表5_结局锁定表'); o=o.rename(columns={'主要终点：复发(G01)':'G01','任意大小复发(G01a)':'G01a','复合事件(G03)':'G03'})
    df=b.merge(e[['研究编号','D07','D07b','D08a','D08b','D08d','D08','D09','D10','D11','D12','D12a','D12b']],left_on='A01',right_on='研究编号').merge(o[['研究编号','G01','G01a','G03']],on='研究编号')
    df['date']=pd.to_datetime(df.D01); df['cohort']=np.where(df.date<'2022-01-01','train','valid')
    df['male']=(df.A02==1).astype(int); df['smoke_cur']=(df.A05==1).astype(int); df['smoke_ever']=(df.A05>0).astype(int)
    df['antrum']=df.D04.isin([4,5]).astype(int); df['multi']=(df.D05>=2).astype(int); df['multi3']=(df.D05>=3).astype(int)
    df['size10']=(df.D06>=10).astype(int); df['residual']=(df.D14==0).astype(int)
    df['hp_persist']=(df.B13==1).astype(int); df['open_atr']=(df.D11==2).astype(int)
    df['logsize']=np.log(df.D06)
    return df
