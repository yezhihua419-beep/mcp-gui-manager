# SPEC — 20261230-ui-0.1.6

- 状态：done
- 日期：2026-12-30
- 关联：用户原话「界面优化方面呢」→ 界面走查报告 `audits/2026-12-30-ui-walkthrough.md`（1 P0 + 5 P1 + 5 P2）→ 用户回复「全搞」（确认全部 W-001～W-011 纳入 0.1.6 修复）
- profile：无（Python 桌面，customtkinter + PyInstaller；无对应 profile，用通用规则）

## 1. 背景与证据

MCP-GUI-Manager 0.1.5 完成稳定性/数据安全修补后，用户追问「界面优化方面呢」。2026-12-30 按 `walkthrough-audit` 与 `UI-QUALITY-CHECKLIST.md` 完成只读界面走查（隔离数据目录启动真实主窗口离屏渲染测量 150% DPI、960×660 / 1160×780 / 1440×960、中英文；实际写盘模拟；主题 token WCAG 对比度计算；源码走读），报告见 `audits/2026-12-30-ui-walkthrough.md`，关键证据：

- W-001（P0）：远程 URL 型 MCP 服务（`url`/`headers`/`cwd`）在编辑表单无输入项，编辑保存后写盘丢字段且误报「启动命令为空」；隔离写盘实测条目变为 `{"command":"","transport":"sse","disabled":true}`。
- W-002（P1）：`minsize(960,660)` 与内容不匹配；实测 960×660 时操作栏需 824 逻辑 px/可用 645，「回滚」「修复 JSON」不可见；1160×780 时批量栏需 950/可用 845，「重启 Cursor」被裁切；英文更严重。
- W-003（P1）：编辑表单内容约 974 逻辑 px 高，可视区仅 314（1160×780）/396（1440×960），「启用」开关与环境变量在折叠下方；日志区固定占高。
- W-004（P1）：勾选与批量操作脱节，无已勾选数量/全选/清空，批量按钮常亮，行选中≠勾选易误解。
- W-005（P1）：保存/删除/导入/导出/测试完成等成功路径模态弹窗过多；另发现 `_write_servers(ask_note=True)` 每次保存都弹原生 `simpledialog` 索要备份备注，进一步加重打断。
- W-006（P1）：`INK_TERTIARY` 在 6 套主题对比度 2.55–3.81（<4.5）；主按钮文字 Supabase 3.23 / Cursor 3.52 / Claude 3.14；浅色 SUCCESS/DIRTY/ERR 多处 <4.5；caption 11px 低于 `DESIGN.md` 12px。
- W-007～W-011（P2）：首次向导候选无选中态/步骤 2 不热刷新；回滚/切换/模板弹窗一致性与状态不足；transport 自由文本且暴露内部字段名、命令预检误报、英文批量文案歧义；测试中只禁用单一入口且无进度；模板添加即写盘且预览被模态挡住。
- 场景扩展依据（如适用）：不适用（属于 0.1.x UI/UX 体验修补，不新增产品方向、不扩端）。

## 2. 前置调研与集体讨论（新增功能/中改必填）

> 本轮为 0.1.x 界面/体验修补（非新功能），仍按 P 节做同类工具调研与集合讨论；来源仅核实到检索页摘要，未安装实测。

### 2.1 同类项目调研

