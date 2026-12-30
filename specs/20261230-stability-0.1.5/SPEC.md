# SPEC — 20261230-stability-0.1.5

- 状态：done
- 日期：2026-12-30
- 关联：用户原话「看看能不能优化」→ 诊断报告（2 个 P0、6 个 P1、3 类 P2）→ 用户回复「按建议全搞」（确认接入 + SPEC + 全部修复）
- profile：无（Python 桌面，customtkinter + PyInstaller；无对应 profile，用通用规则）

## 1. 背景与证据

MCP-GUI-Manager 0.1.4 已收敛（纯本地 Windows MCP 配置管理器：默认管理 Cursor `mcp.json`，可探测切换 Trae CN / TRAE SOLO CN / Trae 国际版 / Claude Desktop；0.2.0 多客户端并列/市场/插件冻结）。2026-12-30 只读诊断发现两类 P0 级缺陷与若干 P1/P2 优化点，证据见 `audits/2026-12-30-baseline.md` 与本轮实测：

- A1 未知字段/顶层键丢失：`core/config_io.py` 注释称「未知字段保留但不拦截」，实测 load→save 后 `type/autoApprove/envFile/timeout` 与顶层 `otherTopKey` 全部消失。
- A2 握手误判：`core/mcp_tester.py` 每 0.35s 新建读线程吞掉延迟响应；实测延迟 0.05/0.2s→ok，0.4/0.8s→timeout，1.2s 后退出→「进程提前退出（code=0）」。
- 场景扩展依据（如适用）：不适用（不是新增场景，是稳定性/数据安全修复）。

## 2. 前置调研与集体讨论（新增功能/中改必填）

> 本轮为稳定性/数据安全修补（0.1.x 允许范围），按 P 节做轻量调研与集合讨论后回填。

### 2.1 同类项目调研

| 名称 / 类型 | 来源链接或可核查来源 | 检索日期 / 版本 | 功能做法 | 操作体验做法 | 可借鉴 / 不采用及原因 |
|---|---|---|---|---|---|
| MCP Manager（桌面，orkuhh-mcpmaster） | https://lobehub.com/es/mcp/orkuhh-mcpmaster | 2026-12-30 检索（页面 2026-11-18） | 自动探测 Cursor/VS Code 等客户端，按客户端卡片管理 MCP 服务器，实时更新 | 客户端卡片 + 逐客户端添加 | 借鉴「探测 + 单点管理」；不采纳多客户端并列 UI（0.2.0 冻结） |
| mcp-server-manager（CLI/TUI） | https://www.npmjs.com/package/mcp-server-manager | 2026-12-30 检索（页面 2026-12-08） | 跨客户端统一网关、内置测试服务器、Profile 分组 | 快捷键 TUI、主题切换 | 借鉴「测试连接作为独立可重复动作」的清晰反馈；不采纳网关/在线同步 |
| MCP Manager（Web dashboard，jerrettdavis） | https://jerrettdavis.github.io/McpManager/getting-started.html | 2026-12-30 检索 | 注册表浏览、勾选批量增删、多 agent 管理、全面单元测试 | 勾选批量操作 dashboard | 借鉴「批量勾选 + 批量启停/测试/删除」与「全面单测」；不采纳在线注册表 |
| @zarpyk/dsh-mcp-manager（npm，MIT） | https://www.npmjs.com/package/@zarpyk/dsh-mcp-manager | 2026-12-30 检索（页面 2026-12-21） | 扫描多客户端配置、规范化 server、验证 MCP 握手 | 可编辑 server 池 | 借鉴「先规范化再验证握手」；同时作为反例：规范化不得丢失原字段（对应 A1） |
| MCP Server Manager（GUI+CLI，mcp.so 收录） | https://mcp.so/servers/mcp-server-manager-marcellobatiista | 2026-12-30 检索（页面 2026-10-16） | GUI+CLI 创建管理并运行 MCP 服务器，实时监控 | 面向 Cursor/Claude Desktop | 借鉴 GUI 直接编辑本地配置文件；不采纳内置运行器（超出本地配置工具范围） |

