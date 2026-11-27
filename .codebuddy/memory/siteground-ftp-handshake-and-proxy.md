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