| 名称 / 类型 | 来源链接或可核查来源 | 检索日期 / 版本 | 功能做法 | 操作体验做法 | 可借鉴 / 不采用及原因 |
|---|---|---|---|---|---|
| mcp-config-manager（CLI + Web UI，npm） | https://www.npmjs.com/package/mcp-config-manager | 2026-12-30 检索（页面 2026-03-03） | 管理多客户端 MCP 配置；原生支持远程 HTTP/SSE 传输；内置目录；批量操作；环境变量管理；表单与原始 JSON 双编辑 | List/Kanban/Server 视图；剪贴板快速复制；导入导出；深色主题适配 | 借鉴：远程 `url`/`headers` 必须可编辑、批量操作与勾选集中、复制 JSON 随手可用；不采纳：多客户端看板、在线目录、联网图标（0.2.0 冻结且违背零网络红线） |
| claude-mcp-config-manager（Claude Desktop 内嵌 UI，npm） | https://www.npmjs.com/package/claude-mcp-config-manager | 2026-12-30 检索（页面 2026-08-26） | 每服务一张可编辑卡片（name/command/args/env）；模板或空白新增；原子写 + 时间戳备份；保留非 `mcpServers` 顶层键 | 「保存并重启」单按钮把保存与重启合并，保存成功自动重启宿主；模板新增后先进入编辑卡片 | 借鉴：保存后直接提供「保存并重启」式低打扰入口、模板先载入草稿不直接写盘；不采纳：自动杀宿主进程（本项目重启需用户明确确认） |
| MCP Manager（xjeway/mcp-manager，桌面，MIT；见对比文） | https://agentvera.dev/en/blog/mcp-server-managers-compared/ | 2026-12-30 检索（页面 2026-11-03） | 跨客户端导入/应用配置；写入前风险预览；备份与回滚 | 风险审查、备份回滚作为显式操作 | 借鉴：批量/整体写入前确认已有备份回滚；不采纳：多客户端统一应用与市场页 |
| dsh-mcp-and-tools-manager（DSH 设置页插件，npm） | https://www.npmjs.com/package/dsh-mcp-and-tools-manager | 2026-12-30 检索（页面 2026-12-17） | 设置页 MCP 列表：连接状态、启停、编辑/重启/删除、按项目绑定；表单模式与 JSON 模式随时切换 | 行内操作按钮；行第二行展示连接/启用状态；表单优先、JSON 兜底 | 借鉴：状态放列表行内、编辑以表单为主并可切 JSON 查看（本轮不做 JSON 编辑模式，列为非目标）；不采纳：按项目绑定与工具展开 |
| MCP Hub（ravitemer/mcp-hub，GitHub README） | https://raw.githubusercontent.com/ravitemer/mcp-hub/refs/heads/main/README.md | 2026-12-30 检索（README） | 明确区分 stdio（`command`/`args`/`env`/`cwd`）与远程（`url`/`headers`）；按 `command` 或 `url` 判定服务类型；指出同一服务不能混用 stdio 与远程字段 | 远程配置示例含 `url` + `Authorization` headers | 借鉴：表单把 command/url 二选一语义写清楚、按 `url` 保留 headers/cwd；不采纳：本地网关/hub 运行器（超出配置管理器范围） |
| MCP Inspector（教程，含 catalog/config 与 type/url/headers 示例） | https://freakyjolly.com/mcp-inspector-tutorial/ | 2026-12-30 检索（页面 2026-12-23） | 配置条目可含 `type: stdio/http`、`url`、`headers`；缺省 `type` 视为 stdio | catalog（可编辑）与 config（只读）分离 | 借鉴：`transport/type` 用受控选项而非自由文本；不采纳：只读会话模式（本项目已有写前备份与确权） |

- 未核实 / 未执行项及原因：未检索抖音平台（本地开发者桌面配置工具，抖音同类内容不适用）；以上仅核实到检索页/README 摘要，未安装实测；除 xjeway/mcp-manager 标注 MIT 外未逐一复核许可证，不引用任何第三方代码。
- 来源与许可边界：不编造来源、链接、版本或评论；不照搬许可不兼容代码。

### 2.2 集体讨论

| 视角 | 关注点与意见 |
|---|---|
| 产品 / 功能 | 0.1.x 只做体验修补：不加新功能/新端/联网；远程 MCP 只补齐「不丢 url/headers/cwd + 可编辑」，不新增远程连通性测试（留 0.2.0 评估）；表单字段与 `DESIGN.md`/i18n 双语文案同步 |
| 架构 / 数据 | `EditPanel.collect()/load_server()` 成为表单唯一事实源，完整覆盖 `url/cwd/headers/transport`；`preserve_extra_fields` 继续兜底未知字段；`_to_file_entry` 对 URL-only 服务不写空 `command`；主题 token 在 `ui/theme.py` 集中调校，新增对比度单测防回归 |
| 体验 / 操作 | 批量操作贴近左侧勾选列表（列表底部 2×3 工具条 + 已勾选计数 + 全选/清空），右侧只保留常用动作 +「更多 ▾」菜单；重启按钮移到顶栏；编辑表单压缩（启用开关上移标题行、重复 tip 合并、新增 URL/cwd/Headers、transport 下拉）；保存/删除/测试成功改状态栏+日志非模态；日志区可折叠、默认更矮；弹窗统一 CTk 主题输入；向导候选单选卡片 + 语言/主题热刷新；模板先载入草稿由用户确认保存；测试入口共享 busy 态与进度 |
| QA / 发布 | 新增 UI 逻辑单测（collect/load 字段保留与 URL-only 写盘、对比度阈值、命令预检 token 解析、批量勾选状态、向导/弹窗可在隔离环境创建）；保留 27 项既有单测与 2 个冒烟；verify --gate change 全过；离屏渲染探针复测 1080×700/1160×780/1440×960 中英文无裁切；重打包 0.1.6 exe；不提交/不推送/不打 tag |