- 未核实 / 未执行项及原因：未检索抖音平台（开发者本地配置工具，抖音同类内容不适用，未执行）；以上仅核实到检索页摘要，未逐一安装实测（未执行）；除 @zarpyk/dsh-mcp-manager 页面标注 MIT 外未复核各项目许可证，未引用任何第三方代码。
- 来源与许可边界：不编造来源、链接、版本或评论；不照搬许可不兼容代码。

### 2.2 集体讨论

| 视角 | 关注点与意见 |
|---|---|
| 产品 / 功能 | 0.1.x 只做稳定性/体验修补，不新增功能、不动 0.2.0 冻结边界；痛点集中在「保存不丢用户数据」和「测试结果可信」 |
| 架构 / 数据 | 未知字段随服务条目透传、顶层未知键以磁盘原文档为底合并；写入改原子替换并在校验失败时用刚生成的备份回滚；测试握手改单读线程 + 队列；UI 后台任务统一「工作线程写队列、主线程 after 轮询」 |
| 体验 / 操作 | 切换路径探测与重启客户端放后台并显示状态；批量测试不再写桌面，逐项进度可见；最大化不覆盖还原尺寸；延迟写入完成不静默丢弃等待期间的新编辑 |
| QA / 发布 | 新增 tests/ 单测覆盖两个 P0 与备份/修复/探测；两个既有冒烟继续作为 L3；verify --gate change 接入 unit + smoke；本地重打包 exe，不推送远程、不打 tag |

- 共识：本轮只改稳定性、数据安全与可验证性；所有 P0/P1/P2 均纳入，纯重构（拆分 main_window.py）只做低风险去重，不做大拆分。
- 分歧与取舍：完整拆分 `ui/main_window.py` 收益有限且无 GUI 自动化无法验证，本轮不拆，列为后续可选；`restore_backup` 结构校验、按钮热区等外围改进不扩大纳入。
- 本轮不采纳 / 非目标 / 冻结项：多客户端并列 UI、联网市场/插件、自动切换、内置 MCP 运行器/网关、遥测/云同步（均冻结或超范围）。

### 2.3 功能性与操作体验优化建议

