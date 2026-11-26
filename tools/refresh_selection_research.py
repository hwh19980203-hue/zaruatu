"""刷新选品经营研究：原件只读；累计、滚动年与近期区间分别保留，不拼接为YTD。"""
from __future__ import annotations
import argparse, hashlib, json, re, warnings
from pathlib import Path
import numpy as np
import pandas as pd

KEY = ['店铺','站点','ASIN','SKU']
ROOT = Path(__file__).resolve().parents[2]
METRICS = ['销量','销售额','净销售额','毛利润','广告花费','广告销售额','本产品广告销售额','广告点击量','广告订单量','Sessions','退货量','退款','FBA可售','FBA在途']
LETTER = r'字母|数字|wooden letters?|wood letters?|wooden numbers?|wood numbers?'
WINDOWS = {'前28天':('2026-09-02','2026-09-29'),'近28天':('2026-09-30','2026-10-27'),
           '前7天':('2026-10-14','2026-10-20'),'近7天':('2026-10-21','2026-10-27'),
           '近14天':('2026-10-14','2026-10-27')}

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def serial(value):
    if isinstance(value,pd.DataFrame): return json.loads(value.to_json(orient='records',force_ascii=False))
    return value
def norm(d):
    d=d.copy()
    for c in KEY+['父ASIN','品名','标题']:
        if c not in d: d[c]=''
        d[c]=d[c].fillna('').astype(str).str.strip()
    if d.duplicated(KEY).any(): raise ValueError('经营键重复，停止合并')
    text=d['品名']+' '+d['标题']
    d['严格木质']=text.str.contains(LETTER,case=False,regex=True)&text.str.contains(r'木|wood',case=False,regex=True)
    missing=d['父ASIN'].isin(['','-','未知','nan'])
    d['组合ID']=d['父ASIN'].where(~missing,'子ASIN:'+d['ASIN'])
    d['组合口径']=np.where(missing,'缺父体，按子ASIN汇总','父ASIN组合')
    return d
def rates(t):
    for name,num,den in [('毛利润净销比','毛利润','净销售额'),('广告净销比','广告花费','净销售额'),
                         ('广告订单点击比','广告订单量','广告点击量'),('CPC','广告花费','广告点击量'),
                         ('报表ACoS','广告花费','广告销售额'),('期间退货销量比','退货量','销量')]:
        t[name]=t.get(num,0)/t[den] if t.get(den,0)>0 else None
    return t
def aggregate(d):
    return rates({c:float(d[c].sum(min_count=1)) for c in METRICS if c in d})
def trend(d):
    t={c:float(d[c].sum()) for c in WINDOWS}
    t['28天变化']=t['近28天']-t['前28天'];t['7天变化']=t['近7天']-t['前7天']
    t['28天增长率']=t['近28天']/t['前28天']-1 if t['前28天']>0 else None
    t['7天增长率']=t['近7天']/t['前7天']-1 if t['前7天']>0 else None
    return t
def compare_labels(row):
    if pd.isna(row.get('毛利润_近期')): return '近期未匹配；不能据此认定停售'
    if row['毛利润_近期']<0:
        return '旧YTD与近期均负利润' if row['毛利润_旧YTD']<0 else '旧YTD非负、近期负利润'
    return '旧YTD负、近期非负，待核实修复' if row['毛利润_旧YTD']<0 else '两期间均非负'