- 共识：W-001～W-011 全部纳入 0.1.6；W-001 采用「最小保留 + 表单补全」方案，远程测试留待 0.2.0；布局采用「批量栏左移 + 更多菜单 + 重启顶栏 + minsize 调整」而不是缩字号硬塞。
- 分歧与取舍：批量栏放右栏顶部还是左列表底部——选择左列表底部，理由是勾选框在左侧、可同时释放右侧垂直空间给编辑表单；代价是左列表高度减少约 140px，窗口最小高度相应提高并允许列表滚动，可接受。
- 本轮不采纳 / 非目标 / 冻结项：多客户端并列 UI、联网市场/目录、远程 SSE/HTTP 连通性测试、表单 JSON 源码双编辑模式、拖拽排序、遥测/云同步、系统文字缩放支持（未验证，列入待确认）。

### 2.3 功能性与操作体验优化建议

| 类别（功能性 / 操作体验） | 建议 | 理由 / 证据 | 优先级 P0/P1/P2 | 可观察验收标准 | 是否纳入本轮 |
|---|---|---|---|---|---|
| 功能性 | 编辑表单补齐 URL/Headers/cwd，transport 改下拉；编辑 URL-only 服务保存不丢字段；无 command 但有 url 不报「缺少启动命令」；测试连接未支持时给出明确说明 | W-001 隔离写盘实测 `url/headers/cwd` 被抹掉（audits 报告 W-001） | P0 | `EditPanel.load_server→collect` round-trip 保留 url/headers/cwd/transport；URL-only 服务保存后磁盘含原 url/headers/cwd 且不写空 command；`unittest` 覆盖 | 是 |
| 操作体验 | 操作栏「更多 ▾」菜单收纳导入/导出/模板库/回滚/修复 JSON/复制 JSON/打开日志；重启按钮移到顶栏；批量操作移到左侧列表底部工具条（2 列×3 行） | W-002 960/1160 实测裁切；W-004 勾选与批量脱节；W-009 重启混在批量栏 | P1 | 离屏渲染 1080×700 最小尺寸与 1160×780 中英文：操作栏/批量工具条/顶栏按钮全部在可视区内无压扁；`minsize` 更新 | 是 |
| 操作体验 | 列表头显示「共 N 项 · 已选 M」，批量区显示已勾选数量 + 全选/清空；未勾选禁用批量按钮；无选中禁用删除/保存/测试/复制 JSON | W-004 无计数与禁用态；代码走查 `ListPanel` 未接 `on_selection_change` | P1 | 勾选/取消/全选/清空后计数与按钮状态即时变化；0 勾选时 6 个批量按钮 `state=disabled` | 是 |
| 操作体验 | 压缩编辑表单：启用开关移标题行、去掉重复 tip、新增字段按紧凑顺序、日志面板可折叠并默认降高；表单内容高度显著下降 | W-003 实测表单 974 逻辑 px vs 可视 314/396 | P1 | 离屏渲染实测编辑表单内容高度 ≤ 720 逻辑 px（原 974），1440×960 首屏可见「启用」开关与至少到环境变量标题；日志区可收起/展开 | 是 |
| 操作体验 | 成功路径去模态：保存不弹备份备注输入、不弹「是否重启」；保存/删除/批量/导入/导出/模板成功只写状态栏+日志；测试完成不弹「复制日志」改为日志区复制按钮；失败/危险操作保留模态 | W-005 模态过多；另 `_write_servers(ask_note=True)` 每保存弹 simpledialog | P1 | 保存流程只出现确认类弹窗（缺命令/进程锁），保存成功无模态；删除/导入导出成功无 showinfo；`_finish_test`/`_finish_batch_test` 无 askyesno | 是 |
| 操作体验 | 调校 6 套主题 token 到 WCAG AA（辅助文字 ≥4.5:1、主按钮文字 ≥4.5:1、浅色语义色达标），caption 11→12px，按钮字号 12→13px，新增对比度单测 | W-006 对比度实测 2.55–3.81/3.14–3.52 等 | P1 | 单元测试断言所有主题 `INK_TERTIARY/INK_SUBTLE/ON_PRIMARY+PRIMARY/SUCCESS(SURFACE_1,2)/DIRTY_FG(SURFACE_2)/STATUS_ERR_FG/STATUS_WARN_FG/DANGER 文本` 对比度 ≥4.5 | 是 |
| 操作体验 | 首次向导候选路径改单选卡片（选中边框+✓，长路径换行）；步骤 2 切换语言/主题/护眼即时刷新向导 | W-007 候选无选中态、步骤 2 不热刷新 | P2 | 点击候选项立即高亮选中；切换语言后向导文字即时改变；切换主题后向导颜色即时改变（代码级+隔离实例化验证） | 是 |
| 操作体验 | 回滚弹窗改 P.SURFACE_1 滚动区、选中高亮+双击恢复、未选中禁用恢复按钮；备份备注/清理天数改 CTk 主题输入弹窗（Esc 取消/Enter 确认）；切换路径弹窗自绑 Esc、扫描中显示占位；模板弹窗滚动区改 P.SURFACE_1 | W-008 原生 simpledialog 不随主题/transparent 黑底坑/状态不足 | P2 | 无 `simpledialog` 引用；回滚未选中时 `_btn_restore` disabled；`RollbackDialog`/`SwitchPathDialog` Esc 可关；`ui/dialog_input.py` 单测可创建/取消（隔离实例化） | 是 |
| 操作体验 | 命令预检按首个 token（支持引号）且仅柔和提示不标红；transport 改 dropdown；英文批量文案改 Enable/Disable/Delete selected；重启按钮顶栏归位 | W-009 误报红框/暴露内部字段名/英文歧义 | P2 | 输入 `npx -y xxx` 不提示命令缺失；输入不存在的单个命令仅显示说明文字且不设红边；transport 为选项控件 | 是 |
| 操作体验 | 测试连接与批量测试共享 busy 状态：两个入口同时禁用，按钮显示「测试中…」/「批量测试中…(k/n)」，状态栏同步进度；完成后恢复 | W-010 只禁一个入口、无进度、弹模态 | P2 | 单条测试期间 `_btn_batch_test` 为 disabled 且 `_btn_test` 为 disabled；批量测试按钮文本含 `k/n` 进度（代码级） | 是 |
| 操作体验 | 模板「添加到配置」改为载入表单为草稿（dirty，提示 template），不再直接写盘；危险模板在状态栏/日志提示；去掉预览被模态挡住与成功 showinfo | W-011 添加即写盘、预览被模态挡住、连续三次模态 | P2 | 点击模板添加后 `_servers` 出现新草稿、磁盘文件未变、`_dirty=True`、编辑面板载入该模板；用户点保存后才写盘 | 是 |

