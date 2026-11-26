#!/usr/bin/env python3
"""Build and execute the 2026 product-selection analysis notebook."""

from __future__ import annotations

import argparse
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    snapshot = str(args.snapshot).replace("\\", "\\\\")
    nb = nbf.v4.new_notebook()
    nb["metadata"]["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb["metadata"]["language_info"] = {"name": "python", "version": "3.11"}

    nb["cells"] = [
        nbf.v4.new_markdown_cell(
            """# 2026年新品开发结构与流程分析

## tl;dr

- 2026年1月4日至10月15日共有378条开发记录，其中280条标记为节日品，说明选品组合已明显转向节日/事件驱动。
- 90天以上成熟记录的采购率为92.8%、上架率为94.7%；近90天记录仍在流程中，不能用较低上架率判断选品质量下降。
- 最近90天的主题主要集中于圣诞节、情人节/闺蜜节和宗教/文化节庆，适合继续做“主题 × 载体”研究，但要控制同主题堆款和IP风险。
- 表内利润率中位数为35%，只是开发阶段预估；没有销量、广告、退款、库存和实际贡献利润，不能据此判断哪些产品真正成功。
- 木质字母和百叶窗清洁刷在2026年新增开发记录中没有直接命中，应进入存量运营优化轨道，而不是当作2026净新品方向评价。
"""
        ),
        nbf.v4.new_markdown_cell(
            """## Context & Methods

### Key Assumptions

- 分析单位是“新品开发总表”的一条开发记录，不等同于一个唯一父体、SKU或商业成功案例。
- `时间`按开发日期解释，统计截止日固定为2026-10-15，时区使用Asia/Shanghai。
- `是否采购`、`是否上架`和流程状态只代表执行进度；不代表销量、利润或库存健康。
- 主题和载体由产品名、关键词、卖点与做法字段按可复核关键词规则归类，用于方向识别，不是人工审核后的精确类目。
- 多站点记录按站点标签展开，因此站点计数之和可以超过记录数。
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

SNAPSHOT = Path(r'{snapshot}')
AS_OF = pd.Timestamp('2026-10-15')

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
        nbf.v4.new_markdown_cell("## Data\n\n### 1. Load and scope the 2026 records"),
        nbf.v4.new_code_cell(
            """payload = json.loads(SNAPSHOT.read_text(encoding='utf-8'))
df = pd.DataFrame(payload['records'])
df['开发日期'] = pd.to_datetime(df['时间'], errors='coerce', utc=True).dt.tz_convert('Asia/Shanghai').dt.tz_localize(None)
df['上架日期_dt'] = pd.to_datetime(df['上架日期'], errors='coerce', utc=True).dt.tz_convert('Asia/Shanghai').dt.tz_localize(None)

y2026 = df[df['开发日期'].dt.year.eq(2026)].copy()
y2026['记录年龄天数'] = (AS_OF - y2026['开发日期']).dt.days
y2026['成熟度'] = pd.cut(
    y2026['记录年龄天数'],
    bins=[-1, 29, 59, 89, np.inf],
    labels=['0–29天', '30–59天', '60–89天', '90天以上'],
)

scope = pd.DataFrame({
    '指标': ['全表记录', '2026年记录', '2026年最早开发日期', '2026年最新开发日期', '字段数'],
    '结果': [len(df), len(y2026), y2026['开发日期'].min().date(), y2026['开发日期'].max().date(), payload['metadata']['all_field_count']],
})
display(scope)
"""
        ),
        nbf.v4.new_markdown_cell("### 2. Data-quality profile"),
        nbf.v4.new_code_cell(
            """key_fields = ['编号', '产品中文名', '站点', '开发员', '产品核心关键词', '供应商价格', '利润率', '上架ASIN（父体）', '上架日期']
quality = pd.DataFrame({
    '字段': key_fields,
    '非空数': [int(y2026[c].notna().sum()) for c in key_fields],
    '完整率': [y2026[c].notna().mean() for c in key_fields],
})
quality['完整率'] = quality['完整率'].map(lambda value: f'{value:.1%}')

duplicate_numbers = y2026['编号'].astype(str).str.strip().duplicated(keep=False)
quality_issues = pd.DataFrame({
    '检查': ['编号缺失', '重复编号涉及记录', '已上架但未采购', '有ASIN但未标上架', '已上架但缺上架日期', '上架日期早于开发日期', '开发已终止但仍标上架'],
    '异常数': [
        int(y2026['编号'].isna().sum()),
        int(duplicate_numbers.sum()),
        int((y2026['是否上架'].eq(True) & ~y2026['是否采购'].eq(True)).sum()),
        int((y2026['上架ASIN（父体）'].notna() & ~y2026['是否上架'].eq(True)).sum()),
        int((y2026['是否上架'].eq(True) & y2026['上架日期_dt'].isna()).sum()),
        int((y2026['上架日期_dt'].notna() & (y2026['上架日期_dt'] < y2026['开发日期'])).sum()),
        int((y2026['产品开发'].apply(lambda x: isinstance(x, list) and '已终止' in x) & y2026['是否上架'].eq(True)).sum()),
    ],
})
display(quality)
display(quality_issues)
"""
        ),
        nbf.v4.new_markdown_cell("## Results\n\n### 3. Development volume and maturity"),
        nbf.v4.new_code_cell(
            """monthly = y2026.groupby(y2026['开发日期'].dt.to_period('M')).size()
ax = monthly.plot(kind='bar', color='#2563eb')
ax.set_title('2026年新品开发记录数（月度，截止10月15日）')
ax.set_xlabel('开发月份')
ax.set_ylabel('记录数')
ax.tick_params(axis='x', rotation=45)
for index, value in enumerate(monthly.values):
    ax.text(index, value + 1, str(value), ha='center', va='bottom', fontsize=9)
plt.tight_layout()
plt.show()

def rate_table(frame, label):
    return {
        '范围': label,
        '记录数': len(frame),
        '已采购': int(frame['是否采购'].eq(True).sum()),
        '采购率': frame['是否采购'].eq(True).mean(),
        '已上架': int(frame['是否上架'].eq(True).sum()),
        '上架率': frame['是否上架'].eq(True).mean(),
        '有父体ASIN': int(frame['上架ASIN（父体）'].notna().sum()),
    }

maturity_table = pd.DataFrame([
    rate_table(y2026, '2026全年'),
    rate_table(y2026[y2026['记录年龄天数'] >= 90], '90天以上成熟记录'),
    rate_table(y2026[y2026['记录年龄天数'] < 90], '近90天记录'),
])
for c in ['采购率', '上架率']:
    maturity_table[c] = maturity_table[c].map(lambda value: f'{value:.1%}')
display(maturity_table)
"""
        ),
        nbf.v4.new_markdown_cell("### 4. Theme and carrier mix"),
        nbf.v4.new_code_cell(
            """THEMES = [
    ('情人节/闺蜜节', ['情人节', 'valentine', '闺蜜节', 'galentine']),
    ('圣诞节', ['圣诞', 'christmas']),
    ('万圣节', ['万圣', 'halloween']),
    ('复活节', ['复活', 'easter']),
    ('毕业/返校/教师', ['毕业', '返校', '开学', '教师', '老师', 'teacher', 'graduation', 'school']),
    ('婚礼/生日/派对', ['婚礼', '生日', '派对', '婚庆', 'baby shower', 'wedding', 'birthday', 'party']),
    ('宗教/文化节庆', ['基督', '圣经', '福音', '伊斯兰', '斋月', '穆斯林', '中国新年', '春节', '羊年', '犹太', 'religious', 'ramadan']),
    ('夏季/泳池/户外', ['泳池', '游泳', '夏季', '沙滩', '露营', '花园', '户外', 'pool', 'summer', 'beach', 'garden']),
    ('健康关怀/公益', ['乳腺癌', '癌症', 'awareness', 'pink ribbon', '关怀']),
]
CARRIERS = [
    ('文具/礼品', ['笔记本', '笔', '卡片', '便签', '书签', '礼物', 'notebook', 'pen', 'card', 'gift']),
    ('桌面/派对装饰', ['桌面', '餐桌', '蛋糕', '气球', '装饰', '摆件', '中心装饰', 'banner', 'balloon', 'cake']),
    ('挂饰/庭院标识', ['挂件', '花环', '门挂', '庭院', '插杆', '树饰', 'garland', 'wreath', 'yard sign']),
    ('穿戴/小配件', ['手链', '钥匙扣', '发带', '头巾', '胸针', '眼镜', '袜', 'bracelet', 'keychain']),
    ('包袋/收纳', ['化妆包', '袋', '收纳', '包', 'tote', 'bag']),
    ('木制/手工', ['木质', '木制', '木片', 'diy', 'craft']),
    ('工具/清洁', ['清洁', '刷', '工具', 'cleaner', 'brush']),
]

TEXT_FIELDS = ['产品中文名', '产品核心关键词', '流量来源与产品卖点', '产品做法']
def text_for(row):
    return ' '.join(str(row.get(c) or '') for c in TEXT_FIELDS).lower()

def classify(row, rules, fallback):
    text = text_for(row)
    for label, terms in rules:
        if any(term.lower() in text for term in terms):
            return label
    return fallback

y2026['主题'] = y2026.apply(lambda row: classify(row, THEMES, '常规/其他'), axis=1)
y2026['载体'] = y2026.apply(lambda row: classify(row, CARRIERS, '其他'), axis=1)
y2026['时段'] = np.where(y2026['记录年龄天数'] < 90, '近90天', '90天以上')

theme_cross = pd.crosstab(y2026['主题'], y2026['时段'])
theme_cross['合计'] = theme_cross.sum(axis=1)
theme_cross = theme_cross.sort_values('合计', ascending=True)
theme_cross[['90天以上', '近90天']].plot(kind='barh', stacked=True, color=['#94a3b8', '#f59e0b'])
plt.title('2026年新品开发主题结构：成熟记录与近90天')
plt.xlabel('开发记录数')
plt.ylabel('启发式主题')
plt.tight_layout()
plt.show()

display(theme_cross.sort_values('合计', ascending=False))
display(y2026['载体'].value_counts().rename_axis('载体').reset_index(name='记录数'))
"""
        ),
        nbf.v4.new_markdown_cell("### 5. Site mix and workflow status"),
        nbf.v4.new_code_cell(
            """sites = y2026['站点'].explode().value_counts().sort_values()
ax = sites.plot(kind='barh', color='#0f766e')
ax.set_title('2026年新品开发站点覆盖（多站点可重复计数）')
ax.set_xlabel('站点标签次数')
ax.set_ylabel('站点')
for index, value in enumerate(sites.values):
    ax.text(value + 1, index, str(value), va='center')
plt.tight_layout()
plt.show()

def first_value(value):
    return value[0] if isinstance(value, list) and value else '(空)'

workflow = pd.DataFrame({
    '产品开发': y2026['产品开发'].map(first_value).value_counts(),
    '产品运营': y2026['产品运营'].map(first_value).value_counts(),
}).fillna(0).astype(int)
display(workflow)
"""
        ),
        nbf.v4.new_markdown_cell("### 6. Development estimates and lead time"),
        nbf.v4.new_code_cell(
            """def parse_percent(value):
    if value is None:
        return np.nan
    match = re.search(r'-?\\d+(?:\\.\\d+)?', str(value).replace(',', ''))
    if not match:
        return np.nan
    number = float(match.group())
    return number / 100 if abs(number) > 1.5 else number

y2026['预估利润率'] = y2026['利润率'].map(parse_percent)
valid_lead = y2026[
    y2026['是否上架'].eq(True)
    & y2026['开发日期'].notna()
    & y2026['上架日期_dt'].notna()
].copy()
valid_lead['开发至上架天数'] = (valid_lead['上架日期_dt'] - valid_lead['开发日期']).dt.days
nonnegative_lead = valid_lead[valid_lead['开发至上架天数'] >= 0]

estimate_summary = pd.DataFrame({
    '指标': ['可解析预估利润率', '预估利润率中位数', '预估利润率25分位', '预估利润率75分位', '有效非负上架周期', '开发至上架中位天数', '开发至上架75分位天数'],
    '结果': [
        int(y2026['预估利润率'].notna().sum()),
        f"{y2026['预估利润率'].median():.1%}",
        f"{y2026['预估利润率'].quantile(.25):.1%}",
        f"{y2026['预估利润率'].quantile(.75):.1%}",
        len(nonnegative_lead),
        f"{nonnegative_lead['开发至上架天数'].median():.0f}",
        f"{nonnegative_lead['开发至上架天数'].quantile(.75):.0f}",
    ],
})
display(estimate_summary)
"""
        ),
        nbf.v4.new_markdown_cell("### 7. Seasonal case checks"),
        nbf.v4.new_code_cell(
            """combined_text = y2026[TEXT_FIELDS].fillna('').agg(' '.join, axis=1)
patterns = {
    '万圣节': r'万圣|halloween',
    '圣诞节': r'圣诞|christmas',
    '情人节/闺蜜节': r'情人节|valentine|闺蜜节|galentine',
    '木质字母': r'木质字母|木制字母|wooden letter',
    '百叶窗清洁刷': r'百叶窗|blind cleaner',
}
case_rows = []
for label, pattern in patterns.items():
    subset = y2026[combined_text.str.contains(pattern, case=False, regex=True)]
    case_rows.append({
        '方向': label,
        '2026开发记录': len(subset),
        '已采购': int(subset['是否采购'].eq(True).sum()),
        '已上架': int(subset['是否上架'].eq(True).sum()),
        '开发月份': ', '.join(map(str, sorted(subset['开发日期'].dt.month.dropna().unique()))),
    })
display(pd.DataFrame(case_rows))
"""
        ),
        nbf.v4.new_markdown_cell(
            """## Takeaways

1. **2026年新品开发已经高度节日化。** 378条记录中280条标记为节日品；近90天又集中在圣诞、情人节和宗教/文化节庆。方向具备复制效率，但需要控制同主题堆款、视觉同质化和IP暴露。
2. **不能用近90天上架率判断选品恶化。** 90天以上记录的上架率明显更高，说明新记录存在自然成熟期。管理报表应固定使用30/60/90天同龄队列。
3. **流程效率可作为经营前置指标。** 有效记录的开发至上架中位数约22天、75分位约33天；但少量日期和状态矛盾需要先清洗。
4. **表内利润率只能用于开发预估。** 中位数约35%，但未扣真实广告、Coupon、退货、仓储和清货损失，不能替代贡献利润。
5. **万圣节表内记录支持“开发窗口集中在6–7月”，不支持“销售周期缩短”。** 后者必须连接逐日销售、广告、库存和竞品历史。
6. **木质字母和百叶窗清洁刷属于存量经营问题。** 2026开发记录未直接命中，应从销量、广告、退款、库存和页面表现单独分析，不应混入净新品成功率。
"""
        ),
    ]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    client = NotebookClient(nb, timeout=600, kernel_name="python3", allow_errors=False)
    executed = client.execute(cwd=str(args.output.parent))
    nbf.write(executed, args.output)
    print(args.output)


if __name__ == "__main__":
    main()
