# 测试计划与测试报告 — 20261230-stability-0.1.5

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 项目 / 版本 / commit | mcp-gui-manager / 0.1.5 / 基于 `4ec88c7` 的工作区改动（未提交） |
| 变更 ID / SPEC | `specs/20261230-stability-0.1.5/SPEC.md` |
| Profile | 无（Python 桌面，通用规则） |
| 日期 / 测试人 | 2026-12-30 / Doubao |
| 测试环境 | Windows 11 本机，`.venv` Python，离线本地；子进程用 `sys.executable` 模拟 MCP 服务 |
| 关联缺陷 / Issue | 基线审计 A1/A2/B1–B6/C1–C3/D1 |
| 测试范围 | config_io 读写与透传、mcp_tester 握手、backup_helper、json_repair、client_detect、既有 0.1.2/0.1.3 冒烟、打包产物审计 |
| 不测范围及原因 | GUI 实际点击走查（无 GUI 自动化，代码级验证并标注）；打包 exe 启动冒烟未执行（`--windowed` 无法无头验证） |

## 2. 风险与测试策略

- 改动类型：bug 修复（P0×2）+ 稳定性/体验修补（P1×6）+ 清理/单测（P2）
- 主要风险：用户配置数据丢失、MCP 握手误判、写盘损坏、UI 线程安全、回归
- 选定测试层级：L1 单元 + L3 既有冒烟 + L4 资源/日志上限 + 构建/产物审计
- 最低测试要求对照：满足（bug 修复有回归单测；change gate 已配置 unit + smoke）

## 3. 测试矩阵

| ID | 层级 | 测试对象 / 场景 | 用例或步骤 | 命令 / 工具 | 期望结果 | 实际结果 | 证据级别 | 证据路径 |
|---|---|---|---|---|---|---|---|---|
| T-001 | L1 | A1 未知字段/顶层键 round-trip | 含 type/autoApprove/envFile/timeout 与 otherTopKey 的 mcp.json load→save | `unittest tests.test_config_io` | 全部保留 | 通过 | 已实测 | 本报告 §4 |
| T-002 | L1 | A1 编辑保存透传 | preserve_extra_fields + build_mcp_document | 同上 | 未知键保留、内部键过滤 | 通过 | 已实测 | 同上 |
| T-003 | L1 | B1 校验失败回滚 | 模拟 `_verify_written=False` | 同上 | ConfigError、磁盘恢复为原内容、无残留临时文件 | 通过 | 已实测 | 同上 |
| T-004 | L1 | 坏 JSON 拒写 / 校验拦截 / 首次写 / 备份 | test_save_* | 同上 | 符合预期 | 通过 | 已实测 | 同上 |
| T-005 | L1 | 修复 JSON 严格校验 | 合法可修复 / 结构非法拒写 | 同上 | 合法写回、非法不改文件 | 通过 | 已实测 | 同上 |
| T-006 | L1 | A2 延迟 0.6s 响应（存活） | Python 模拟 MCP 服务 sleep 0.6s 返回 initialize | `tests.test_mcp_tester` | status=ok 且耗时 <3s | 通过 | 已实测 | 同上 |
| T-007 | L1 | A2 延迟 0.6s 响应后退出 | 同上 exit_after | 同上 | status=ok | 通过 | 已实测 | 同上 |
| T-008 | L1 | 静默服务超时 / not_found / bad_params | silent.py、不存在命令、空 command、args/env 非容器 | 同上 | timeout / not_found / bad_params | 通过 | 已实测 | 同上 |
| T-009 | L1 | 常量与早退分支日志 | 请求 clientInfo.version/protocolVersion；args/env 早退写日志 | 同上 | 0.1.5 + 常量；日志 +2 | 通过 | 已实测 | 同上 |
| T-010 | L1 | 测试日志轮转 | 造 35 份旧日志后写新日志 | 同上 | ≤30 份 | 通过 | 已实测 | 同上 |
| T-011 | L1 | 备份备注/列表/恢复/坏备份拒绝 | make/list/restore | `tests.test_backup_helper` | 符合预期 | 通过 | 已实测 | 同上 |
| T-012 | L1 | 自动清理读偏好 | backup_max_age_days=1，5 天前备份被删 | 同上 | 被清理 | 通过 | 已实测 | 同上 |
| T-013 | L1 | 旁路 `.bak_*` 保留最新 5 份 | 造 8 份 mtime 递增后修剪 | 同上 | 留 3..7 共 5 份 | 通过 | 已实测 | 同上 |
| T-014 | L1 | json_repair / client_detect | 空/合法/补括号/尾逗号；路径识别；创建空配置不覆盖 | `tests.test_misc` | 符合预期 | 通过 | 已实测 | 同上 |
| T-015 | L3 | 既有虚拟冒烟 | `smoke_0_1_2.py` 24 项 | verify gate | PASS 24/24 | 通过 | 已实测 | `verify-change-report.json` |
| T-016 | L3 | 既有虚拟冒烟 | `smoke_0_1_3.py` | verify gate | SMOKE_0.1.3_OK | 通过 | 已实测 | 同上 |
| T-017 | L4 | 构建与产物 | `scripts\build_release.bat` + `artifact_audit.py --path dist` | 同左 | 生成 0.1.5 exe；审计 PASS（1 文件 12.1MB） | 通过 | 已实测 | dist\MCP-GUI-Manager.exe |
| T-018 | L4 | 资源泄漏 | 单测开启 ResourceWarning 显示（unittest 默认） | 单测 | 无 unclosed file 告警 | 通过 | 已实测 | 本报告 §4 |
| T-019 | L4 | GUI 行为（后台探测/重启/批量进度/延迟冲突/几何保存） | 代码走读 + 模块导入检查（真实 Tk 窗口未启动） | `import ui.main_window` + 走读 | 逻辑正确 | 通过 | 代码级未实测 | SPEC §5 |

