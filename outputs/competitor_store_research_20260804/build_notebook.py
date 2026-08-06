from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient


OUT = Path(r"D:\选品\zaruatu\outputs\competitor_store_research_20260804")
NOTEBOOK = OUT / "竞品店铺研究分析.ipynb"

nb = nbf.v4.new_notebook()
nb["metadata"]["kernelspec"] = {
    "display_name": "Python 3",
    "language": "python",
    "name": "python3",
}
nb["metadata"]["language_info"] = {"name": "python", "version": "3"}

nb["cells"] = [
    nbf.v4.new_markdown_cell(
        """## tl;dr

本分析把原始竞品表中的品牌/店铺链接作为入口，使用 SellerSprite 2026-07 的竞品查询做全量品牌扫描，并对成功返回的数据进行可复现的数据质量、覆盖度和经营模型分析。销量、销售额、Review 与 BSR 字段本轮均未返回，因此不把任何品牌判定为“销量领先”；结论聚焦商品组合、主题方法和选品可复制性。"""
    ),
    nbf.v4.new_markdown_cell(
        """## Context & Methods

### Key Assumptions

- 市场为 Amazon US；历史月份为 2026-07。
- `total` 解释为接口返回的品牌 listing 记录覆盖量，可能包含变体或历史记录，不等同于独立父 ASIN 数，更不等同于销量。
- 每个品牌的 `first` 是接口首次返回的一个发现样本；只用于识别经营方向，不代表畅销款。
- 价格、利润率、评分等仅为 SellerSprite 返回的估算/快照，未用作最终利润或销量决策。
"""
    ),
    nbf.v4.new_code_cell(
        """from pathlib import Path
import json
import re
import numpy as np
import pandas as pd

OUT = Path(r'D:\\选品\\zaruatu\\outputs\\competitor_store_research_20260804')
source_path = OUT / 'data' / 'brand_scan_202607.json'
payload = json.loads(source_path.read_text(encoding='utf-8'))
raw = pd.DataFrame(payload['rows'])
raw['success'] = raw['code'].eq('OK')
raw['first'] = raw['first'].apply(lambda x: x if isinstance(x, dict) else {})

first_fields = ['asin','title','price','rating','availableDate','sellerName','sellerNation','fulfillment','profit','lqs','variations','imageUrl']
for field in first_fields:
    raw[field] = raw['first'].map(lambda x: x.get(field))
raw['availableDate'] = pd.to_datetime(raw['availableDate'], unit='ms', errors='coerce', utc=True)
raw['age_years'] = (pd.Timestamp('2026-08-04', tz='UTC') - raw['availableDate']).dt.days / 365.25
raw.head(3)"""
    ),
    nbf.v4.new_markdown_cell("## Data"),
    nbf.v4.new_code_cell(
        """coverage = pd.DataFrame({
    'metric': ['input brands', 'successful structured results', 'rate-limited', 'unauthorized', 'successful coverage'],
    'value': [len(raw), int(raw.success.sum()), int((raw.code=='ERROR_MAXIMUM_ACCESS_PER_MINUTE').sum()), int((raw.code=='ERROR_UNAUTHORIZED').sum()), raw.success.mean()]
})
coverage"""
    ),
    nbf.v4.new_markdown_cell("## Results"),
    nbf.v4.new_code_cell(
        """success = raw[raw.success].copy()
record_summary = success['total'].describe(percentiles=[.25,.5,.75,.9]).to_frame('retrieved_listing_records')
top_records = success[['brand','total','sellerName','title','price','rating','availableDate']].sort_values(['total','brand'], ascending=[False,True]).head(20)
record_summary, top_records"""
    ),
    nbf.v4.new_code_cell(
        """CATEGORY_RULES = {
    'Party / event / wedding': r'party|wedding|bridal|birthday|baby shower|tablecloth|table runner|confetti|favor|decor|balloon|banner|centerpiece|vow',
    'Classroom / office / education': r'classroom|school|teacher|student|pencil|bulletin|office|desk|folder|learning|calendar|whiteboard',
    'Apparel / wearable accessories': r'wear|shirt|dress|skirt|bra|headband|sleeve|sock|hat|mask|gaiter|hair|wristband',
    'Home / storage / organization': r'storage|organizer|basket|container|jar|box|cabinet|home|kitchen|holder',
    'Craft / DIY / art': r'craft|diy|stencil|bead|wire|sewing|paint|jewelry making',
    'Outdoor / sport / pool': r'outdoor|camp|pool|swim|sport|cooling|skateboard|flashlight',
    'Faith / inspirational / gifting': r'jesus|christ|religious|church|inspirational|motivational|gift',
    'Beauty / spa': r'makeup|spa|facial|cosmetic|nail|curl|mirror',
    'Pet': r'pet|dog|cat|rabbit|hamster|guinea pig',
}

def classify(title):
    text = str(title or '').lower()
    for category, pattern in CATEGORY_RULES.items():
        if re.search(pattern, text):
            return category
    return 'Other / mixed utility'

success['sample_category'] = success['title'].map(classify)
category_mix = success['sample_category'].value_counts().rename_axis('category').reset_index(name='brands')
category_mix['share'] = category_mix['brands'] / category_mix['brands'].sum()
category_mix"""
    ),
    nbf.v4.new_code_cell(
        """seller_network = (success.groupby('sellerName', dropna=False)
                  .agg(brands=('brand','nunique'), brand_list=('brand', lambda x: ', '.join(sorted(set(x)))), sample_rows=('brand','size'))
                  .reset_index()
                  .sort_values(['brands','sellerName'], ascending=[False,True]))
seller_network[seller_network['brands'] > 1].head(20)"""
    ),
    nbf.v4.new_code_cell(
        """target_low, target_high = 15.90, 29.90
sample_price = success['price'].dropna()
price_summary = {
    'sample_n': int(sample_price.size),
    'median_price': float(sample_price.median()),
    'p25_price': float(sample_price.quantile(.25)),
    'p75_price': float(sample_price.quantile(.75)),
    'share_in_15.90_29.90': float(sample_price.between(target_low, target_high, inclusive='both').mean()),
    'median_rating': float(success['rating'].dropna().median()),
    'median_age_years': float(success['age_years'].dropna().median()),
    'fba_share': float(success['fulfillment'].eq('FBA').mean()),
}
price_summary"""
    ),
    nbf.v4.new_code_cell(
        """portfolio_bands = pd.cut(success['total'], bins=[0,249,499,999,np.inf], labels=['<250','250-499','500-999','1000+'], include_lowest=True)
portfolio_distribution = portfolio_bands.value_counts().sort_index().rename_axis('record_band').reset_index(name='brands')
portfolio_distribution"""
    ),
    nbf.v4.new_code_cell(
        """strategic_payload = json.loads((OUT / 'data' / 'strategic_store_samples.json').read_text(encoding='utf-8'))
strategic_rows = []
for store in strategic_payload['stores']:
    prices = pd.Series(store['observed_prices'], dtype='float64')
    strategic_rows.append({
        'brand': store['brand'],
        'model': store['model'],
        'observed_listings': int(prices.size),
        'median_price': float(prices.median()),
        'price_min': float(prices.min()),
        'price_max': float(prices.max()),
        'share_in_15.90_29.90': float(prices.between(15.90, 29.90, inclusive='both').mean()),
    })
strategic_comparison = pd.DataFrame(strategic_rows).sort_values(['share_in_15.90_29.90','brand'], ascending=[False,True])
strategic_comparison"""
    ),
    nbf.v4.new_code_cell(
        """summary = {
    'input_brands': int(len(raw)),
    'successful_brands': int(success.shape[0]),
    'coverage_rate': float(success.shape[0] / len(raw)),
    'rate_limited': int((raw.code=='ERROR_MAXIMUM_ACCESS_PER_MINUTE').sum()),
    'unauthorized': int((raw.code=='ERROR_UNAUTHORIZED').sum()),
    'successful_total_records_median': float(success['total'].median()),
    'successful_total_records_p90': float(success['total'].quantile(.9)),
    **price_summary,
}

tables_dir = OUT / 'data'
top_records.to_csv(tables_dir / 'top_retrieved_record_brands.csv', index=False, encoding='utf-8-sig')
category_mix.to_csv(tables_dir / 'sample_category_mix.csv', index=False, encoding='utf-8-sig')
seller_network.to_csv(tables_dir / 'seller_network_from_first_samples.csv', index=False, encoding='utf-8-sig')
portfolio_distribution.to_csv(tables_dir / 'portfolio_distribution.csv', index=False, encoding='utf-8-sig')
strategic_comparison.to_csv(tables_dir / 'strategic_store_comparison.csv', index=False, encoding='utf-8-sig')
(tables_dir / 'analysis_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
summary"""
    ),
    nbf.v4.new_markdown_cell(
        """## Takeaways

1. 这些品牌更像高频上新、跨类目、批量装与主题换皮驱动的“商品组合工厂”，而非依赖单一品牌心智的精品品牌。
2. 对我方最可复制的是：稳定载体 + 主题/人群/场景变体 + 套装数量梯度；最不应复制的是无边界铺货和无法解释的跨类目扩张。
3. 当前证据足够做竞品结构和研究优先级，尚不足以做销量、市场规模、利润或最终立项。下一 Gate 需要 ASIN 销量/销售额/Review/BSR、关键词需求、供应链报价和 IP 核验。"""
    ),
]

OUT.mkdir(parents=True, exist_ok=True)
nbf.write(nb, NOTEBOOK)
client = NotebookClient(nb, timeout=120, kernel_name="python3")
executed = client.execute(cwd=str(OUT))
nbf.write(executed, NOTEBOOK)
print(NOTEBOOK)
