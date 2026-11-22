# AI Studio 外部审校包（2026-11-22）

> 用途：粘贴到 AI Studio 普通对话（Gemini），请外部强模型审校代码正确性与分类判定。
> 每个 .txt 文件头部已标注原文件语言与用途，Gemini 无需文件扩展名即可理解。

## 文件清单

- `ats-inquiry-button-php.txt`（PHP (WordPress mu-plugin)，16065 字符）← 原文件 `ats-inquiry-button.php`
- `categoryGovernance-js.txt`（JavaScript ES Module (分类治理规则引擎)，19789 字符）← 原文件 `categoryGovernance.js`
- `productCleaner-js.txt`（JavaScript ES Module (商品标题清洗规则)，11598 字符）← 原文件 `productCleaner.js`
- `specLookup-js.txt`（JavaScript ES Module (尺寸/电压规格匹配)，13408 字符）← 原文件 `specLookup.js`

## 建议的审校提问（复制到 AI Studio 对话）

1. 这份 PHP mu-plugin 挂了多个 WordPress filter/action，有没有钩子执行顺序冲突或输出缓冲嵌套问题？
2. 分类治理规则的判定顺序是否会产生误杀（比如"液压制动总泵"归手柄是否合理）？
3. 标题清洗的正则有没有过度清洗（把产品型号或关键参数洗掉了）？
4. 规格匹配的加权评分（尺寸95分/电压/代码160分）权重是否合理？
5. 有没有明显的安全漏洞（XSS/SQL注入/路径穿越）？