# SiteGround FTP 握手顺序 + 本机 HTTPS 走代理

- id: siteground-ftp-handshake-and-proxy
- tags: FTP, 部署, 网络, 排坑, Clash, SiteGround
- 日期: 2026-11-27

## 问题场景
往 SiteGround 传文件（mu-plugin、一次性写库脚本）时，Python 的 `ftplib.FTP_TLS` 反复失败：先报 `EOFError`（握手就被断），偶尔连上又报 `503 PBSZ=0`。同时 git push 报 `TLS connect error: unexpected eof`，而 curl 测 GitHub 却是 200——一度以为 GitHub 挂了。

## 用过的壳
两件事分开处理：

1. **FTP 握手顺序**（SiteGround 的坑）：正确顺序是 `明文 220 → AUTH TLS（收 234）→ PBSZ 0 → PROT P → 登录`。只发 AUTH TLS 会被拒（503 PBSZ=0）；先把 socket 用 TLS 包起来再等欢迎语会报 `WRONG_VERSION_NUMBER`（服务器要先说 220 才对）。
   写法：不用 `FTP_TLS.connect()`，改为手工建连后依次调 `f.welcome = f.getresp()` → `f.ssl_version = ssl.PROTOCOL_TLS_CLIENT; f.auth()` → `f.sendcmd('PBSZ 0')` → `f.prot_p()`。

2. **本机 HTTPS 出口**（Clash TUN 拦截）：本机装 Clash Verge 后 TUN 接管全部流量，直连 `https://atsglobalparts.com` 报 `UNEXPECTED_EOF_WHILE_READING`，`--noproxy` 也一样（因为 TUN 在网卡层接管）。**走代理端口就正常**：Python 用 `ProxyHandler({'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'})`，git 用 `http.proxy`（已全局设为 7897）。FTP 不走 HTTPS，走直连即可。

## 效果证据
2026-11-27：mu-plugin（21427 字节）经直连 FTP 推上去了；一次性写库脚本经 FTP 推完后用代理 HTTPS 触发，线上联系页三卡与全部号码命中；git push 在代理下成功推送两个仓（文档仓 `23cdd05..4ec9261`、源码仓 `eb71764`）。

## 复用条件
适用：本机走 Clash Verge + 往 SiteGround 推文件 + git 推送。不适用：不在本机跑、或已关闭 TUN 的环境（那时代理配置可以去掉）。另一个教训：**push 报"Everything up-to-date"但又报 disconnect**，要用 `git ls-remote origin` 看远端真实 HEAD，别只看本地 `origin/xxx` 引用——上次就是这样误判成推送失败。

## 追加教训（2026-11-28 部署 /assistant/ 翻车）

1. **FTP 批量上传，每个文件前必须显式 `f.cwd(ROOT)` 重置目录**。第一次脚本传完 `assets/` 里的 bundle 后没切回上级，后续所有顶层文件全被塞进 `assets/`，还多出嵌套空目录。批量上传要么每文件重置目录，要么一律用绝对路径 `STOR /full/path/file`。
2. **部署校验不能只比文件大小，必须 md5**。新旧 `index.html` 恰好都是 2139 字节，"大小一致"骗过了我，报了个假的"15/15 通过"，其实新版根本没上线。正确做法：本机文件 md5 与线上下载回来逐字节 md5 比对，全过才算成功。
3. 上线后还要**HTTP 实测**：取 `index.html` 看它引用的 bundle 名是不是新的、再取那个 bundle 确认含新功能特征字符串——光看 FTP 目录不算数（还有 CDN/缓存）。

## 追加教训（2026-11-29 假 IP 卡死 FTP / git）

Clash TUN 把域名解析成假 IP `198.18.x.x`（如 FTP 主机 `gcam1322.siteground.biz` 解析成 `198.18.0.168`），FTP 连上后 `cwd(ROOT)` 直接读超时、读 banner 也是空。用 DNS-over-HTTPS（`https://dns.alidns.com/resolve?name=<host>&type=A`，绕过系统代理）查到真 IP（`35.215.67.227`），socket 直连真 IP 后 FTP 正常上传 15/15。

同样地，git 走 7897 代理推源码仓报 `TLS connect error: unexpected eof`；`git -c http.proxy= push origin master` 直连反而成功（文档仓当时走代理成功，但出口状态会变，两个都试）。

复用：本机 Clash 出问题时，先用 DNS-over-HTTPS 拿真 IP，别信系统 DNS 的 198.18 地址；FTP 用真 IP 建 socket，git 用 `-c http.proxy=` 直连试一次。HTTPS 访问站点走 7897 代理仍偶发 SSL 握手超时，重试即可。

## 追加教训（2026-11-29 一次性写库脚本的 PHP 变量重名坑）

一次性 PHP 写库脚本预检报"25 个 SKU 全不存在"，但单独探针查同一个 SKU 又能读到。原因：`foreach ($PLAN as $row) { $sku = get_var(... $sku ...); }` —— 查询输入和结果都叫 `$sku`，第一轮之后变量被结果（数字 ID）覆盖，下一轮拿错 key。改成 `$needle = $row[0]` 后一次通过。

复用：一次性脚本里**循环变量和查询结果变量绝不能同名**；预检全失败时先单独探针查真值，再怀疑查询本身。复核用公开 Store API `/wp-json/wc/store/v1/products/<id>` 的 `attributes` 字段，25/25 逐件读回才算完成。