## 3. 目标与非目标

### 目标

- 修复 W-001（P0）：远程 URL/Headers/cwd 表单编辑与保存不丢字段、不误报缺命令；transport 受控下拉；测试连接有 url 无 command 时给出明确说明。
- 修复 W-002～W-006（P1）：布局重构与 minsize 调整、表单压缩与日志可折叠、批量勾选联动与按钮禁用态、成功路径去模态、主题对比度与字号达标。
- 修复 W-007～W-011（P2）：向导选中态与热刷新、弹窗统一主题与状态、文案/预检/字段一致性、测试 busy 共享与进度、模板先草稿后保存。
- 新增/更新单测与 TEST-PLAN，更新 CHANGELOG/README/handto/audit 确认记录/checkpoint，版本升至 0.1.6 并重打包本地 exe（不 commit/push/tag）。

### 非目标

- 不做 0.2.0 的多客户端并列 UI、联网市场/插件、远程 SSE/HTTP 连通性测试、表单 JSON 双编辑模式、系统文字缩放支持。
- 不改产品红线：零网络、写前备份、坏 JSON 拒覆盖、不改外部项目、认字/数据不上传（桌面无上传）。
- 不提交、不推送远程、不打 tag、不发 GitHub Release（需用户另行明确指令）。

## 4. 用户故事与可观察验收标准

### 用户故事

- 作为使用远程 MCP 服务的用户，我希望在界面里看到并编辑服务 URL、请求头和传输方式，保存后原有配置不丢，从而能安全管理远程 MCP。
- 作为小屏/还原窗口用户，我希望在 1080×700 最小窗口到 1440×960 最大化下所有按钮都可见可点，从而不因窗口尺寸丢失功能。
- 作为高频编辑用户，我希望表单一屏能看到关键字段、保存和测试不再被多层弹窗打断，从而连续编辑多个服务更顺手。
- 作为批量维护用户，我希望在列表旁看到已勾选数量并一键全选/清空、未勾选时批量按钮禁用，从而明确批量操作作用范围。
- 作为深浅主题/低视力用户，我希望提示文字、主按钮和状态色有足够对比度、字号清晰，从而在任意主题下都能读清。

### 可观察验收标准

