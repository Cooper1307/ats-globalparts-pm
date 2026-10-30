# atstrading.cn 收信探测结论（SMTP RCPT 只读探测，未发任何邮件）

探测的 MX：mx1.feishu.cn, mx2.feishu.cn, mx3.feishu.cn

| 候选地址 | 用途 | MX | RCPT 响应 | 判定 | 置信度 |
|---|---|---|---|---|---|
| admin@atstrading.cn | 主判定：用户反馈的退信地址 | mx1.feishu.cn | 550 550 verify address failed, User not found admin@atstrading.cn | `user_unknown` | 高 |
| admin@atstrading.cn | 主判定：用户反馈的退信地址 | mx2.feishu.cn | 550 550 verify address failed, User not found admin@atstrading.cn | `user_unknown` | 高 |
| admin@atstrading.cn | 主判定：用户反馈的退信地址 | mx3.feishu.cn | 550 550 verify address failed, User not found admin@atstrading.cn | `user_unknown` | 高 |
| maxtan@atstrading.cn | 对照：阿里云注册系统留的邮箱（用户称已处理好） | mx1.feishu.cn | 250 250 2.1.5 Ok | `accepted` | 高 |
| maxtan@atstrading.cn | 对照：阿里云注册系统留的邮箱（用户称已处理好） | mx2.feishu.cn | 250 250 2.1.5 Ok | `accepted` | 高 |
| maxtan@atstrading.cn | 对照：阿里云注册系统留的邮箱（用户称已处理好） | mx3.feishu.cn | 250 250 2.1.5 Ok | `accepted` | 高 |
| max.tan@atstrading.cn | 核实用例：拟作 WordPress 管理员登录邮箱（带点写法，2026-10-30 实测不存在） | mx1.feishu.cn | 550 550 verify address failed, User not found max.tan@atstrading.cn | `user_unknown` | 高 |
| max.tan@atstrading.cn | 核实用例：拟作 WordPress 管理员登录邮箱（带点写法，2026-10-30 实测不存在） | mx2.feishu.cn | 550 550 verify address failed, User not found max.tan@atstrading.cn | `user_unknown` | 高 |
| max.tan@atstrading.cn | 核实用例：拟作 WordPress 管理员登录邮箱（带点写法，2026-10-30 实测不存在） | mx3.feishu.cn | 550 550 verify address failed, User not found max.tan@atstrading.cn | `user_unknown` | 高 |
| domain@atstrading.cn | 拟建公司角色别名：探测是否已被占用（撞名风险） | mx1.feishu.cn | 550 550 verify address failed, User not found domain@atstrading.cn | `user_unknown` | 高 |
| domain@atstrading.cn | 拟建公司角色别名：探测是否已被占用（撞名风险） | mx2.feishu.cn | 550 550 verify address failed, User not found domain@atstrading.cn | `user_unknown` | 高 |
| domain@atstrading.cn | 拟建公司角色别名：探测是否已被占用（撞名风险） | mx3.feishu.cn | 550 550 verify address failed, User not found domain@atstrading.cn | `user_unknown` | 高 |
| postmaster@atstrading.cn | RFC 2142 必设地址：租户级收信健全性对照 | mx1.feishu.cn | 550 550 verify address failed, User not found postmaster@atstrading.cn | `user_unknown` | 高 |
| postmaster@atstrading.cn | RFC 2142 必设地址：租户级收信健全性对照 | mx2.feishu.cn | 550 550 verify address failed, User not found postmaster@atstrading.cn | `user_unknown` | 高 |
| postmaster@atstrading.cn | RFC 2142 必设地址：租户级收信健全性对照 | mx3.feishu.cn | 550 550 verify address failed, User not found postmaster@atstrading.cn | `user_unknown` | 高 |
| abuse@atstrading.cn | RFC 2142 必设地址：租户级收信健全性对照 | mx1.feishu.cn | 550 550 verify address failed, User not found abuse@atstrading.cn | `user_unknown` | 高 |
| abuse@atstrading.cn | RFC 2142 必设地址：租户级收信健全性对照 | mx2.feishu.cn | 550 550 verify address failed, User not found abuse@atstrading.cn | `user_unknown` | 高 |
| abuse@atstrading.cn | RFC 2142 必设地址：租户级收信健全性对照 | mx3.feishu.cn | 550 550 verify address failed, User not found abuse@atstrading.cn | `user_unknown` | 高 |

## 判读表

| 判定 | 含义 | 处置 |
|---|---|---|
| `accepted` | 收信正常，地址存在且允许接收 | 见执行单第十三节决策树 |
| `user_unknown` | 该邮箱在租户里不存在（飞书无此用户 / 未开通该邮箱） | 见执行单第十三节决策树 |
| `policy_rejected` | 策略拒收（可能按来源 IP 或认证策略） | 见执行单第十三节决策树 |
| `temp_error` | 临时不可用 / 频控，不可据此定性 | 见执行单第十三节决策树 |
| `ambiguous` | 响应歧义，需以真实测试信为终局判据 | 见执行单第十三节决策树 |
| `connect_failed` | 连接未建立（25 端口被拦或网络不可达），**不能据此判断邮箱状态** | 见执行单第十三节决策树 |

> 纪律：本表只回答「RCPT 是否被接受」。任何非 250 且非明确 550 5.1.1 的结果都标 [待核]，终局判据是「真发一封测试信看是否到达」。