- bug 修复回归（红→绿）：A1 修复前实测「load→save 后 `type/autoApprove/envFile/timeout` + `otherTopKey` 全部消失」（2026-12-30 诊断记录）；A2 修复前实测「0.4/0.8s 延迟→timeout，1.2s 响应后退出→start_failed 进程提前退出 code=0」（同）；修复后 T-001/T-006/T-007 绿。
- 边界/失败/并发/迁移/离线/权限拒绝覆盖：坏 JSON 拒写、只读/权限走原逻辑并在单测中未模拟（代码级）；延迟写入冲突为逻辑走读；无网络依赖。

## 4. 自动化门禁结果

| 门禁 | 命令 | 退出码 | 通过 / 失败 / 跳过 | 耗时 | JSON 报告路径 | 是否执行 |
|---|---|---|---:|---:|---|---|
| change gate | `python D:\github\dev-standard\scripts\verify.py --project D:\github\mcp-gui-manager --run --gate change --json-report specs\20261230-stability-0.1.5\verify-change-report.json` | 0 | 3/0/0（unit-tests 27 项、smoke-0.1.2 24 项、smoke-0.1.3 全 PASS） | 17.9s | `specs/20261230-stability-0.1.5/verify-change-report.json` | 是 |
| release gate | 未执行 | — | — | — | — | 否 |
| release_commands | 未配置（本地重打包用 build_release.bat 实测） | — | — | — | — | 是 |
| 额外手工命令 | `python -m compileall -q main.py core ui utils`；模块导入检查；`scripts\build_release.bat`；`artifact_audit.py` | 0 | 全通过 | — | — | 是 |

- 命令实际输出摘要：`verify` 输出 `[SUMMARY] 静态错误 0；命令通过 3，失败 0（已执行 3/3）`；`artifact_audit` 输出 `[RESULT] PASS — 未命中阻断规则`，1 文件 12.1 MB。
- 防跳过 preflight：gate 自动执行（`.devstandard.json` `"preflight": true`）→ PASS（SPEC 状态 approved，0 错误 0 警告）。
- 覆盖率门禁：未执行（项目无 lcov/Cobertura 报告；原因：纯 Python 桌面项目未配置 coverage 工具）。changed lines 覆盖率未测量。
- 是否使用豁免：否（无 `--allow-no-test` / `--allow-empty` / `--allow-no-preflight`）。

## 5. 覆盖率与质量指标

| 指标 | 目标 | 实际 | 是否达标 | 说明 / 证据 |
|---|---:|---:|---|---|
| 新增/修改代码 changed lines 覆盖率 | ≥70% | 未测量 | 未测量 | 未配置 coverage.py/lcov 报告；核心路径 A1/A2/B1/备份/修复均有直测用例，GUI 层为代码级未实测 |
| P0 核心路径用例覆盖 | 全部有明确用例 | 2/2（T-001/T-006/T-007） | 是 | tests/test_config_io.py、tests/test_mcp_tester.py |
| 通过 / 失败 / 跳过 | 0 失败，跳过有原因 | 27 通过 / 0 失败 / 0 跳过（单测） | 是 | unittest 输出 `Ran 27 tests ... OK` |
| flaky 测试数 | 0 | 0 | 是 | 连跑 2 次通过 |
| 测试总耗时 / 单命令超时 | 记录且不超时 | 15.1s unit / 0.6s smoke2 / 2.2s smoke3 | 是 | verify-change-report.json |
| 新测试能否在修复前失败 | 是 | 是（A1/A2 修复前已实测复现） | 是 | 审计报告 A1/A2 实测记录 |

## 6. 非功能测试（L4）

| 类别 | 目标 / 检查项 | 实测或证据 | 结果 | 证据级别 | 未执行原因与风险 |
|---|---|---|---|---|---|
| 性能基线/回归 | 探测/重启不阻塞 UI | detect_clients 实测 1.94s，已移入后台线程 + 轮询 | 通过 | 代码级未实测（耗时已实测） | 真实点击未执行 |
| 稳定性 | 延迟响应握手、超时、子进程清理 | T-006/007/008；`_close_pipes` 消除 unclosed file 告警 | 通过 | 已实测 | — |
| 内存/资源泄漏 | 测试日志/旁路备份有上限 | T-010、T-013 | 通过 | 已实测 | — |
| 敏感数据泄漏 | 零网络、无新增遥测/密钥 | 无新增依赖与网络调用 | 通过 | 代码级 | — |
| 安全（密钥/权限/依赖扫描） | 无新增依赖 | requirements.txt 未变 | 通过 | 代码级 | — |
| 升级/回滚/备份恢复演练 | restore_backup、校验失败自动回滚 | T-003、T-011 | 通过 | 已实测 | — |

## 7. 测试数据与环境隔离

- 使用 `tests/_support.isolated_app()`：把 `utils.app_paths.app_root` 指向临时目录（portable），不写用户真实 prefs/备份/日志；
- 是否使用生产数据或真实密钥：否（临时目录与本地模拟 MCP 脚本）；
- 测试后清理情况：临时目录 teardown 删除；诊断阶段写入的临时日志已清理。

## 8. 结论与遗留

- 结论：本轮 P0/P1/P2 全部落地；change gate 通过；打包产物审计通过。
- 未验证项：GUI 点击走查（代码级未实测）；exe 启动冒烟未执行；changed-lines 覆盖率未测量（未配置覆盖率工具）。
- 测试债：建议后续引入 coverage.py 生成 coverage xml 后启用 `--coverage-report`。