def run(catalogue:Path, output:Path):
    if output.exists(): raise FileExistsError('输出目录已存在，请用新的时间戳目录')
    warnings.filterwarnings('ignore',message='Workbook contains no default style')
    cat=json.loads(catalogue.read_text(encoding='utf-8'))
    src={s['id']:s for s in cat['sources']}
    hashes={}
    for s in src.values():
        p=Path(s['archived_path']); h=sha(p)
        if h!=s['sha256']: raise ValueError('归档原件哈希不符：'+p.name)
        hashes[str(p)]=h
    recent_path=Path(src['product_analysis_recent']['archived_path'])
    daily_path=Path(src['sales_by_asin_daily']['archived_path'])
    raw=norm(pd.read_excel(recent_path))
    mix=raw['店铺'].str.contains(',')|raw['站点'].str.contains(',')
    p=raw[~mix].copy()
    for c in METRICS:
        p[c]=pd.to_numeric(p[c],errors='coerce')
    if p[['销量','净销售额','毛利润','广告花费']].isna().any().any(): raise ValueError('核心指标缺失，停止汇总')
    u=norm(pd.read_excel(daily_path,sheet_name='销量'))
    dates=sorted(c for c in u if re.fullmatch(r'2026-\d\d-\d\d',str(c)))
    if len(dates)!=92 or dates[0]!='2026-07-29' or dates[-1]!='2026-10-28':
        raise ValueError('当前批次预期92天；新批次需重新设定完整日比较窗口')
    if u[dates].isna().any().any(): raise ValueError('逐日销量有空值，不能作零')
    if (u[dates].sum(axis=1)-u['小计']).abs().max()>1e-6: raise ValueError('逐日小计不闭合')
    for label,(a,b) in WINDOWS.items(): u[label]=u[[x for x in dates if a<=x<=b]].sum(axis=1)
    u['28天增长率']=u['近28天']/u['前28天'].replace(0,np.nan)-1
    u['7天增长率']=u['近7天']/u['前7天'].replace(0,np.nan)-1
    u['可售覆盖天数14']=u['FBA可售']/(u['近14天']/14).replace(0,np.nan)
    u['含在途覆盖天数14']=(u['FBA可售']+u['FBA在途'])/(u['近14天']/14).replace(0,np.nan)
    aligned=u[KEY].copy(); aligned['逐日区间销量']=u[[d for d in dates if d>='2026-08-30']].sum(axis=1)
    aligned=aligned.merge(p[KEY+['销量']],on=KEY,how='outer',indicator=True,validate='one_to_one')
    both=aligned[aligned['_merge'].eq('both')]
    qa={'区间源行数':len(raw),'跨店站合并排除':int(mix.sum()),'可归属区间行数':len(p),
        '每日行数':len(u),'每日日期数':len(dates),'每日空SKU行数':int(u['SKU'].eq('').sum()),
        '区间空SKU行数':int(p['SKU'].eq('').sum()),'缺父体按子ASIN行数':int(p['组合口径'].str.startswith('缺').sum()),
        '10月28日销量':float(u['2026-10-28'].sum()),'10月27日销量':float(u['2026-10-27'].sum()),
        '区间与逐日精确键匹配数':len(both),'匹配记录销量差':float((both['逐日区间销量']-both['销量']).sum()),
        '匹配记录销量相符数':int((both['逐日区间销量']-both['销量']).abs().lt(.01).sum())}
    us=p[p['站点'].eq('美国')&p['币种'].eq('USD')]
    wood=us[us['严格木质']].copy(); uw=u[u['站点'].eq('美国')&u['严格木质']].copy()
    # Same source supplies each window; don't reconstruct missing dates from annual summaries.
    daily=pd.DataFrame({'日期':dates,'严格木质销量':[float(uw[d].sum()) for d in dates],'全导出销量':[float(u[d].sum()) for d in dates]})
    daily=daily[daily['日期']<='2026-10-27'].copy()
    daily['木质7日均量']=daily['严格木质销量'].rolling(7,min_periods=7).mean()
    recent_rates=aggregate(wood)
    periods=[]
    history_files=[('2024全年','20240101-20241231'),('2025全年','20250101-20251231'),('2026截至8月24日','20260101-20260824')]
    history=None
    for label,datestr in history_files:
        path=Path('D:/下载')/f'产品分析-ASIN-列表-汇总-{datestr}(0).xlsx';hashes[str(path)]=sha(path)
        old=norm(pd.read_excel(path));old=old[old['站点'].eq('美国')&old['币种'].eq('USD')&old['严格木质']]
        periods.append({'期间':label,**aggregate(old)})
        if datestr=='20260101-20260824': history=old
    periods.append({'期间':'2026-08-30至10-28（文件名期间）',**recent_rates})
    common=history[KEY].merge(wood[KEY],on=KEY,how='inner',validate='one_to_one')
    common_before=history.merge(common,on=KEY,how='inner',validate='one_to_one')
    common_after=wood.merge(common,on=KEY,how='inner',validate='one_to_one')
    common_summary={'共同经营键数':len(common),'旧YTD描述指标':aggregate(common_before),'近期区间描述指标':aggregate(common_after),
                    '比较边界':'两期间长短和季节不同；仅描述共同样本比例差异，不能视为严格同比或广告因果'}
    # The rolling-year export has a distinct role, never a replacement for 2026 YTD.
    rolling=Path('D:/下载/产品分析-ASIN-列表-汇总-20251028-20261028(0).xlsx')
    if rolling.exists():
        hashes[str(rolling)]=sha(rolling);rd=norm(pd.read_excel(rolling));rd=rd[rd['站点'].eq('美国')&rd['币种'].eq('USD')&rd['严格木质']]
        rolling_summary={'期间':'2025-10-28至2026-10-28（文件名期间）','源行数':len(pd.read_excel(rolling)),**aggregate(rd)}
    else: rolling_summary=None
    groupcols=['店铺','站点','组合ID','组合口径']
    def groups(frame):
        records=[]
        for ids,g in frame.groupby(groupcols,dropna=False):
            names=' / '.join(g['品名'].drop_duplicates().tolist())
            records.append(dict(zip(groupcols,ids),品名=names,经营记录数=len(g),**aggregate(g)))
        return pd.DataFrame(records)
    parents=groups(wood).sort_values('毛利润')
    allparents=groups(p).sort_values('毛利润')
    parent_units=uw.groupby(['店铺','站点','组合ID'])[list(WINDOWS)].sum().reset_index()
    parents=parents.merge(parent_units,on=['店铺','站点','组合ID'],how='left',validate='one_to_one')
    parents['28天增长率']=parents['近28天']/parents['前28天'].replace(0,np.nan)-1
    parents['7天增长率']=parents['近7天']/parents['前7天'].replace(0,np.nan)-1
    # Track the same selected operating keys; absent rows stay unknown, not zero profit.
    watch=pd.read_csv(ROOT/'outputs/2026-10-21_经营工具与利润深挖/人工核查工作单.csv',encoding='utf-8-sig',keep_default_na=False)
    watch=watch[KEY+['品名','毛利润_较新快照']].rename(columns={'毛利润_较新快照':'毛利润_旧YTD'})
    recent_cols=KEY+['组合ID','净销售额','毛利润','广告花费','销量','退货量']
    watch=watch.merge(p[recent_cols].rename(columns={c:c+'_近期' for c in recent_cols if c not in KEY}),on=KEY,how='left',validate='one_to_one')
    watch['核查结论']=watch.apply(compare_labels,axis=1)
    watch['人工负责人']='';watch['已处理情况']='';watch['人工结论']=''
    focal_ids=['B0F5WH9ZWC','B0F6YDPJ6L','B0GHQBKKYM','B0CP4WBZKV','B0CLRK1SYG','B09N3VFVSR','B09NL3VV4Z']
    focal=p[p['ASIN'].isin(focal_ids)&p['站点'].eq('美国')].copy()
    trending_cols=KEY+list(WINDOWS)+['28天增长率','7天增长率','可售覆盖天数14','含在途覆盖天数14']
    focal=focal.merge(u[trending_cols],on=KEY,how='left',validate='one_to_one')
    for col in ['毛利润净销比','广告净销比','期间退货销量比']:
        num,den={'毛利润净销比':('毛利润','净销售额'),'广告净销比':('广告花费','净销售额'),'期间退货销量比':('退货量','销量')}[col]
        focal[col]=focal[num]/focal[den].where(focal[den]>0)
    inventory=u[KEY+['品名','严格木质','FBA可售','FBA在途']+list(WINDOWS)+['28天增长率','7天增长率','可售覆盖天数14','含在途覆盖天数14']].copy()
    # Reuse the existing all-product worklist after exact-key verification against raw recent data.
    actions=pd.read_csv(ROOT/'outputs/2026-10-29_赛狐近期经营研究/priority_actions.csv',encoding='utf-8-sig',keep_default_na=False)
    verify=actions[KEY+['毛利润']].merge(p[KEY+['毛利润']],on=KEY,how='left',validate='one_to_one',suffixes=('_工作单','_原件'))
    if verify['毛利润_原件'].isna().any() or (verify['毛利润_工作单']-verify['毛利润_原件']).abs().max()>.01: raise ValueError('已有行动清单与原始导出不一致')
    halloween=actions['品名'].str.contains(r'万圣|halloween',case=False,regex=True)
    actions.loc[halloween,'优化方向']='节后库存复盘'
    actions.loc[halloween,'具体建议']='截至11月1日万圣节已结束：核对残货、退货与售后；不外推节前销量追加跨境采购'
    actions.loc[halloween,'情景建议量']=''
    actions['更新日期']='2026-11-01';actions['人工批准量']=''
    all_daily=trend(u); wood_daily=trend(uw)
    loss=wood[wood['毛利润']<0];lossparent=parents[parents['毛利润']<0]
    snapshot={
        '更新日期':'2026-11-01','资料批次':cat['batch'],'完整日趋势截止':'2026-10-27',
        '近期区间':'2026-08-30至2026-10-28，仅文件名声称；表内无起止日',
        'wood_recent':recent_rates,'wood_daily':wood_daily,'all_recent':aggregate(p),'all_daily':all_daily,
        'common_periods':common_summary,
        '木质记录数':len(wood),'木质日销量记录数':len(uw),'木质负毛利子SKU广告占比':float(loss['广告花费'].sum()/wood['广告花费'].sum()),
        '木质负毛利组合广告占比':float(lossparent['广告花费'].sum()/wood['广告花费'].sum()),
        '木质亏损组合数':len(lossparent),'木质组合数':len(parents),'历史20条近期状态':watch['核查结论'].value_counts().to_dict(),
        'all_loss_parent_ad_share':float(allparents.loc[allparents['毛利润']<0,'广告花费'].sum()/p['广告花费'].sum()),
        'rolling':rolling_summary,'quality':qa,'source_hashes':hashes,
        'source_unchanged':all(sha(Path(p))==h for p,h in hashes.items())}
    if not snapshot['source_unchanged']: raise ValueError('分析期间输入变化')
    output.mkdir(parents=True)
    for frame,name in [(pd.DataFrame(periods),'严格木质分期经营指标'),(daily,'严格木质逐日销量'),(parents,'严格木质组合诊断'),
                       (watch,'历史20条更新核查单'),(focal,'原七个重点商品更新'),(actions,'全产品重点待办更新'),
                       (inventory,'逐日库存与销量核查'),(aligned,'区间逐日销量勾稽'),(allparents,'全产品组合经营底表'),(raw[mix],'排除的跨店站合并记录')]:
        frame.to_csv(output/(name+'.csv'),index=False,encoding='utf-8-sig')
    (output/'研究更新摘要.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    return snapshot

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--catalogue',type=Path,default=ROOT/'data/saihu/2026-10-28/catalogue.json')
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();s=run(a.catalogue,a.output)
    print(json.dumps({k:v for k,v in s.items() if k not in ['source_hashes','rolling']},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