- [x] URL-only 服务（含 `url/headers/cwd/transport`）经 `EditPanel.load_server→collect` 与 `preserve_extra_fields` 后字段完整；保存写盘不再出现空 `command` 字段；有 url 时无「启动命令为空」确认；单测通过。
- [x] 新窗口默认 1160×780、最小 1080×700；离屏渲染 1080×700 与 1160×780 中英文下操作栏、顶栏重启按钮、批量工具条全部在可视宽度内无裁切；日志区可折叠。
- [x] 勾选数量/全选/清空/按钮禁用态随勾选实时刷新；无选中时删除/保存/测试/复制 JSON 禁用。
- [x] 保存、批量启停、批量删除、导入、导出、模板保存成功均不弹 showinfo/askyesno（危险操作确认、缺命令确认、进程锁确认除外）；测试完成不弹 askyesno；备份备注不再于每次保存时弹窗。
- [x] 全部 7 套调色板 token 对比度单测全过（辅助文字、主按钮、浅色语义色 ≥4.5:1）；caption=12px、按钮字号=13px。
- [x] 首次向导候选点击即时高亮并有 ✓，步骤 2 切语言/主题即时刷新；回滚未选中时恢复按钮禁用、双击可恢复、Esc 可关；切换路径 Esc 可关且扫描中有占位；无 `simpledialog` 引用。
- [x] 命令预检支持带参数与引号；`transport` 为下拉选择；英文批量按钮为 Enable/Disable/Delete selected。
- [x] 单条/批量测试互斥且共享 busy 禁用态与进度文本；模板添加只进草稿不写盘，保存后才写盘。
- [x] 边界状态：空 / 加载 / 失败 / 重复提交：无选中按钮禁用；扫描有加载占位；测试中双入口禁用；失败仍弹错误。
- [x] 数据与恢复（持久化、迁移、冲突、撤销/回滚）：未知字段/顶层键保留不回退；保存前备份与回滚流程不变；模板草稿未保存可丢弃确认。
- [x] 跨端差异（如有）：不适用（Windows 单机桌面工具）。
- [x] 性能 / 稳定性 / 泄漏（适用时）：不新增网络/线程/定时器泄漏；测试队列逻辑保留；轮询在窗口销毁后安全退出；不新增第三方依赖。

### 功能性验收对照

- 使用 `templates/audit/FUNCTIONAL-CHECKLIST.md`（A–F 按影响范围核对；本轮重点 A 数据读写/字段保留、C 交互与状态、E 异常边界与恢复、F 红线与视觉规范）。
- 待核对的关键模块 / 端：`core/config_io.py`、`ui/edit_panel.py`、`ui/list_panel.py`、`ui/log_panel.py`、`ui/main_window.py`、`ui/theme.py`、`ui/wizard.py`、`ui/rollback_dialog.py`、`ui/switch_path_dialog.py`、`ui/dialog_input.py`、`utils/i18n.py`；Windows 桌面端。

## 5. 方案

