#!/usr/bin/env python3
"""Build and execute a reproducible Saihu 2024-2026 product-performance notebook."""

from __future__ import annotations

import argparse
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--saihu-2024", required=True, type=Path)
    parser.add_argument("--saihu-2025", required=True, type=Path)
    parser.add_argument("--saihu-2026", required=True, type=Path)
    parser.add_argument("--development-snapshot", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    paths = {
        "saihu_2024": str(args.saihu_2024).replace("\\", "\\\\"),
        "saihu_2025": str(args.saihu_2025).replace("\\", "\\\\"),
        "saihu_2026": str(args.saihu_2026).replace("\\", "\\\\"),
        "development": str(args.development_snapshot).replace("\\", "\\\\"),
    }

    nb = nbf.v4.new_notebook()
    nb["metadata"]["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb["metadata"]["language_info"] = {"name": "python", "version": "3.11"}

    nb["cells"] = [
        nbf.v4.new_markdown_cell(
            """# 结合赛狐数据识别2026年表现较好的产品

## tl;dr

- 木质字母/数字是当前最确定的稳定产品族：美国站2026年截至8月24日净销售额约131.1万美元、毛利润约15.8万美元；按日销售额较2025年增长约6.4%，按日毛利润增长约17.2%。
- 美国站“8件套60cm轮胎泳圈”是2026年高利润增长款，但泳圈产品族季节性强；其中两个最大销售SKU毛利率只有7.3%和12.8%，不能按销售额盲目扩量。
- 小鸡围兜、斜角抽屉挡片以及部分粉色/黑色/复古木质字母同时具备正利润、可接受退货和跨年持续性，适合保持或小幅扩量。
- 百叶窗清洁器不是2026年的“表现好”产品：美国站产品族按日销售额较2025年下降约75.9%，按日毛利润下降约93.0%；但转化率26.2%、退货率2.9%，更像流量/类目/成本结构需要修复，而不是需求体验全面失效。
- 新品开发父ASIN与赛狐匹配覆盖有限，而且大父体包含历史SKU；父体表现只能用于识别有潜力的产品族，不能把全部销售归因于今年新品。
"""
        ),
        nbf.v4.new_markdown_cell(
            """## Context & Methods

### Key Assumptions

- 最小经营决策粒度为“店铺 + 站点 + ASIN + SKU”。
- 2024和2025为完整年度；2026只覆盖1月1日至8月24日，共236天。同比使用日均值，避免把部分年度直接和全年相比。
- 跨站点币种不同，不将USD、CAD、EUR和GBP直接相加比较；跨年趋势重点看美国站USD。
- “毛利润”沿用赛狐导出口径。没有完整批次成本和广告前贡献利润拆解，因此不是财务审计后的净利润。
- `广告花费 / 净销售额`是TACOS-like广告费率；ACoS使用广告花费/广告销售额。广告为0可能是未投放，也可能是数据未接入，不能自动解释为自然流量优秀。
- 稳定核心筛选条件用于排序，不是永久经营阈值：2026净销售额至少$2,000、毛利率至少15%、退货率不高于10%、2024–2026均为正毛利润、2026日均销售和日均利润相对2025下降不超过30%。
"""
        ),
        nbf.v4.new_code_cell(
            f"""from pathlib import Path
import json
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display

FILES = {{
    2024: Path(r'{paths['saihu_2024']}'),
    2025: Path(r'{paths['saihu_2025']}'),
    2026: Path(r'{paths['saihu_2026']}'),
}}
DEVELOPMENT_SNAPSHOT = Path(r'{paths['development']}')
DAYS = {{2024: 366, 2025: 365, 2026: 236}}
KEY = ['店铺', '站点', 'ASIN', 'SKU']

plt.rcParams.update({{
    'figure.figsize': (10, 5),
    'axes.grid': True,
    'grid.alpha': 0.2,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS', 'DejaVu Sans'],
    'axes.unicode_minus': False,
}})
"""
        ),
        nbf.v4.new_markdown_cell("## Data\n\n### 1. Load sources and confirm grain"),
        nbf.v4.new_code_cell(
            """frames = {}
quality_rows = []
for year, path in FILES.items():
    frame = pd.read_excel(path)
    frame['年份'] = year
    frames[year] = frame
    quality_rows.append({
        '年份': year,
        '记录数': len(frame),
        '字段数': len(frame.columns) - 1,
        '唯一经营键': len(frame[KEY].drop_duplicates()),
        '重复经营键记录': int(frame.duplicated(KEY, keep=False).sum()),
        'SKU缺失': int(frame['SKU'].isna().sum()),
        '有净销售额记录': int(frame['净销售额'].gt(0).sum()),
    })

all_data = pd.concat(frames.values(), ignore_index=True)
display(pd.DataFrame(quality_rows))
"""
        ),
        nbf.v4.new_markdown_cell("### 2. Site summary for 2026"),
        nbf.v4.new_code_cell(
            """current = frames[2026].copy()
site_summary = current.groupby(['站点', '币种'], dropna=False).agg(
    记录数=('ASIN', 'size'),
    活跃SKU=('净销售额', lambda values: int(values.gt(0).sum())),
    净销售额=('净销售额', 'sum'),
    毛利润=('毛利润', 'sum'),
    销量=('销量', 'sum'),
    退货量=('退货量', 'sum'),
    Sessions=('Sessions', 'sum'),
    广告花费=('广告花费', 'sum'),
    广告销售额=('广告销售额', 'sum'),
).reset_index()
site_summary['毛利率'] = site_summary['毛利润'] / site_summary['净销售额']
site_summary['退货率'] = site_summary['退货量'] / site_summary['销量']
site_summary['转化率'] = site_summary['销量'] / site_summary['Sessions']
site_summary['广告费率'] = site_summary['广告花费'] / site_summary['净销售额']
site_summary['ACoS'] = site_summary['广告花费'] / site_summary['广告销售额'].replace(0, np.nan)
display(site_summary)
"""
        ),
        nbf.v4.new_markdown_cell("## Results\n\n### 3. Product-family trends on the US site"),
        nbf.v4.new_code_cell(
            """FAMILY_RULES = {
    '木质字母/数字': r'字母|数字|wooden letter|wooden number',
    '百叶窗清洁器': r'百叶窗|blind cleaner',
    '泳圈': r'泳圈|pool float|swim ring',
    '抽屉挡片': r'抽屉挡片|抽屉片|drawer divider|drawer organizer',
    '小鸡围兜': r'小鸡围兜|chicken bib',
    '肩垫': r'肩垫|shoulder pad',
}

text = (all_data['品名'].fillna('') + ' ' + all_data['标题'].fillna('')).str.lower()
family_rows = []
for family, pattern in FAMILY_RULES.items():
    subset = all_data[text.str.contains(pattern, regex=True) & all_data['站点'].eq('美国')]
    for year, group in subset.groupby('年份'):
        sales = group['净销售额'].sum()
        profit = group['毛利润'].sum()
        units = group['销量'].sum()
        sessions = group['Sessions'].sum()
        returns = group['退货量'].sum()
        ad_spend = group['广告花费'].sum()
        ad_sales = group['广告销售额'].sum()
        family_rows.append({
            '产品族': family,
            '年份': year,
            'SKU数': group['SKU'].nunique(),
            '净销售额': sales,
            '毛利润': profit,
            '日均销售额': sales / DAYS[year],
            '日均毛利润': profit / DAYS[year],
            '毛利率': profit / sales if sales else np.nan,
            '退货率': returns / units if units else np.nan,
            '转化率': units / sessions if sessions else np.nan,
            '广告费率': ad_spend / sales if sales else np.nan,
            'ACoS': ad_spend / ad_sales if ad_sales else np.nan,
        })

family = pd.DataFrame(family_rows)
display(family.sort_values(['产品族', '年份']))

pivot = family.pivot(index='产品族', columns='年份', values='日均毛利润')
pivot[[2024, 2025, 2026]].plot(kind='bar')
plt.title('美国站重点产品族日均毛利润（2026截至8月24日）')
plt.xlabel('产品族')
plt.ylabel('日均毛利润（USD）')
plt.xticks(rotation=30, ha='right')
plt.tight_layout()
plt.show()
"""
        ),
        nbf.v4.new_markdown_cell("### 4. Stable core ASIN/SKU combinations"),
        nbf.v4.new_code_cell(
            """history = current.copy()
for year in [2024, 2025]:
    columns = KEY + ['净销售额', '毛利润', '毛利率', '销量', '退货率', '转化率', '广告花费']
    prior = frames[year][columns].copy().rename(
        columns={column: f'{column}_{year}' for column in columns if column not in KEY}
    )
    history = history.merge(prior, on=KEY, how='left')

history['销售日速同比'] = (history['净销售额'] / DAYS[2026]) / (history['净销售额_2025'] / DAYS[2025]) - 1
history['利润日速同比'] = (history['毛利润'] / DAYS[2026]) / (history['毛利润_2025'] / DAYS[2025]) - 1
history['广告费率'] = history['广告花费'] / history['净销售额'].replace(0, np.nan)

stable_mask = (
    history['站点'].eq('美国')
    & history['净销售额'].ge(2000)
    & history['毛利润'].gt(0)
    & history['毛利率'].ge(0.15)
    & history['退货率'].le(0.10)
    & history['毛利润_2024'].gt(0)
    & history['毛利润_2025'].gt(0)
    & history['销售日速同比'].ge(-0.30)
    & history['利润日速同比'].ge(-0.30)
)

stable = history[stable_mask].sort_values('毛利润', ascending=False).copy()
stable_columns = [
    '店铺', 'ASIN', 'SKU', '品名', '净销售额', '毛利润', '毛利率', '退货率',
    '转化率', '广告费率', '销售日速同比', '利润日速同比'
]
display(stable[stable_columns].head(20))
"""
        ),
        nbf.v4.new_markdown_cell("### 5. 2026 profit leaders and their risks"),
        nbf.v4.new_code_cell(
            """us_active = history[history['站点'].eq('美国') & history['净销售额'].gt(0)].copy()
leaders = us_active.sort_values('毛利润', ascending=False).head(25).copy()
leader_columns = [
    '店铺', 'ASIN', 'SKU', '品名', '净销售额', '毛利润', '毛利率', '退货率',
    '转化率', '广告费率', 'ACoS', '销售日速同比', '利润日速同比'
]
display(leaders[leader_columns])

plot_data = us_active[(us_active['毛利润'] > 0) & (us_active['净销售额'] >= 1000)].copy()
sizes = np.clip(np.sqrt(plot_data['净销售额']) * 3, 20, 500)
plt.scatter(plot_data['毛利率'], plot_data['毛利润'], s=sizes, alpha=0.35, color='#2563eb')
for _, row in plot_data.nlargest(8, '毛利润').iterrows():
    plt.annotate(row['ASIN'], (row['毛利率'], row['毛利润']), xytext=(4, 4), textcoords='offset points', fontsize=8)
plt.axvline(0.15, color='#dc2626', linestyle='--', linewidth=1, label='15%毛利率参考线')
plt.title('美国站2026年利润额与毛利率（气泡大小=净销售额）')
plt.xlabel('毛利率')
plt.ylabel('毛利润（USD）')
plt.legend()
plt.tight_layout()
plt.show()
"""
        ),
        nbf.v4.new_markdown_cell("### 6. Match 2026 development records to Saihu parent families"),
        nbf.v4.new_code_cell(
            """development = pd.DataFrame(json.loads(DEVELOPMENT_SNAPSHOT.read_text(encoding='utf-8'))['records'])
development['开发日期'] = pd.to_datetime(development['时间'], errors='coerce', utc=True).dt.tz_convert('Asia/Shanghai').dt.tz_localize(None)
development_2026 = development[development['开发日期'].dt.year.eq(2026)].copy()
development_2026['ASIN列表'] = development_2026['上架ASIN（父体）'].fillna('').astype(str).map(
    lambda value: re.findall(r'B0[A-Z0-9]{8}', value.upper())
)
development_asins = development_2026[
    ['_record_id', '编号', '产品中文名', '开发员', '站点', '开发日期', 'ASIN列表']
].explode('ASIN列表').rename(columns={'ASIN列表': '开发ASIN'})
development_asins = development_asins[development_asins['开发ASIN'].fillna('').ne('')]

current_match = current.copy()
valid_parent = current_match['父ASIN'].astype(str).str.match(r'^B0[A-Z0-9]{8}$')
current_match['匹配ASIN'] = current_match['父ASIN'].where(valid_parent, current_match['ASIN'])
matched = development_asins.merge(current_match, left_on='开发ASIN', right_on='匹配ASIN', how='left', suffixes=('_开发', '_赛狐'))

coverage = pd.DataFrame({
    '指标': ['2026开发记录', '带父体ASIN的开发记录', '唯一开发ASIN', '匹配到赛狐的开发记录', '匹配到赛狐的唯一开发ASIN'],
    '结果': [
        len(development_2026),
        int(development_2026['ASIN列表'].map(bool).sum()),
        development_asins['开发ASIN'].nunique(),
        matched.loc[matched['ASIN'].notna(), '_record_id'].nunique(),
        matched.loc[matched['ASIN'].notna(), '开发ASIN'].nunique(),
    ],
})
display(coverage)

matched_valid = matched[matched['ASIN'].notna()].copy()
parent_performance = matched_valid.groupby('开发ASIN', as_index=False).agg(
    产品中文名=('产品中文名', 'first'),
    开发日期=('开发日期', 'min'),
    SKU数=('SKU', 'nunique'),
    净销售额=('净销售额', 'sum'),
    毛利润=('毛利润', 'sum'),
    销量=('销量', 'sum'),
    Sessions=('Sessions', 'sum'),
    退货量=('退货量', 'sum'),
    广告花费=('广告花费', 'sum'),
    广告销售额=('广告销售额', 'sum'),
)
parent_performance['毛利率'] = parent_performance['毛利润'] / parent_performance['净销售额']
parent_performance['转化率'] = parent_performance['销量'] / parent_performance['Sessions']
parent_performance['退货率'] = parent_performance['退货量'] / parent_performance['销量']
parent_performance['广告费率'] = parent_performance['广告花费'] / parent_performance['净销售额']
parent_performance['ACoS'] = parent_performance['广告花费'] / parent_performance['广告销售额'].replace(0, np.nan)
display(parent_performance.sort_values('毛利润', ascending=False).head(20))
"""
        ),
        nbf.v4.new_markdown_cell(
            """## Takeaways

1. **保持并按SKU精细化管理木质字母/数字。** 该产品族规模最大、跨年日均利润仍增长，并已在FR/UK/CA形成销售。但美国站整体毛利率约12.1%，且不同字母、尺寸和颜色的退货率差异大，不应对父体统一加价或统一扩广告。
2. **有条件扩量：小鸡围兜、斜角抽屉挡片、部分粉色/黑色/复古字母。** 这些产品同时具备正利润、跨年稳定性和较好的转化/退货结构，适合按库存和真实贡献利润小幅扩量。
3. **泳圈是增长引擎但不是无条件扩量品。** 美国站2026产品族毛利润约2.66万美元；8件套60cm轮胎泳圈毛利率32.3%，明显优于两个最大销售SKU的7.3%和12.8%。应优先复制高毛利组合，不按销售额平均分配预算。
4. **百叶窗清洁器进入修复/收割轨道。** 2026美国站产品族毛利率约8.0%、广告费率18.9%、ACoS34.2%，日均利润较2025下降约93%；但转化率26.2%、退货率2.9%，说明保留高转化精准词和自然流量仍有价值，不建议简单全停。
5. **肩垫美国站需要降投和质量修复。** 2026毛利率约5.4%、退货率11.2%、广告费率16.9%；英国站结构相对更健康，可分站点处理。
6. **今年新品成功率暂不能完整计算。** 291条带ASIN记录只有106条开发记录能匹配到截至8月24日的赛狐数据；大父体又包含历史SKU。需要子SKU映射、上架后30/60/90天同龄表现和9–10月最新经营数据。
"""
        ),
    ]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    client = NotebookClient(nb, timeout=900, kernel_name="python3", allow_errors=False)
    executed = client.execute(cwd=str(args.output.parent))
    nbf.write(executed, args.output)
    print(args.output)


if __name__ == "__main__":
    main()
