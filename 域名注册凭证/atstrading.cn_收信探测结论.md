# atstrading.cn 收信探测结论（SMTP RCPT 只读探测，未发任何邮件）

探测的 MX：mx1.feishu.cn, mx2.feishu.cn, mx3.feishu.cn

| 候选地址 | 用途 | MX | RCPT 响应 | 判定 | 置信度 |
|---|---|---|---|---|---|
| chenlu@atstrading.cn | 命令行指定 | mx1.feishu.cn | 550 550 verify address failed, User not found chenlu@atstrading.cn | `user_unknown` | 高 |
| chenlu@atstrading.cn | 命令行指定 | mx2.feishu.cn | 550 550 verify address failed, User not found chenlu@atstrading.cn | `user_unknown` | 高 |
| chenlu@atstrading.cn | 命令行指定 | mx3.feishu.cn | 550 550 verify address failed, User not found chenlu@atstrading.cn | `user_unknown` | 高 |
| cooper@atstrading.cn | 命令行指定 | mx1.feishu.cn | 550 550 verify address failed, User not found cooper@atstrading.cn | `user_unknown` | 高 |
| cooper@atstrading.cn | 命令行指定 | mx2.feishu.cn | 550 550 verify address failed, User not found cooper@atstrading.cn | `user_unknown` | 高 |
| cooper@atstrading.cn | 命令行指定 | mx3.feishu.cn | 550 550 verify address failed, User not found cooper@atstrading.cn | `user_unknown` | 高 |
| info@atstrading.cn | 命令行指定 | mx1.feishu.cn | 550 550 verify address failed, User not found info@atstrading.cn | `user_unknown` | 高 |
| info@atstrading.cn | 命令行指定 | mx2.feishu.cn | 550 550 verify address failed, User not found info@atstrading.cn | `user_unknown` | 高 |
| info@atstrading.cn | 命令行指定 | mx3.feishu.cn | 550 550 verify address failed, User not found info@atstrading.cn | `user_unknown` | 高 |
| sales@atstrading.cn | 命令行指定 | mx1.feishu.cn | 550 550 verify address failed, User not found sales@atstrading.cn | `user_unknown` | 高 |
| sales@atstrading.cn | 命令行指定 | mx2.feishu.cn | 550 550 verify address failed, User not found sales@atstrading.cn | `user_unknown` | 高 |
| sales@atstrading.cn | 命令行指定 | mx3.feishu.cn | 550 550 verify address failed, User not found sales@atstrading.cn | `user_unknown` | 高 |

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