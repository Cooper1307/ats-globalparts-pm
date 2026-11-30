# 发件显示名改为 ATS INTERNATIONAL TRADING（2026-11-30，已上线）

> 站长 11-30 指示："把发件显示名先改成 ATS INTERNATIONAL TRADING"。此项不需要 SMTP 凭证，可单独做。

## 改了什么

| 项 | 改前 | 改后 |
|---|---|---|
| `from_name` | `My WordPress` | `ATS INTERNATIONAL TRADING` |
| `from_name_force` | `0`（主题可覆盖） | `1`（强制生效） |
| `from_email` | `maxtan@atstrading.cn` | 不变 |
| `mailer` | `mail` | **不变**——SMTP 还没配，发信方式仍是 PHP 原生 mail |

`from_name_force` 一并改成 1，否则主题或插件可能把显示名改回默认值。

## 验证

- 线上：一次性脚本返回 `{"old":"My WordPress","new":"ATS INTERNATIONAL TRADING","force":true,"ok":true,"self_deleted":true}`；随后用**独立只读探针**复核线上值 = `ATS INTERNATIONAL TRADING` / `force=true` / `from_email=maxtan@atstrading.cn` / `mailer=mail`
- 本机：option 值与线上逐字一致
- 两个一次性脚本用完均自删（再次访问 404）

## 回滚

- 线上备份表 `wjp_options_bak_smtp_name_20261130`（原 option 值）
- 本机备份表同名 `wjp_bak_mail_option_20261130`

## 还没解决的

**发信方式仍是 `mail`**——这只是改显示名，收件可靠性问题没解决。失败记录此前三周从 1→4→8 递增。要真正修好仍需站长提供 SMTP 主机/端口/授权码。

来源：一次性脚本输出、独立探针回读、本机与线上 option 对比。置信度：高。
