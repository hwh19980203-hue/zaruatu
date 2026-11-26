"""同口径赛狐年度导出 → 木质字母历史利润诊断；不修改输入，不连接店铺。"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

KEY = ["店铺", "站点", "ASIN", "SKU"]
CORE = ["净销售额", "毛利润", "销量"]
EXTRA = ["广告花费", "退货量"]
PATTERN = r"字母|数字|wooden letters?|wood letters?|wooden numbers?|wood numbers?"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def window(path):
    match = re.search(r"(?<!\d)(\d{8})-(\d{8})(?!\d)", Path(path).name)
    if not match:
        raise ValueError("文件名须含统计起止日 YYYYMMDD-YYYYMMDD，不从下载日猜测统计期")
    start, end = (datetime.strptime(x, "%Y%m%d").date() for x in match.groups())
    if start > end:
        raise ValueError("统计期起止日颠倒")
    return start, end


def check_windows(base, current):
    a, b = window(base), window(current)
    if a[0].year != a[1].year or b[0].year != b[1].year:
        raise ValueError("每份报表须在一个日历年内；不自动拆分累计报表")
    if b[0].year <= a[0].year or (a[0].month, a[0].day, a[1].month, a[1].day) != (b[0].month, b[0].day, b[1].month, b[1].day):
        raise ValueError("只接受按年份递增的同月日起止窗口，不将全年与年中累计直接比较")
    return a, b


def load(path):
    df = pd.read_excel(path)
    required = KEY + ["品名", "标题", "币种"] + CORE + EXTRA
    absent = set(required) - set(df.columns)
    if absent:
        raise ValueError("缺少字段：" + ",".join(sorted(absent)))
    for field in KEY + ["品名", "标题", "币种"]:
        df[field] = df[field].fillna("").astype(str).str.strip()
    if df.duplicated(KEY).any():
        raise ValueError("出现重复经营键，停止合并，避免金额翻倍")
    us = df[df["站点"].eq("美国") & df["币种"].eq("USD")].copy()
    if us.empty:
        raise ValueError("没有美国单站 USD 记录")
    us["属于木质字母"] = (us["品名"] + " " + us["标题"]).str.contains(PATTERN, case=False, regex=True)
    for field in CORE + EXTRA:
        raw = us[field]
        us[field] = pd.to_numeric(raw, errors="coerce")
        if (raw.notna() & us[field].isna()).any() or np.isinf(us[field]).any():
            raise ValueError(f"{field} 含无效数字")
    if us.loc[us["属于木质字母"], CORE].isna().any().any():
        raise ValueError("木质字母核心金额/销量存在空值，不能自动作零")
    return us, {"源行数": len(df), "美国USD行数": len(us), "木质字母行数": int(us["属于木质字母"].sum()),
                "木质字母空SKU行数": int((us["属于木质字母"] & us["SKU"].eq("")).sum())}


def bridge(base, current):
    columns = KEY + ["品名", "标题", "属于木质字母"] + CORE + EXTRA
    joined = base[columns].merge(current[columns], on=KEY, how="outer", suffixes=("_基期", "_对比期"), indicator=True, validate="one_to_one")
    left = joined["属于木质字母_基期"].eq(True)
    right = joined["属于木质字母_对比期"].eq(True)
    d = joined[left | right].copy()
    if d.empty:
        raise ValueError("两期美国 USD 数据均未识别出木质字母/数字")
    left, right = left.loc[d.index], right.loc[d.index]
    # Only absent/out-of-family observations are zero. Missing source values stay missing.
    for metric in CORE + EXTRA:
        d.loc[~left, metric + "_基期"] = 0
        d.loc[~right, metric + "_对比期"] = 0
    d["记录分组"] = np.select([left & right, ~left & right], ["两期共同木质字母", "仅对比期归入木质字母"], default="仅基期归入木质字母")
    d["品名"] = d["品名_对比期"].where(d["品名_对比期"].notna() & d["品名_对比期"].ne(""), d["品名_基期"])
    d["净销售额变化"] = d["净销售额_对比期"] - d["净销售额_基期"]
    d["毛利润变化"] = d["毛利润_对比期"] - d["毛利润_基期"]
    d["广告花费变化"] = d["广告花费_对比期"] - d["广告花费_基期"]
    for suffix in ("基期", "对比期"):
        d["毛利润净销售额比_" + suffix] = d["毛利润_" + suffix] / d["净销售额_" + suffix].where(d["净销售额_" + suffix] > 0)
        d["广告花费净销售额比_" + suffix] = d["广告花费_" + suffix] / d["净销售额_" + suffix].where(d["净销售额_" + suffix] > 0)
        d["期间退货量销量比_" + suffix] = d["退货量_" + suffix] / d["销量_" + suffix].where(d["销量_" + suffix] > 0)
    decomposable = d["记录分组"].eq("两期共同木质字母") & d["销量_基期"].gt(0) & d["销量_对比期"].gt(0)
    for field in ("销量规模项", "单件净收入项", "单件差额项", "新增退出及零销量项"):
        d[field] = 0.0
    s = d.loc[decomposable]
    q0, q1 = s["销量_基期"], s["销量_对比期"]
    p0, p1 = s["净销售额_基期"] / q0, s["净销售额_对比期"] / q1
    c0, c1 = (s["净销售额_基期"] - s["毛利润_基期"]) / q0, (s["净销售额_对比期"] - s["毛利润_对比期"]) / q1
    d.loc[decomposable, "销量规模项"] = (q1-q0) * ((p0-c0)+(p1-c1)) / 2
    d.loc[decomposable, "单件净收入项"] = (p1-p0) * (q0+q1) / 2
    d.loc[decomposable, "单件差额项"] = -(c1-c0) * (q0+q1) / 2
    d.loc[~decomposable, "新增退出及零销量项"] = d.loc[~decomposable, "毛利润变化"]
    effects = ["销量规模项", "单件净收入项", "单件差额项", "新增退出及零销量项"]
    d["分解残差"] = d[effects].sum(axis=1) - d["毛利润变化"]
    if d["分解残差"].abs().max() > 1e-7:
        raise ValueError("利润分解未闭合")
    d["历史复盘优先级"] = np.select(
        [d["SKU"].eq(""), d["毛利润_对比期"].lt(0), d["毛利润变化"].lt(0) & d["净销售额变化"].gt(0), d["毛利润变化"].lt(0)],
        ["先核对经营键", "P1 复盘历史亏损", "P1 增收降利复盘", "P2 利润下滑复盘"], default="观察盈利改善")
    return d


def run(baseline, current, output, latest=None):
    windows = check_windows(baseline, current)
    if output.exists():
        raise FileExistsError("输出目录已存在，请换一个目录，保护以前的研究和人工补充")
    hashes = {str(p.resolve()): sha(p) for p in (baseline, current, *([latest] if latest else []))}
    base, qa = load(baseline)
    now, qb = load(current)
    d = bridge(base, now)
    effects = ["销量规模项", "单件净收入项", "单件差额项", "新增退出及零销量项"]
    grouped = d.groupby("记录分组", as_index=False).agg(记录数=("ASIN", "size"), 净销售额基期=("净销售额_基期", "sum"), 净销售额对比期=("净销售额_对比期", "sum"), 毛利润基期=("毛利润_基期", "sum"), 毛利润对比期=("毛利润_对比期", "sum"), 毛利润变化=("毛利润变化", "sum"))
    stores = d.groupby("店铺", as_index=False)[["净销售额_基期", "净销售额_对比期", "毛利润_基期", "毛利润_对比期", "毛利润变化"] + effects].sum().sort_values("毛利润变化")
    losses = d[d["毛利润变化"] < 0].sort_values("毛利润变化").copy()
    loss_pool = -losses["毛利润变化"].sum()
    losses["全部下滑金额占比"] = -losses["毛利润变化"] / loss_pool if loss_pool else 0
    toploss = losses.head(20)
    matched = d[d["记录分组"].eq("两期共同木质字母")]
    products = matched.groupby(["店铺", "品名"], dropna=False, as_index=False)[["净销售额_基期", "净销售额_对比期", "毛利润_基期", "毛利润_对比期", "毛利润变化", "广告花费变化"]].sum().sort_values("毛利润变化")
    summary = {
        "统计期": [[x.isoformat() for x in pair] for pair in windows], "范围": "美国单站，USD，品名/标题规则识别的木质字母及数字",
        "口径": "源表毛利润，未推定费用范围；未再次扣广告；分解为代数恒等式，不是因果结论",
        "基期净销售额": float(d["净销售额_基期"].sum()), "对比期净销售额": float(d["净销售额_对比期"].sum()),
        "基期毛利润": float(d["毛利润_基期"].sum()), "对比期毛利润": float(d["毛利润_对比期"].sum()),
        "利润分解": {c: float(d[c].sum()) for c in effects}, "共同记录利润分解": {c: float(d.loc[d["记录分组"].eq("两期共同木质字母"), c].sum()) for c in effects},
        "最大逐行闭合误差": float(d["分解残差"].abs().max()), "全部下滑金额": float(loss_pool),
        "前20记录下滑金额占全部下滑": float(toploss["全部下滑金额占比"].sum()),
        "经营键数": len(d), "销量正值可分解记录数": int((d["记录分组"].eq("两期共同木质字母") & d["销量_基期"].gt(0) & d["销量_对比期"].gt(0)).sum()),
        "共同记录数": len(matched), "共同记录利润下滑数": int(matched["毛利润变化"].lt(0).sum()),
        "共同记录增收降利数": int((matched["毛利润变化"].lt(0) & matched["净销售额变化"].gt(0)).sum()),
        "全族辅助指标": {c: float(d[c].sum()) for c in [m+"_"+s for s in ("基期", "对比期") for m in EXTRA+["销量"]]},
        "共同记录辅助指标": {c: float(matched[c].sum()) for c in [m+"_"+s for s in ("基期", "对比期") for m in EXTRA+["销量", "净销售额", "毛利润"]]},
        "辅助字段空值格数": int(d[[m+"_"+s for s in ("基期", "对比期") for m in EXTRA]].isna().sum().sum()),
        "名称归类变化记录数": int((d["_merge"].eq("both") & d["记录分组"].ne("两期共同木质字母")).sum()),
        "基期质量": qa, "对比期质量": qb,
        "核查": {"源文件SHA256": hashes, "输入未改动": all(sha(Path(p)) == h for p,h in hashes.items()), "运行时间UTC": datetime.now(timezone.utc).isoformat()},
    }
    recent_check = None
    if latest is not None:
        recent_window = window(latest)
        if recent_window[0] <= windows[1][1]:
            raise ValueError("较新快照必须在对比期结束之后开始，不重叠累计期")
        recent, recent_quality = load(latest)
        recent = recent[KEY+CORE+EXTRA].rename(columns={c: c+"_较新快照" for c in CORE+EXTRA})
        recent_check = toploss[KEY+["品名", "毛利润变化"]].merge(recent, on=KEY, how="left", indicator="快照关联", validate="one_to_one")
        recent_check["快照统计起止"] = "至".join(x.isoformat() for x in recent_window)
        recent_check["核查分类"] = np.select(
            [recent_check["快照关联"].eq("left_only"), recent_check["毛利润_较新快照"].isna(), recent_check["毛利润_较新快照"].lt(0)],
            ["较新快照无同经营键，待确认在售状态", "较新快照毛利润缺失，待确认", "较新快照负毛利润，优先核查"], default="较新快照利润非负，先核对是否已修复")
        summary["较新快照"] = {"统计期": [x.isoformat() for x in recent_window], "质量": recent_quality,
                               "前20核查分类": recent_check["核查分类"].value_counts().to_dict()}
    summary["核查"]["输入未改动"] = all(sha(Path(p)) == h for p,h in hashes.items())
    if not summary["核查"]["输入未改动"]:
        raise ValueError("分析期间输入发生变化，请重新运行")
    output.mkdir(parents=True)
    exportcols = KEY + ["品名", "记录分组", "历史复盘优先级"] + [m+"_"+s for s in ("基期", "对比期") for m in CORE+EXTRA+["毛利润净销售额比", "广告花费净销售额比", "期间退货量销量比"]] + ["净销售额变化", "毛利润变化", "广告花费变化"] + effects + ["分解残差"]
    for frame, name in ((d[exportcols].sort_values("毛利润变化"), "SKU历史利润分解.csv"), (stores, "店铺利润变化.csv"), (grouped, "共同新增退出分解.csv"), (products, "共同记录产品组变化.csv"), (toploss[exportcols+["全部下滑金额占比"]], "优先复盘20条.csv")):
        frame.to_csv(output / name, index=False, encoding="utf-8-sig")
    if recent_check is not None:
        recent_check.to_csv(output / "历史前20与较新快照核对.csv", index=False, encoding="utf-8-sig")
    (output / "核查与摘要.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    return summary, grouped, stores, toploss


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--current", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--latest", type=Path, help="可选的较新快照，仅作状态核对，不与全年直接同比")
    args = parser.parse_args()
    summary, _, _, _ = run(args.baseline, args.current, args.output, args.latest)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