| 类别（功能性 / 操作体验） | 建议 | 理由 / 证据 | 优先级 P0/P1/P2 | 可观察验收标准 | 是否纳入本轮 |
|---|---|---|---|---|---|
| 功能性 | 保存时透传服务未知字段并保留 mcp.json 顶层其他键 | A1 实测未知字段与顶层键丢失，切到 Claude Desktop 会破坏同文件其他设置 | P0 | 含 `type/autoApprove/envFile/timeout` 的服务与顶层 `otherTopKey` 经 load→save 后原样保留；单测通过 | 是 |
| 功能性 | MCP 握手改单个常驻读线程 + queue 等待响应 | A2 实测响应 >0.35s 必误判 timeout/提前退出 | P0 | 延迟 0.6s 响应且存活→ok；延迟 0.6s 响应后退出→ok（test_ok_exit）；单测通过 | 是 |
| 功能性 | 写盘改临时文件 + os.replace，读回校验失败自动从备份恢复 | B1 直接覆盖，校验失败无法回滚 | P1 | 校验失败时 ConfigError 且磁盘内容恢复为写入前内容；单测模拟验证失败通过 | 是 |
| 功能性 | 备份清理读取 backup_max_age_days 偏好，并轮转清理旁路 `mcp.json.bak_*`（保留最新 5 份） | C2 自动清理永远 30 天；旁路备份无上限增长 | P2 | 偏好设 1 天时超期备份被自动清理；连续备份 8 次旁路只留 5 份；单测通过 | 是 |
| 功能性 | 修复 JSON 写回前要求结构（dict 且 mcpServers 为 dict 且校验通过）合法 | C2 修复后结构不合规仍写回仅 warn | P2 | 修复后校验不通过时 try_repair_file(write=True) 返回失败且不改写文件；单测通过 | 是 |
| 功能性 | 删除死代码、握手 clientInfo 用 APP_VERSION 与协议常量、补早退分支测试日志、清理旧 test_*.log（保留最近 30 份） | C2 版本硬编码 0.1.1、日志无上限 | P2 | 无 session.py 引用；请求里的 version 为 0.1.5；单测通过 | 是 |
| 操作体验 | 「切换」弹窗后台探测客户端并显示加载态 | B2 detect_clients 实测 1.94s 卡 UI | P1 | 弹窗打开立即可响应，探测完成前显示扫描中，完成后渲染列表（代码级验证，无 GUI 自动化） | 是 |
| 操作体验 | 重启客户端放后台线程，完成后回主线程提示 | B2 同步 taskkill + sleep(1.2) 卡 UI | P1 | 点击重启后状态栏提示进行中、界面不冻结，结束后给出成功/失败提示（代码级验证） | 是 |
| 操作体验 | 批量测试改存 `cache/mcp-batch-test.txt` 并逐项刷新进度 | B3 静默写桌面且无进度 | P1 | 不再写 `~/Desktop`，进度日志逐条出现，结果写入 cache 目录（代码级验证） | 是 |
| 操作体验 | 最大化时不再写入窗口尺寸偏好 | B4 prefs 中宽度为整屏最大化尺寸 | P1 | 关窗时若为最大化状态，`prefs.window.width/height` 保持上次普通窗口尺寸（单测/代码级） | 是 |
| 操作体验 | 延迟写入完成时若等待期间有新编辑，不清脏标并提示重新保存 | B6 旧快照覆盖新编辑 | P1 | 存在新编辑时弹出提示且 `_dirty` 保持为真（代码级验证） | 是 |
| 操作体验 | 补齐 tests/ 单测并配置 verify 门禁（unit + 2 个 smoke） | C1 无核心单测，P0 漏出 | P2 | `.venv\Scripts\python.exe -m unittest discover -s tests -v` 全过；verify --gate change 通过 | 是 |

## 3. 目标与非目标

### 目标

- 修复 A1、A2 两个 P0（不丢字段/顶层键；握手对延迟响应正确判定）。
- 修复 P1：B1 原子写 + 回滚、B2 探测/重启后台化、B3 批量测试位置与进度、B4 最大化不污染还原尺寸、B5 线程安全队列化、B6 延迟写入不丢新编辑。
- 完成 P2：C1 新增 tests/ 单测与门禁、C2 小硬伤/清理、C3 去重（`_offer_restart`、移除 `import_merge` 回退双路径）；D1 接入门禁配置与文档/版本 0.1.5。

### 非目标

- 不做 0.2.0 的多客户端并列 UI、联网市场、插件、自动切换（保持冻结）。
- 不拆分 `ui/main_window.py` 为多模块（纯重构、无法自动验证，列为后续可选）。
- 不改产品红线：零网络、写前备份、坏 JSON 拒覆盖、不改外部项目。
- 不推送远程、不打 tag、不发布 GitHub Release（按标准不自动提交/推送/发版；本地只重打包 exe）。

## 4. 用户故事与可观察验收标准

### 用户故事

- 作为 MCP 配置使用者，我希望保存时保留我手写的额外字段和同文件的其他设置，从而不丢失自己的配置。
- 作为 MCP 配置使用者，我希望启动稍慢的真实 MCP 服务也能被测出「连接成功」，从而不误判服务不可用。
- 作为桌面用户，我希望打开切换弹窗/重启客户端/批量测试时界面不卡、有反馈，从而知道程序在做什么。

### 可观察验收标准

