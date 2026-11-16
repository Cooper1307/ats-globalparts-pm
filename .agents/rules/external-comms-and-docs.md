---
trigger: model_decision
description: 起草发给建站方、海外买家的邮件与 WhatsApp/微信消息，或修改确认单与对外交付文档时加载
---

# 对外沟通与交付文件规矩

## 起草前与润色顺序
1. 先跑 `python tools/checks/search_shell_memory.py 对外` 查看工作区记录过的有效话术和金额口径。
2. **先去 AI 味**：对外文案统一过一遍 `humanize` 技能，砍掉官腔、三段式排比、空洞升华和常见翻译腔。
3. **再按场景加真实感**：
   - 微信 / WhatsApp / 阿里卖家 App 短消息：叠加 `human-typing` 与 `mobile-bubble-pacing-guard`（温和打招呼开场、短气泡、一条只说一件事）。
   - 正式邮件与较长说明：叠加 `human-texture`（一段一件事、给出明确判断、不写空话承诺）。
4. **单证与数字零容错**：报价、型号、数量、订单号、日期、邮箱、公司名、条款编号严禁出错且不带任何打字毛边；金额整数不带多余零尾（`420` 不写 `420.00`），实小数照留（`98.58`）。

## 对外内容红线
1. **联系方式只留官方**：只留官方邮箱与 WhatsApp `+86 152 8265 1307`，绝不放个人手机号。
2. **禁用绝对化词**：不写 `100% compatible`、`guaranteed`、`zero risk`、`fully tested`。
3. **对建站方不提费用**：不主动问“含不含”“超多少”“加不加钱”。
4. **说人话**：对外和汇报都用日常大白话，不用空洞行业黑话。

## 确认单真源与文件防篡改
- 改对外确认单文案，只改 `tools/docs/make_vendor_scope_docx.py` 里的 `SECTIONS`，再执行 `python -X utf8 tools/docs/make_vendor_scope_docx.py`（生成前先提醒站长关闭 WPS / Word 里正开着的同文件）；不要直接手改 `.docx`。
- 发往外部的交付件按 `file-hardening` 技能优先发只读 PDF、加水印并记 SHA256；发出稿放 `定稿/`，对方回传放 `01_录音与沟通记录/乙方回传_日期/`，比对修订用 `tools/docs/verify_returned_docx.py`。
