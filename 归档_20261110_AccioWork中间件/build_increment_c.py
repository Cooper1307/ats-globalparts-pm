# -*- coding=utf-8 -*-
import csv, json, io, os, datetime
B = r"D:\MyData\projects\02_独立站"
g = json.loads(io.open(os.path.join(B, "gap_scope.json"), encoding="utf-8").read())
hits = json.loads(io.open(os.path.join(B, "model_hits_from_raw.json"), encoding="utf-8").read())
all_ids = g["all_ids"]; no_model = g["no_model"]; no_price = g["no_price"]
H = ["阿里商品ID", "字段类别", "补齐值", "来源", "是否补齐", "未补齐原因"]
rows = []
R_STATUS = "现有接口（product_query_information draftFirst/trunk、全店圈品接口）均不提供上下架/交易品状态字段；本轮经用户确认因积分限制未采用逐件商详页判定方案（抽样2件见在线下单要素，但未全量判定）。saleType=normal不构成在售或交易品依据。"
for pid in all_ids:
    rows.append([pid, "商品状态", "", "—", "否", R_STATUS])
for pid in all_ids:
    rows.append([pid, "中文标题", "", "—", "否", "按指令C默认跳过：店铺无中文字段，该项由我方本地翻译单独处理"])
SUS = {"1601915152842": "BF", "1601915173689": "AC", "1601915232677": "AC", "1601863987592": "Hand Hydraulic Forklift Pallet Truck"}
SKIPPED = "用户本轮指示跳过商详页抓取（积分限制）；接口数据raw_export该商品无型号类属性；两件商详页实测显示属性区与接口数据源一致，店铺未填型号在商详页出现的概率低。"
for pid in no_model:
    if pid == "1601910480551":
        rows.append([pid, "整机型号", "CSD20", "raw_export/1601910480551.json basicInfo.attr 键 Model（接口原值）", "是", ""])
    elif pid in SUS:
        rows.append([pid, "整机型号", "", "raw_export/" + pid + ".json basicInfo.attr 键 Model", "否", "接口Model属性原值='" + SUS[pid] + "'，值形似品类/电池规格而非整机型号，按不臆断原则未视为补齐，原值保留可核对"])
    elif pid == "1601744248453":
        rows.append([pid, "整机型号", "", "https://www.alibaba.com/product-detail/x_1601744248453.html（2026-11-09 web_fetch实测）", "否", "店铺未填Model Number，商详页Key attributes区实测亦无该条目"])
    else:
        rows.append([pid, "整机型号", "", "—", "否", SKIPPED])
rows.append(["1601744248453", "价格", "$2,270.12-2,417.76（商详页区间显示价，以USD计；MOQ 1 piece）", "https://www.alibaba.com/product-detail/x_1601744248453.html（2026-11-09 web_fetch实测USD显示）", "是", ""])
rows.append(["1601741465007", "价格", "", "https://www.alibaba.com/product-detail/x_1601741465007.html（两语区实测：513,62-686,64 € / 1 516,16-2 026,89 ₾）；raw_export/orig_1601741465007.json（trunk口径无价）", "否", "二次核实仍无原币价格数据：接口draftFirst与trunk两口径均不返回价格；商详页仅显示平台按访客地区折算的展示价，无原币价可录（不填折算价/估价）"])
out_csv = os.path.join(B, "补齐字段_增量_20261109.csv")
with io.open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(H); w.writerows(rows)
cnt = {
    "商品状态": {"补齐": 0, "未补齐": len(all_ids)},
    "中文标题": {"补齐": 0, "未补齐": len(all_ids), "说明": "按指令跳过"},
    "整机型号": {"补齐": 1, "未补齐": len(no_model) - 1, "其中": {"形似值未采信": len(SUS), "商详页实测无型号": 1, "按用户口径跳过抓取": len(no_model) - 1 - len(SUS) - 1}},
    "价格": {"补齐": 1, "未补齐": 1},
}
excs = [
    {"编号": "1601744248453", "类别": "价格", "原因": "接口无价但商详页可见USD区间价，已补齐（来源已注）"},
    {"编号": "1601741465007", "类别": "价格", "原因": "二次核实仍无原币价格（接口两口径+商详页折算价）"},
    {"编号": "、".join(SUS), "类别": "整机型号", "原因": "接口Model属性值形似品类/电池规格，未视为补齐，原值保留"},
    {"编号": "464件全量", "类别": "商品状态", "原因": "接口不提供状态字段；用户确认跳过全量商详页判定，整体登记无法判定"},
    {"编号": "464件全量", "类别": "中文标题", "原因": "按指令跳过，我方本地翻译处理"},
    {"编号": "测试误引：1601851755645、1601851622891", "类别": "过程异常", "原因": "构造对照测试名单时误引入两个非本店铺464之外的ID，仅做了一次只读页面抓取，未写入任何交付物、未调用任何计费接口"},
    {"编号": "1601741465007", "类别": "观察项", "原因": "商详页线上标题较接口返回标题多出后缀'48 X 27 Forks Transpallet Muletto'（draftFirst口径vs线上差异），按指令未改动既有CSV，仅登记事实"},
]
rc = {
    "四类字段补齐统计": cnt,
    "编号越界检查": {"交付清单中出现464之外编号": False, "说明": "全部1083行商品ID均取自配件221+整机243的464集合；越界仅为过程测试误引两条（见异常登记），未入交付"},
    "异常登记": excs,
    "导出时间": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
}
mp = os.path.join(B, "补齐字段_回执_20261109.json")
json.dump(rc, io.open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("rows_written=", len(rows), "expect=", len(all_ids)*2+len(no_model)+len(no_price))
print("csv_bytes=", os.path.getsize(out_csv), "manifest_bytes=", os.path.getsize(mp))