- 改动模块/文件：
  - `core/config_io.py`：`_to_file_entry` 仅在有 command 时写入 `command`；新增/扩展 `preserve_extra_fields` 保底复制 `url/headers/cwd`（当新条目缺失时）；保持未知字段与顶层键透传不变。
  - `ui/edit_panel.py`：重构表单为紧凑布局；新增 URL 输入、Headers 键值对行、cwd 输入、transport 受控下拉；启用开关移标题行；重复 tip 合并；`load_server/collect/clear/apply_language/apply_theme` 全字段同步；命令预检按首 token+引号并改柔和提示；提供 `on_change` 回调驱动主窗按钮状态。
  - `ui/list_panel.py`：接入 `on_selection_change` 回调；计数显示「共 N · 已选 M」；新增 `get_visible_names()`、`set_checked_names()`、全选/清空支持；暴露底部 `batch_area` 容器；重建时保持勾选与回调。
  - `ui/log_panel.py`：可折叠（标题行折叠按钮，隐藏/显示文本框并切换文案）；新增「复制」按钮复制当前日志并回状态提示；默认文本框高度 56（实测日志面板约 110 逻辑 px）。
  - `ui/main_window.py`：顶栏加重启按钮；右栏操作卡=常用 4 按钮+「更多 ▾」OptionMenu（导入/导出/模板库/回滚/修复 JSON/复制 JSON/打开日志）；批量 6 按钮移至 `list_panel.batch_area` 两列三行 + 已选计数 + 全选/清空；`_on_checked_change`、`_refresh_action_states`、`_toggle_all_checked`；保存去掉 `ask_note=True` 与 `_offer_restart` 模态，改 `_notify_success`（状态栏+日志）；删除/批量删除/导入/导出/模板/自定义模板/修复成功去 showinfo；测试完成去 askyesno、共享 `_set_test_busy` 与批量进度；`_on_test` 对 URL-only 给说明；模板添加改草稿；`minsize(1080,700)`。
  - `ui/theme.py`：调整 6 套主题 `INK_SUBTLE/INK_TERTIARY/PRIMARY/PRIMARY_HOVER/PRIMARY_FOCUS/ON_PRIMARY/SUCCESS/DIRTY_FG/STATUS_WARN_FG/STATUS_ERR_FG` 满足对比度；`font_caption` 12、按钮样式 font(13)；新增 `style_menu_button` 供「更多」菜单；`select_*` 不变。
  - `ui/wizard.py`：候选路径改单选卡片（选中边框/底色/✓、长路径 wraplength）；语言/主题/护眼切换后 `apply_app_theme`+`_render` 热刷新。
  - `ui/rollback_dialog.py`：滚动区 `P.SURFACE_1`；选中行高亮（边框+底色）、未选中禁用恢复按钮、双击恢复；备注/清理天数改主题输入弹窗；Esc 保留；messagebox 带 parent。
  - `ui/switch_path_dialog.py`：绑定 `<Escape>`；扫描中列表区占位「正在探测…」；messagebox 带 parent。
  - `ui/dialog_input.py`（新增）：CTk 主题文本/整数输入弹窗（Esc 取消、Enter 确认、初始值、整数范围校验）。
  - `ui/main_window.py` 模板弹窗：滚动区改 `P.SURFACE_1`，添加改草稿逻辑。
  - `utils/i18n.py`：新增/调整中英文文案（URL/Headers/cwd/transport 标签与提示、更多菜单、批量计数/全选/清空、测试进度/URL 不支持测试说明、日志复制/折叠、模板草稿/危险提示、输入弹窗按钮、命令预检柔和提示等），保持两语言键集一致。
  - `utils/constants.py`：APP_VERSION → `0.1.6`。
  - `tests/`：新增 `test_ui_walkthrough_fixes.py`（及主题对比度/主题测试、EditPanel round-trip、命令 token 解析、ListPanel 勾选回调纯逻辑、layout/对话框隔离实例化）；文档 CHANGELOG/README/handto/TEST-PLAN/checkpoint/audit 确认记录更新。
- 数据/接口/同步变化：对外数据格式不变；`EditPanel.collect()` 新增可选键 `url/cwd/headers`（空值不输出）；`_to_file_entry` 对 URL-only 不再写空 command；无新网络/同步。
- 兼容与迁移：已有 mcp.json 中 `url/headers/cwd` 原样保留并可编辑；`transport` 历史自定义值在下拉中保留显示；旧 prefs 无需迁移；原快捷键/中英文切换/备份回滚保留。
- 不选其他方案的原因：不引入图标库/主题库（零新依赖）；不把批量栏继续留在右栏（无法同时满足 1080 最小宽度与垂直空间）；不实现远程测试（超出 0.1.x 修补范围）。

## 6. 风险与回滚

- 风险：表单控件尺寸变化可能影响 150% DPI 下换行/裁切（用离屏渲染探针复测 1080×700/1160×780/1440×960 中英文并调宽）；调色板调整可能影响危险/警告按钮文字对比（对比度单测覆盖主要组合）；去掉成功弹窗后需确保状态栏+日志明确反馈；模板改草稿需在窗口关闭/切换时走既有脏标确认；OptionMenu 作为「更多」菜单选中后需复位显示文本；向导热刷新重建控件需保留当前 `_step`/`_path` 状态。
- 回滚方法：改动前已生成备份 `D:\Backups\dev-standard\mcp-gui-manager\20261230-124425`（含 bundle、工作区 zip、未提交补丁；tag `backup/pre-standard-20261230-124425`，仅本地）；可按备份目录 `RESTORE.md` 恢复，或 `git checkout` 回到 0.1.5 工作区快照（未提交改动以备份 zip 为准）。

## 7. 验证计划