- [ ] 含未知字段的服务与含顶层未知键的 mcp.json，经 `load_config` → `save_config` 后未知内容原样保留；编辑改名后保存同样保留。
- [ ] 延迟 0.6s 返回 initialize 响应的服务被判定 ok（存活或响应后退出均 ok）。
- [ ] 写入后读回校验失败时抛出 ConfigError，磁盘内容自动恢复为写入前（与备份一致）。
- [ ] 备份自动清理遵守 `backup_max_age_days` 偏好；旁路 `.bak_*` 最多保留 5 份。
- [ ] 切换弹窗探测在后台线程执行、完成后主线程渲染；重启客户端在后台线程执行。
- [ ] 批量测试结果写入 `cache/mcp-batch-test.txt`，不写桌面；逐项进度输出。
- [ ] 最大化状态下关闭窗口不覆盖 `prefs.window` 宽高。
- [ ] `unittest discover -s tests` 全绿；`smoke_0_1_2.py`/`smoke_0_1_3.py` 全绿；`verify --gate change` 通过。
- [ ] 边界状态：空 / 加载 / 失败 / 无权限 / 重复提交：失败弹窗给出可理解错误；加载态显示扫描中；重复测试仍被 `_testing` 拦截。
- [ ] 数据与恢复（持久化、迁移、冲突、撤销/回滚）：保存前备份不变；校验失败自动回滚；延迟写入检测新编辑。
- [ ] 跨端差异（如有）：不适用（单机 Windows 工具）。
- [ ] 性能 / 稳定性 / 泄漏（适用时）：不新增网络/遥测；不稳定线程（每 0.35s 新线程、子线程直调 Tk）改为常驻单读线程与队列；测试日志有上限。

### 功能性验收对照

- 使用 `templates/audit/FUNCTIONAL-CHECKLIST.md`（A–F 按影响范围核对；本轮为稳定性修补，重点 A 数据读写/恢复、E 异常边界、F 红线）。
- 待核对的关键模块 / 端：core/config_io、core/mcp_tester、utils/backup_helper、utils/json_repair、ui/main_window、ui/switch_path_dialog；均为 Windows 桌面端。

## 5. 方案

- 改动模块/文件：
  - `core/config_io.py`：`_normalize_server_entry` 透传未知键；`_to_file_entry` 合并透传；新增 `preserve_extra_fields`；`save_config` 以磁盘原文档为底保留顶层键、临时文件 + `os.replace` 原子写、`_verify_written` 失败自动从备份恢复；`try_repair_file` 严格校验后写回；移除未用的 `import_merge`。
  - `core/mcp_tester.py`：`_handshake` 单读线程 + `queue.Queue` 等待响应/EOF；`clientInfo` 用 `APP_VERSION`、协议用 `MCP_PROTOCOL_VERSION`、超时用 `DEFAULT_TEST_TIMEOUT_SEC`；早退分支持久化测试日志；`_persist_test_log` 轮转保留 30 份。
  - `utils/backup_helper.py`：`make_timestamped_backup` 读取 `backup_max_age_days` 并清理旧旁路 `.bak_*`（保留 5 份）。
  - `ui/main_window.py`：新增 `_edit_seq` 编辑序号；`_on_test`/`_batch_test` 队列 + 主线程轮询；`_batch_test` 写 `cache/mcp-batch-test.txt` 并逐项输出；`_write_servers` 延迟写入改线程等待 + 主线程轮询并检测新编辑；`_persist_geometry` 仅 normal 保存；`_on_restart_cursor` 后台执行；`_offer_restart` 去重；`_on_import` 单路径并显式处理 JSONDecodeError；`_on_save`/`_on_close`/`_copy_server_json` 合并原服务额外字段。
  - `ui/switch_path_dialog.py`：探测改后台线程 + 轮询 + 加载态、刷新按钮禁用/恢复。
  - `utils/i18n.py`：新增 `deferred_save_conflict`、`restart_running` 等文案（中英同步）；`test_saved_desktop` 改为中性的「测试结果已保存：{path}」。
  - `utils/constants.py` APP_VERSION → `0.1.5`；删除 `utils/session.py`。
  - `tests/` 新增 unittest；`.devstandard.json` 增加 checks 与 preflight；文档 CHANGELOG/README/handto/SPEC/TEST-PLAN/checkpoint 更新。
