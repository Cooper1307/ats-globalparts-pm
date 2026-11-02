# 交接 Prompt · 给新工作区/新会话的 AI

> 用法：整段复制给新工作区的 CodeBuddy。它读完后先自查环境，再动手。
> 维护：本文件与 `tools/README.md` 同步；改工具时两边都改。

---

````text
# 背景
我在本地处理对外交付文件（合同附件、报价单、验收单、确认单）。发出去以后常出现三种失控：
  ① 对方改了内容，回头说"你当时就是这么写的"；
  ② 对方把我方方案换个名字当成自己的成果（拿去投标、报给别的客户）；
  ③ 文件被反复转发，来源说不清。
我需要一套**本地、可复用、覆盖多种格式**的加固流程，不是只处理 docx。
已有脚本可复用，不要从零重写。

# 先分清"保护"的四层（别把软锁当安全）
1. 防打开（真加密 AES）：没口令打不开。这是唯一密码学意义上有效的。
2. 防修改（编辑限制）：靠软件自觉遵守，属**软锁**，WPS 等可能直接无视。
3. 防冒用（水印 + 元数据 + 指纹）：即使被截图、转存，页面上仍印着来源。
   这层才是解决"被当嫁衣"的关键——**软锁挡不住截图**。
4. 防扩散（只发不可编辑的成品）：对外优先发 PDF。

结论：**把可编辑源文件发给外部，本身就在送嫁衣。**
优先级永远是「少发源文件 > 加水印 > 真加密 > 编辑限制」。

# 现有工具（源工作区 d:\MyData\projects\02_独立站\tools\）
  docx_harden.py          ← 已实现：docx 保护 + 元数据 + SHA256（仅标准库，可单文件复制）
  verify_returned_docx.py ← 已实现：核验回传件有没有抹掉我方修订（仅标准库）
  README.md               ← 两种保护模式对照与用法
待你补：xlsx / pptx / pdf / 图片 的同类加固，以及统一入口。

# 第一步：先自查（别急着动手）
1. 跑 `python -X utf8 tools\docx_harden.py <任意docx> --show` 确认能跑；
2. 读 docx_harden.py 头部「本项目默认口径」区，把 AUTHOR / COMPANY / CONFIDENTIAL /
   DEFAULT_TITLE / DEFAULT_SUBJECT / DEFAULT_CATEGORY 改成当前工作区的公司信息；
3. 确认 PWD_FILE 指向当前工作区被 .gitignore 排除的本地口令文件；
4. 查本机有没有这些库（按需装；装不了走降级）：
   msoffcrypto-tool（Office 打开密码）/ pypdf 或 pikepdf（PDF）/ openpyxl（xlsx）/ Pillow（图片）。

# 按格式给方案（照表做，别自己发明）
| 格式 | 防打开 | 防修改 | 防冒用 | 推荐做法 |
|---|---|---|---|---|
| .docx | msoffcrypto AES | documentProtection（readOnly/trackedChanges/comments） | 页眉水印 + core.xml + SHA256 | 对外发 readonly 或转 PDF |
| .xlsx | msoffcrypto AES | workbookProtection(lockStructure) + 每 sheet 的 sheetProtection | 页眉水印 + core.xml + SHA256 | 锁结构，只留可填单元格 |
| .pptx | msoffcrypto AES | 无原生编辑限制，只能"标记为最终"（弱） | 母版水印 + core.xml + SHA256 | **一律转 PDF 再发** |
| .pdf | pypdf 打开密码 | 权限密码（禁改/禁复制/禁打印） | 每页水印 + 属性 + SHA256 | 对外主力格式 |
| 图片 | 无 | 无 | 可见水印 + EXIF/PNG 版权 + SHA256 | 只发压缩后的带水印版 |
| .md/.txt/.csv | 无 | 无 | 无 | **先转 PDF**，不要直接发 |

必知事实，别搞错：
- Office 编辑限制只是 OOXML 里的一个元素，**只约束遵守它的软件**；WPS 对
  `w:edit="trackedChanges"` 直接无视（已实测），`readOnly` 一般认。
- PDF 的"权限密码"在多数阅读器和在线工具面前形同虚设，**只有打开密码算真加密**。
- 软锁挡不住截图，所以水印 + 元数据 + 指纹不能省。

# 统一入口设计（建议）
写 `tools\file_harden.py`，按扩展名分发，参数保持一致：
  python -X utf8 tools\file_harden.py 文件 [--out 输出] [--mode readonly|tracked|pdf]
      [--open-password X] [--owner-password Y] [--watermark "内部文件 禁止外传"]
公用部分：① 统一读口令（--password → 环境变量 → 本地口令 md）；② 统一写元数据；
③ 统一打印 SHA256；④ 统一回读断言，失败非零退出、不产半成品。

# 核心规则（必须遵守）
1. **口令绝不写进入库文件**。取值顺序：--password → DOCX_PROTECT_PWD（或统一改名）→ 本地口令 md。
2. **只改 zip 内指定部件（docProps / settings / 对应 XML），不重写正文**。
   禁止用 python-docx / openpyxl 打开再 save 做"加密"——会重写整份 XML，破坏修订痕迹。
3. 两种 Office 保护模式别混：tracked（Word 认、WPS 多不认）/ readonly（都认，只能批注）。
4. **对外文件不得出现个人手机号、身份证号、银行账号**；只留官方邮箱 + 官方 WhatsApp + 公司英文地址。
5. 生成后**回读断言**：修订痕迹数量未减、元数据已写、保护已生效。
6. 每次打印并记录 **SHA256**——它是"我方发出的到底是哪一份"的唯一凭据。

# 踩过的坑（别重犯）
1. **U+3000 全角空格**：Word 缺字形显示成「□」。中文分隔一律用「；」「、」「｜」「·」。
2. 文件被 Word/WPS 打开时无法覆盖 → 捕获 PermissionError 提示"关闭后重跑"，
   不要自动改名绕过（会产生两个版本）。
3. 不设 `w:revisionView w:markup="1"`，对方打开可能显示「无标记」，看不到红字。
4. 段落标记也要标为插入（pPr/rPr 里加 w:ins），否则整段被删时痕迹对不上。
5. 元数据写两处：docProps/core.xml（标题/作者/类别/关键词/备注）+ docProps/app.xml（Company）。
6. 一旦加了打开密码，python 读文件前必须先解密——顺序不能反。

# 我要你做的
先跑一次 --show 熟悉现有工具，然后告诉我：
① 脚本在本工作区能否直接运行；
② 需要我提供哪些信息（口令、公司中英文名、地址、水印文案）；
③ 你打算新增哪几个 handler、要不要装第三方库、装不了时的降级方案；
④ 统一入口的命令行长什么样。
````

---

## 三点设计说明（给维护者看，不要复制进 prompt）

1. **把"防冒用"单独列为一层**，是因为用户真实痛点是"被当嫁衣"，而这层做不到靠加密解决——
   对方截图照样能用，只有水印 + 元数据能留证。
2. **按格式列表格而非给一个万能命令**，是因为各格式能力差异极大：pptx 根本没有编辑限制，
   纯文本压根无法保护。给个"一键保护所有文件"的工具反而是骗人。
3. **明确写了"装不了库就走降级"**，因为目标工作区可能没有 pip 权限。
   降级路径：Office 转 PDF → PDF 只加权限密码（弱）→ 最后只剩水印 + SHA256。