| 层级/验证项 | 测试对象/场景 | 用例或步骤 | 命令 | 期望结果 | 是否实际执行 |
|---|---|---|---|---|---|
| L1 单元测试 | EditPanel/collect/load 字段保留、URL-only 写盘、cmd token 解析、preserve_extra_fields | tests/test_ui_walkthrough_fixes.py 等新增 | `.venv\Scripts\python.exe -m unittest discover -s tests -v` | 全部通过 || 是（未验证项见 §9） |
| L1 单元测试 | 主题 token 对比度阈值、字号常量、i18n 键集一致 | tests/test_theme_contrast.py 等 | 同上 | 全部通过 || 是（未验证项见 §9） |
| L2 集成/契约测试（如适用） | 隔离数据目录下 MainWindow 离屏渲染测量（1080×700/1160×780/1440×960 中英文）+ 实际保存 URL 服务写盘 | 临时 probe 脚本（用完清理） | `.venv\Scripts\python.exe <probe>` | 无裁切、表单高度下降、保存保留 url/headers/cwd || 是（未验证项见 §9） |
| L3 端到端/冒烟/走查 | 既有虚拟冒烟脚本 | `smoke_0_1_2.py`、`smoke_0_1_3.py` | `.venv\Scripts\python.exe scripts\smoke_0_1_2.py` 等 | 全 PASS || 是（未验证项见 §9） |
| L4 性能 / 稳定性 / 泄漏 / 安全 / 升级回滚（适用时） | 无新增网络/线程；测试 busy 状态与轮询退出；备份/回滚不回退；无敏感信息进仓库 | 单测 + 代码走读 | 单测 | 通过/如实记录未执行项 || 是（未验证项见 §9） |
| 构建/静态检查 | 语法与打包 | `python -m compileall`、`scripts\build_release.bat`、`artifact_audit.py --path dist` | 同左 | 构建成功、审计 PASS || 是（未验证项见 §9） |
| 验证门禁 | `verify.py --project . --run --gate change --json-report specs/20261230-ui-0.1.6/verify-change-report.json` | — | 同左 | 通过 || 是（未验证项见 §9） |
| 功能验收清单 | `FUNCTIONAL-CHECKLIST.md`（A/C/E/F 重点）+ UI 走查复测 | 按影响范围核对 | 人工走读 + 离屏探针 | 记录结论与证据级别 || 是（未验证项见 §9） |

- 覆盖率目标：新增/修改代码 changed lines ≥70%（无 lcov 报告，本轮以新增单测覆盖核心路径 + 记录未测量原因）；P0 核心路径用例（URL 服务字段保留/保存）必须有明确用例。
- 测试计划/报告：`specs/20261230-ui-0.1.6/TEST-PLAN.md`；豁免（`--allow-no-test`）理由：不适用。

## 8. 任务拆分

- [x] 任务 1：SPEC/备份/前置调研落盘 → 运行 preflight 通过。
- [x] 任务 2：W-001 config_io + EditPanel 字段/下拉/预检/紧凑表单 + W-003 LogPanel 折叠。
- [x] 任务 3：W-002/W-004/W-009 主窗布局重构（更多菜单、重启顶栏、批量左移、计数/全选/禁用态）+ W-005 成功去模态 + W-010 busy/进度 + W-011 模板草稿。
- [x] 任务 4：W-006 主题 token/字号 + 对比度单测；W-007 向导；W-008 回滚/切换/输入弹窗。
- [x] 任务 5：i18n 全量补齐、新增单测、隔离渲染/写盘探针验证、verify gate change、文档与版本 0.1.6、重打包 exe、checkpoint/audit 回填。

## 9. 验证记录（完成后填写）

- 实际运行的命令、环境、版本/commit、退出码、通过/失败/跳过数、耗时与日志/报告路径：
  - 环境：Windows 11（APPLETREE），`.venv\Scripts\python.exe`，工作区基于 `4ec88c7` + 0.1.5/0.1.6 未提交改动；`utils/constants.py` APP_VERSION=0.1.6。
  - `python -m compileall -q core ui utils tests`：exit 0。
  - `python -m unittest discover -s tests -t .`：38 passed / 0 failed / 0 skipped，约 16.2s（新增 `tests/test_ui_walkthrough_fixes.py` 8 项 + `tests/test_theme_contrast.py` 3 项，既有 27 项保持通过）。
  - `python scripts\smoke_0_1_2.py`：PASS 24/24；`python scripts\smoke_0_1_3.py`：SMOKE_0.1.3_OK（verify gate 输出耗时 0.5s / 2.1s）。
  - `python D:\github\dev-standard\scripts\verify.py --project D:\github\mcp-gui-manager --run --gate change --json-report specs\20261230-ui-0.1.6\verify-change-report.json`：exit 0，静态错误 0，命令通过 3/失败 0（3/3），preflight PASS（feature，标准 0.1.20，0 错误 0 警告）；报告 `specs/20261230-ui-0.1.6/verify-change-report.json`。
  - 隔离离屏探针（临时脚本验证后已删除）：150% DPI，`root.geometry` 1080×700 / 1160×780 / 1440×960 × 中英文；操作栏 overflow=[]，批量 2×3 按钮均在可视宽度内，顶栏流程与重启按钮不重叠；编辑表单内容帧高 835 物理 px（约 557 逻辑 px，无 headers 时约 523）；日志面板展开 165 物理 px（约 110 逻辑）、折叠 60 物理 px（约 40 逻辑）；远程服务保存后磁盘条目保留 `url/transport/cwd/headers` 且无 `command`，保存调用记录 messagebox=[]；勾选 1 项计数更新、6 个批量按钮 normal，清空后全 disabled；模板添加后 servers 2→3、dirty=True、磁盘未变、无模态；向导点击候选 mark=✓、步骤 2 切语言/主题后仍停留 step=1；回滚未选时恢复按钮 disabled、选中 normal、Esc 绑定存在；切换路径扫描占位显示、Esc 绑定存在；主题输入弹窗取消返回 None、确认返回整数。
  - `scripts\build_release.bat`：成功生成 `dist\MCP-GUI-Manager.exe`（12,655,494 B，约 12.07 MB）；`artifact_audit.py --path dist`：PASS（1 文件，0 错误 0 警告）。