- 数据/接口/同步变化：`save_config` 返回语义不变；mcp.json 结构保持 `mcpServers` + 原有其他顶层键；无新网络/同步。
- 兼容与迁移：旧 prefs 无需迁移；备份命名规则不变；`_normalize_server_entry` 现在可能含额外键，调用方按 dict 读取不受影响。
- 不选其他方案的原因：不引入第三方依赖（保持 requirements 不变、零网络）；不做完整 UI 重构（风险高、无 GUI 自动化）。

## 6. 风险与回滚

- 风险：透传未知键可能把非法内部键写回（用前缀 `_` 与已知键过滤规避）；原子写使用 `os.replace` 在只读/占用场景抛 OSError，由现有 ConfigError 文案覆盖；线程轮询改为队列后需保证 `_testing` 复位不遗漏（done 消息统一处理）；窗口关闭时轮询需检查 `winfo_exists`。
- 回滚方法：`git diff` 可回退到 `backup/pre-standard-20261230-122134`（备份目录 `D:\Backups\dev-standard\mcp-gui-manager\20261230-122134` 含 bundle 与工作区 zip）。

## 7. 验证计划

| 层级/验证项 | 测试对象/场景 | 用例或步骤 | 命令 | 期望结果 | 是否实际执行 |
|---|---|---|---|---|---|
| L1 单元测试 | config_io 未知字段/顶层键 round-trip、校验失败回滚、原子写、修复严格校验、透传 helper | tests/test_config_io.py | `.venv\Scripts\python.exe -m unittest discover -s tests -v` | 全部通过 | 否 |
| L1 单元测试 | mcp_tester 即时/延迟 0.6s 响应、延迟后退出、not_found、bad params、日志轮转 | tests/test_mcp_tester.py | 同上 | 全部通过 | 否 |
| L1 单元测试 | backup_helper 备注/列表/恢复、偏好天数、旁路轮转；json_repair；client_detect | tests/test_backup_helper.py 等 | 同上 | 全部通过 | 否 |
| L2 集成/契约测试（如适用） | 不适用（单机本地文件与子进程；无跨模块契约） | — | — | — | 否 |
| L3 端到端/冒烟/走查 | 既有虚拟冒烟脚本 | `smoke_0_1_2.py`、`smoke_0_1_3.py` | `.venv\Scripts\python.exe scripts\smoke_0_1_2.py` 等 | 全 PASS | 否 |
| L4 性能 / 稳定性 / 泄漏 / 安全 / 升级回滚（适用时） | 延迟响应握手耗时与线程数；备份/测试日志上限；无网络新增 | 单测内断言；代码走读 | 单测 | 延迟 0.6s 正常返回；日志/旁路有上限 | 否 |
| 构建/静态检查 | 语法与打包 | `python -m compileall`、`scripts\build_release.bat` | 同左 | 构建成功生成 exe | 否 |
| 验证门禁 | `verify.py --project . --run --gate change --json-report specs/20261230-stability-0.1.5/verify-change-report.json` | — | 同左 | 通过 | 否 |
| 功能验收清单 | `FUNCTIONAL-CHECKLIST.md`（A/E/F 重点） | 按影响范围核对 | 人工走读 | 记录结论与证据级别 | 否 |

- 覆盖率目标：新增/修改代码 changed lines ≥70%（无 lcov 报告，本轮以单测覆盖核心路径 + 记录未测量原因）；P0 核心路径用例（A1、A2）全部有明确用例。
- 测试计划/报告：`specs/20261230-stability-0.1.5/TEST-PLAN.md`；豁免（`--allow-no-test`）理由：不适用。

## 8. 任务拆分

