from pathlib import Path
import json
import pandas as pd

OUT = Path(r"D:\选品\zaruatu\outputs\competitor_store_research_20260804")
DATA = OUT / "data"

scan = json.loads((DATA / "brand_scan_202607.json").read_text(encoding="utf-8"))
raw = pd.DataFrame(scan["rows"])
raw["first"] = raw["first"].apply(lambda x: x if isinstance(x, dict) else {})
for field in ["title", "price", "rating", "sellerName", "sellerNation", "fulfillment", "asin"]:
    raw[field] = raw["first"].map(lambda x: x.get(field))

top = raw[raw["code"].eq("OK")].sort_values(["total", "brand"], ascending=[False, True]).head(15)
top_rows = top[["brand", "total", "sellerName", "asin", "title", "price", "rating", "fulfillment"]].to_dict("records")

category_rows = pd.read_csv(DATA / "sample_category_mix.csv").to_dict("records")
strategic_rows = pd.read_csv(DATA / "strategic_store_comparison.csv").to_dict("records")
summary = json.loads((DATA / "analysis_summary.json").read_text(encoding="utf-8"))

recommendations = [
    {
        "priority": 1,
        "direction": "Classroom problem-solution bulk kits",
        "reference_stores": "TecUnite, Honoson, Tenceur, Gueevin, Gilprop",
        "example_carriers": "magnetic bulletin borders; place-card/holder sets; classroom organization and privacy kits",
        "why_now": "Light or flat-packable formats, clear institutional buyer, and pack-count value proposition; aligns with the current back-to-school buying window.",
        "do_not_skip": "Keyword demand, shipping volume, paper/ink safety, phrase/artwork IP, and school-season inventory exit plan.",
        "decision": "G1 research priority"
    },
    {
        "priority": 2,
        "direction": "Theme-led party table accessories",
        "reference_stores": "Whaline, AmazingSpark, Motiskyy, Engrowtic",
        "example_carriers": "table-runner rolls; non-food-contact table decor; place cards; themed display accessories",
        "why_now": "A stable carrier can be reused across wedding, patriotic, coastal, western, Christmas and classroom themes, reducing development complexity.",
        "do_not_skip": "Avoid licensed characters and copied artwork; prefer non-food-contact carriers; validate seasonality and leftover reuse.",
        "decision": "G1 research priority"
    },
    {
        "priority": 3,
        "direction": "Year-round B2B small-item bulk packs",
        "reference_stores": "Jetec, Honoson, Marspark, Sayglossy",
        "example_carriers": "badge/lanyard kits; tags; compact organizers; event and office hardware",
        "why_now": "Pack quantity raises selling price while products remain small; business and event use can reduce dependence on one holiday.",
        "do_not_skip": "Commodity price pressure, metal/plastic quality, unit-count complaints, and replenishment economics.",
        "decision": "Monitor then validate"
    },
    {
        "priority": 4,
        "direction": "Faith and micro-community favors",
        "reference_stores": "Bememo",
        "example_carriers": "small encouragement tokens and party-share favors",
        "why_now": "Shows how a narrow cultural or faith theme can expand through pack-count ladders and closely related variants.",
        "do_not_skip": "Design/copyright review, cultural sensitivity, trend durability, and exact-phrase trademark review.",
        "decision": "Watch only; do not copy designs"
    }
]
pd.DataFrame(recommendations).to_csv(DATA / "recommendations.csv", index=False, encoding="utf-8-sig")

artifact_data = {
    "summary": [summary],
    "top_brands": top_rows,
    "category_mix": category_rows,
    "strategic_stores": strategic_rows,
    "recommendations": recommendations,
}
(DATA / "report_datasets.json").write_text(json.dumps(artifact_data, ensure_ascii=False, indent=2), encoding="utf-8")
print(DATA / "report_datasets.json")