- 测试矩阵与覆盖率实测（`TEST-PLAN.md` 路径；changed lines 覆盖率/P0 核心路径用例覆盖；未测量写原因）：见 `specs/20261230-ui-0.1.6/TEST-PLAN.md`；changed lines 覆盖率未测量（项目未配置 coverage.py/lcov/Cobertura 报告）；P0 核心路径 W-001 有明确 L1 + L2 探针覆盖（URL-only 往返保存）。
- bug 修复回归测试（修复前失败红 / 修复后通过绿证据，或不可自动化原因）：
  - W-001：走查报告实测修复前保存 `remote-sse` 丢失 url/headers/cwd 且写出空 command；修复后 `tests/test_ui_walkthrough_fixes.py`（EditPanel round-trip、collect 显式空值、`build_mcp_document` 无空 command）与 `test_config_io` / 隔离探针保存均通过。
  - W-002/W-003/W-004/W-005/W-006/W-010/W-011：走查报告记录修复前几何/对比度/代码缺陷；修复后由主题对比度单测、布局探针、模板草稿探针、busy/进度探针与代码走读验证（W-005 保存成功无模态由探针实测调用记录为空）。
  - W-007/W-008/W-009：代码走读 + 隔离弹窗/向导探针 + 单测（dialog_input、first_command_token、ListPanel 回调）；真实鼠标点击未执行。
- 功能验收清单结论（含证据级别：已实测 / 代码级未实测 / 未执行）：
  - A 数据读写/字段保留：通过（已实测 L1+L2：URL-only 保存保留字段、未知字段/顶层键测试仍通过、坏 JSON 拒写/备份回滚保持）。
  - B 界面布局/视觉规范：通过（已实测隔离几何 1080×700/1160×780 中英无裁切；表单/日志高度实测；截屏目视未执行）。
  - C 交互与状态：通过（单测 + 隔离探针实测勾选计数/禁用态、模板草稿、向导热刷新、回滚/切换占位；真实人工点击流程未执行 → 部分代码级）。
  - D 防界面穿透：代码级通过（弹窗 `grab_set` + 自绑 Esc，未在真实桌面点击验证）。
  - E 异常边界与恢复：通过（坏 JSON/只读/备份/回滚既有单测通过；模板草稿未保存丢弃走既有脏标确认代码级；测试 busy/进度探针通过）。
  - F 红线与视觉规范：通过（零网络/无新增第三方依赖/不改 msgto；7 套调色板对比度与字号单测全过；无敏感信息入库）。
- 性能 / 稳定性 / 泄漏验收结论（适用时，按 `PERFORMANCE-STABILITY-CHECKLIST.md` 记录目标/基线/实测或未执行）：未新增网络/第三方依赖；测试队列与轮询逻辑保留，模块编译/单测通过；未做长稳/性能 benchmark（本轮 UI 修补非性能改动）；敏感数据仍不联网、不新增上传；覆盖率未测量。
- 未验证项、flaky 与测试债（含原因/风险/补测计划）：
  - 真实可见桌面截图与目视走查未执行（当前环境窗口在非可见桌面，仅隔离离屏几何与控件状态探针）；系统文字缩放 130%/200%、Tab 焦点顺序、真实鼠标点击/拖拽未实测；0.1.6 exe 启动冒烟未执行（`--windowed` 无法无头验证）。
  - changed lines 覆盖率未测量（未配置 coverage.py/lcov）。
  - 无 flaky；既有 `tests/test_config_io.py` 已覆盖未知字段/坏 JSON/备份；后续可引入 coverage.py 生成报告并补 GUI 自动化冒烟。
- 遗留问题：无阻断遗留；远程 SSE/HTTP 连通性测试按 0.2.0 冻结未实现（当前仅保留配置并在测试连接时给出说明）；`_probe_*.py` 已清理。