- [x] 任务 1：SPEC/基线审计落盘 + preflight 通过 + `.devstandard.json` 加 checks。
- [x] 任务 2：P0 修复（config_io 透传/顶层键；mcp_tester 队列握手）+ 回归单测（先红后绿）。
- [x] 任务 3：P1 修复（原子写回滚、后台探测/重启、批量测试缓存+进度、几何保存、队列化、延迟写入冲突检测）。
- [x] 任务 4：P2 修复（日志/旁路/偏好/严格修复/常量/死代码/去重）+ 其余单测。
- [x] 任务 5：版本 0.1.5、CHANGELOG/README/handto/TEST-PLAN/checkpoint、verify --gate change、重打包 exe。

## 9. 验证记录（完成后填写）

- 实际运行的命令、环境、版本/commit、退出码、通过/失败/跳过数、耗时与日志/报告路径：
  - 2026-12-30 Windows 11 本机 `.venv`，版本 0.1.5（工作区改动，基于 `4ec88c7` 未提交）
  - `python D:\github\dev-standard\scripts\preflight.py --project D:\github\mcp-gui-manager` → PASS（0 错误 0 警告）
  - `verify.py --project D:\github\mcp-gui-manager --run --gate change --json-report specs\20261230-stability-0.1.5\verify-change-report.json` → exit 0，静态 0 错误，3/3 通过（unit-tests 27 项 15.1s、smoke-0.1.2 24/24 0.6s、smoke-0.1.3 2.2s，总 17.9s）
  - `python -m compileall -q main.py core ui utils` exit 0；修改模块导入检查 OK
  - `scripts\build_release.bat` → `dist\MCP-GUI-Manager.exe` 12,636,659B；`artifact_audit.py --path dist` → PASS（1 文件 12.1MB，0 错误 0 警告）
- 测试矩阵与覆盖率实测（`TEST-PLAN.md` 路径；changed lines 覆盖率/P0 核心路径用例覆盖；未测量写原因）：
  - `specs\20261230-stability-0.1.5\TEST-PLAN.md`；P0 核心路径用例 2/2 覆盖（A1 T-001/T-002、A2 T-006/T-007）；changed lines 覆盖率未测量（未配置 coverage/lcov 报告工具）
- bug 修复回归测试（修复前失败红 / 修复后通过绿证据）：
  - A1 红：修复前实测 load→save 后 `type/autoApprove/envFile/timeout` 与 `otherTopKey` 全部消失（诊断记录）；绿：`test_unknown_server_fields_and_top_level_keys_roundtrip` 等通过
  - A2 红：修复前实测 0.4/0.8s 延迟→timeout、1.2s 响应后退出→start_failed「进程提前退出 code=0」；绿：`test_delayed_response_is_ok` / `test_delayed_response_then_exit_is_ok` 通过
- 功能验收对照清单结论（含证据级别：已实测 / 代码级未实测 / 未执行）：
  - A1/A2/B1（原子写回滚）/C1/C2（日志轮转、旁路清理、偏好清理、严格修复、常量、死代码）/D1：已实测（27 项 unittest + 2 冒烟 + gate）
  - B2 后台探测/重启、B3 批量缓存+进度、B4 几何保存、B5 队列化、B6 冲突检测、C3 去重：代码级未实测（模块导入通过；无 GUI 自动化）
  - GUI 点击走查、0.1.5 exe 启动冒烟：未执行（无 GUI 自动化，`--windowed` 无法无头验证）
- 性能 / 稳定性 / 泄漏验收结论（目标/基线/实测或未执行）：
  - detect_clients 实测 1.94s 已移出 UI 线程（后台线程 + 轮询）；延迟 0.6s 握手 <3s 返回 ok；静默服务 1.2s 超时；测试日志 ≤30 份、旁路 ≤5 份（已实测）；子进程管道关闭后单测无 ResourceWarning（已实测）
- 未验证项、flaky 与测试债：
  - flaky 0；GUI 交互层未实测；覆盖率未测量（建议后续引入 coverage.py）
- 遗留问题：
  - `utils\process_helper.py` 的 `wait_client_exit` 已无调用方（保留）；`restore_backup` 未加结构校验；`ui\main_window.py` 未拆模块；
  - 未提交、未打 0.1.5 tag、未推送远程（按标准不自动执行，待用户指令）