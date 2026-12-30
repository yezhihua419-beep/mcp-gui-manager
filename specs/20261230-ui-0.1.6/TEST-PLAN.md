# 测试计划与测试报告 — 20261230-ui-0.1.6

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 项目 / 版本 / commit | mcp-gui-manager / 0.1.6 / 基于 `4ec88c7` 的工作区改动（含 0.1.5 + 0.1.6，未提交） |
| 变更 ID / SPEC | `specs/20261230-ui-0.1.6/SPEC.md` |
| Profile | 无（Python 桌面，customtkinter + PyInstaller） |
| 日期 / 测试人 | 2026-12-30 / Doubao |
| 测试环境 | Windows 11（APPLETREE），`.venv` Python，离线本地；customtkinter Tk 隔离离屏探针（150% DPI） |
| 关联缺陷 / Issue | 走查报告 `audits/2026-12-30-ui-walkthrough.md`：W-001（P0）、W-002～W-006（P1）、W-007～W-011（P2） |
| 测试范围 | W-001～W-011 修复的 L1 单测、L2 隔离 MainWindow/弹窗探针、L3 既有冒烟、构建与产物审计、文档/状态回填 |
| 不测范围及原因 | 真实可见桌面截图/人工鼠标点击、系统文字缩放 130%/200%、Tab 焦点顺序：当前环境窗口在非可见桌面，无人工 GUI 自动化；exe 启动冒烟未执行（`--windowed` 无法无头验证） |

## 2. 风险与测试策略

- 改动类型：UI/UX 中改 + P0 数据保留缺陷修复（W-001～W-011，1 P0 + 5 P1 + 5 P2）
- 主要风险：远程 MCP 配置字段丢失、窄窗按钮裁切、主题对比度回归、弹窗/向导状态异常、测试 busy 冲突、模板误写盘
- 选定测试层级：L1 单元（新增 11 项 + 既有 27 项）+ L2 隔离渲染/写盘/弹窗探针 + L3 既有虚拟冒烟 + L4 构建/产物审计
- 最低测试要求对照：满足（L1 + L2 + L3 全执行；`verify --gate change` 通过；无豁免）

## 3. 测试矩阵

| ID | 层级 | 测试对象 / 场景 | 用例或步骤 | 命令 / 工具 | 期望结果 | 实际结果 | 证据级别 | 证据路径 |
|---|---|---|---|---|---|---|---|---|
| T-001 | L1 | W-001 URL-only 保存不丢字段 | normalize→build_mcp_document→save_config→load_config；collect 显式空值不被 preserve 复活 | `unittest tests.test_ui_walkthrough_fixes.PureLogicTests` | 无空 `command`，url/headers/cwd/transport 保留 | 通过 | 已实测 | 本报告 §4；`tests/test_ui_walkthrough_fixes.py` |
| T-002 | L1 | W-001/EditPanel 远程字段 round-trip | load_server→collect，含 headers 两行、cwd、transport、自定义 transport 历史值；collect 清空后显式空串 | `unittest tests.test_ui_walkthrough_fixes.WidgetLogicTests` | 字段完整一致，自定义 transport 保留 | 通过 | 已实测 | 同上 |
| T-003 | L1 | W-009 命令预检首 token + 柔和提示 | 带参数/引号/不存在的命令；断言提示出现且非红边 | `tests.test_ui_walkthrough_fixes`（first_command_token + EditPanel） | `npx -y ...` 取 `npx`；不存在命令仅显示说明且不改红边 | 通过 | 已实测 | 同上 |
| T-004 | L1 | W-004 列表勾选回调/计数/筛选 | set_servers→set_checked_names→select_all_checked→clear_checked；按 URL 搜索 | `tests.test_ui_walkthrough_fixes.WidgetLogicTests` | 回调触发，计数文本含数量，visible names 正确 | 通过 | 已实测 | 同上 |
| T-005 | L1 | W-008 CTk 输入弹窗 | 整数 8 校验通过返回 8；取消返回 None | 同上 | 结果正确，无原生 simpledialog | 通过 | 已实测 | 同上 |
| T-006 | L1 | W-003 日志复制/折叠 | append→折叠隐藏文本框→展开→复制到剪贴板 | 同上 | 折叠/展开状态与剪贴板内容正确 | 通过 | 已实测 | 同上 |
| T-007 | L1 | W-006 主题对比度/字号 | 全部 `_PALETTES` 计算 `INK_TERTIARY/INK_SUBTLE/INK_MUTED/INK/ON_PRIMARY+PRIMARY/SUCCESS/DIRTY_FG/STATUS_WARN_FG/STATUS_ERR_FG/DANGER_FG/DANGER` 等组合对比度 | `unittest tests.test_theme_contrast` | 全部 ≥4.5:1；CAPTION_SIZE=12、BUTTON_SIZE=13 | 通过 | 已实测 | `tests/test_theme_contrast.py` |
| T-008 | L1 | i18n 中英键集一致 + 无写死 Cursor | 键集相等、新增 key 非空、`{client}` 文案不含 Cursor | `tests.test_ui_walkthrough_fixes.PureLogicTests` | 通过 | 通过 | 已实测 | 同上 |
| T-009 | L1 | 既有 0.1.5 回归 | config_io / mcp_tester / backup_helper / misc 共 27 项 | `unittest discover -s tests -t .` | 全部通过 | 27/27 通过 | 已实测 | 本报告 §4 |
| T-010 | L2 | W-002/W-003 布局与高度探针 | 隔离 prefs + 临时 mcp.json，150% DPI，1080×700/1160×780/1440×960 中英文；测量操作栏/顶栏/批量 2×3/表单内容/日志 | 临时 `_probe_ui.py`（已删除） | 操作栏 overflow=[]；顶栏不重叠；批量按钮在帧内；表单内容约 557 逻辑 px（≤720）；日志可折叠约 110/40 逻辑 px | 通过（真实截屏未执行） | 已实测（隔离几何） | 本报告 §4；SPEC §9 |
| T-011 | L2 | W-001/W-005 保存写盘与无模态 | 探针载入 remote-sse 后 `_on_save`，mock messagebox 记录调用；检查磁盘 JSON | 同上探针（messagebox patched） | 磁盘保留 url/transport/cwd/headers 且无 command；成功路径 messagebox=[] | 通过 | 已实测（隔离写盘） | 同上 |
| T-012 | L2 | W-004/W-010 busy 与进度 | 探针 set_checked_names/clear_checked；`_testing=True` + `_batch_progress=(1,3)` 后读按钮状态/文本；`_finish_test`/`_finish_batch_test` 无模态 | 临时 `_probe_more.py`（已删除） | 未勾选 6 按钮 disabled、勾选 normal；双测试入口 disabled，进度含 `1/3`；完成无模态 | 通过 | 已实测（隔离探针） | 同上 |
| T-013 | L2 | W-007 向导 | monkeypatch 候选列表；真实事件点击候选 canvas→mark=✓/当前选择更新；步骤 2 切语言/主题保持 step=1 并更新文案；绑定主窗热刷新 | 临时 `_probe_wiz.py` / `_probe_wiz2.py`（已删除） | 点击即时高亮，语言/主题热刷新不关闭向导 | 通过 | 已实测（隔离探针） | 同上 |
| T-014 | L2 | W-008 回滚/切换弹窗 | 造备份后打开 RollbackDialog：初始恢复 disabled、选中 normal、选中底色变化、Esc 绑定；SwitchPathDialog 慢探测显示「正在扫描本机客户端…」占位且 Esc 绑定 | 临时 `_probe_more.py`（已删除） | 状态与占位符合预期 | 通过 | 已实测（隔离探针） | 同上 |
| T-015 | L2 | W-011 模板草稿 | 打开模板窗口，遍历找到「添加到配置」按钮 invoke；对比磁盘内容与 servers/dirty/log/messagebox | 同上探针（已删除） | servers 2→3、dirty=True、磁盘未变、modals=[]、状态栏提示草稿 | 通过 | 已实测（隔离探针） | 同上 |
| T-016 | L3 | 既有 0.1.2 虚拟冒烟 | `smoke_0_1_2.py` 24 项 | verify gate | PASS 24/24 | 通过 | 已实测 | `verify-change-report.json` |
| T-017 | L3 | 既有 0.1.3 虚拟冒烟 | `smoke_0_1_3.py` | verify gate | SMOKE_0.1.3_OK | 通过 | 已实测 | 同上 |
| T-018 | L4 | 构建与产物审计 | `scripts\build_release.bat` + `artifact_audit.py --path dist` | 同左 | 生成 0.1.6 exe；审计 PASS（1 文件 12.1MB） | 通过（12,655,494 B；0 错误 0 警告） | 已实测 | `dist\MCP-GUI-Manager.exe` |
| T-019 | L4 | 资源/线程/敏感数据 | 单测 + 代码走读：无新增网络/第三方依赖；测试队列轮询保留；无密钥入库 | 代码走读 + 单测 | 通过 | 通过 | 代码级未实测 | SPEC §9 |
| T-020 | L4 | 人工 GUI 点击走查/截屏/系统字体缩放 | 真实桌面目视走查 | — | — | 未执行（当前环境非可见桌面、无 GUI 自动化） | 未执行 | 本报告 §8 |

- bug 修复回归（红→绿）：
  - W-001 修复前（走查报告已实测）：保存 `remote-sse` 后磁盘条目仅剩 `{"command":"","transport":"sse","disabled":true}`，url/headers/cwd 丢失；修复后 T-001/T-002/T-011 通过。
  - W-003 修复前：表单内容约 974 逻辑 px；修复后约 557 逻辑 px（T-010）。
  - W-006 修复前：多组 token 对比度 2.55–3.81 / 3.14–3.52；修复后 T-007 全过。
  - 其余 UI 项走查报告记录了修复前代码级/几何/实测证据，修复后以 T-010～T-015 与代码走读记录（真实点击未执行）。
- 边界/失败/并发/迁移/离线/权限拒绝覆盖：URL-only 字段保留与显式清空、坏 JSON/只读/备份回滚原单测保持、测试双入口互斥 busy、模板未保存走既有脏标确认（代码级）、零网络（无新增依赖/请求）。

## 4. 自动化门禁与探针结果

| 门禁/命令 | 命令 | 退出码 | 通过 / 失败 / 跳过 | 耗时 | 报告/证据 | 是否执行 |
|---|---|---|---:|---:|---|---|
| change gate | `python D:\github\dev-standard\scripts\verify.py --project D:\github\mcp-gui-manager --run --gate change --json-report specs\20261230-ui-0.1.6\verify-change-report.json` | 0 | 3/0/0（unit-tests 38 项、smoke-0.1.2 24 项、smoke-0.1.3 全 PASS） | unit ~16.2s；smoke 0.5s / 2.1s | `specs/20261230-ui-0.1.6/verify-change-report.json` | 是 |
| release gate | 未执行（本轮非发布/推送，只本地重打包） | — | — | — | — | 否 |
| compileall | `python -m compileall -q core ui utils tests` | 0 | 通过 | — | — | 是 |
| preflight | gate 自动执行（feature） | 0 | PASS（0 错误 0 警告，标准 0.1.20） | — | 报告 `preflight` 字段 | 是 |
| 构建 | `scripts\build_release.bat` | 0 | 成功 | — | `dist\MCP-GUI-Manager.exe`（12,655,494 B） | 是 |
| 产物审计 | `artifact_audit.py --path dist` | 0 | PASS（1 文件 12.1 MB，0 错误 0 警告） | — | 命令输出 | 是 |

- 覆盖率门禁：未执行（项目未配置 coverage.py/lcov/Cobertura 报告；不伪造覆盖率）。changed lines 覆盖率未测量。
- 是否使用豁免：否（无 `--allow-no-test` / `--allow-empty` / `--allow-no-preflight`）。

## 5. 覆盖率与质量指标

| 指标 | 目标 | 实际 | 是否达标 | 说明 / 证据 |
|---|---:|---:|---|---|
| 新增/修改代码 changed lines 覆盖率 | ≥70% | 未测量 | 未测量 | 未配置覆盖率工具；核心路径 W-001/主题对比度/命令 token/勾选回调/模板草稿/向导/弹窗均有 L1/L2 用例 |
| P0 核心路径用例覆盖 | 全部有明确用例 | 1/1（W-001：T-001/T-002/T-011） | 是 | `tests/test_ui_walkthrough_fixes.py` + 隔离写盘探针 |
| 通过 / 失败 / 跳过 | 0 失败，跳过有原因 | 38 通过 / 0 失败 / 0 跳过（单测） | 是 | unittest 输出 `Ran 38 tests ... OK` |
| flaky 测试数 | 0 | 0 | 是 | 本轮多次运行均通过 |
| 测试总耗时 | 记录且不超时 | unit ~16.2s；smoke 0.5s/2.1s；verify < 60s | 是 | 实测输出与 verify 报告 |
| 新测试能否在修复前失败 | 是 | W-001/W-003/W-006 有修复前实测/计算证据 | 是 | 走查报告 + SPEC §9 |

## 6. 非功能测试（L4）

| 类别 | 目标 / 检查项 | 实测或证据 | 结果 | 证据级别 | 未执行原因与风险 |
|---|---|---|---|---|---|
| 性能基线/回归 | 不新增阻塞；布局/表单测量 | 隔离探针布局与高度实测；无新增网络/第三方依赖 | 通过 | 已实测（几何）/代码级 | 无真实点击耗时 |
| 稳定性 | 测试队列/轮询/弹窗抓取退出安全 | 单测 + 代码走读；探针关闭窗口无异常 | 通过 | 已实测（探针） | 长时间运行未测 |
| 内存/资源泄漏 | 不新增第三方依赖/后台线程；测试队列逻辑保留 | 单测 + 代码走读 | 通过 | 代码级未实测 | 未做内存监控 |
| 敏感数据泄漏 | 零网络、无新增遥测/密钥；测试隔离临时目录 | tests/_support.isolated_app；无新增依赖 | 通过 | 代码级 + 单测 | 未做静态二进制密钥扫描（artifact_audit 已过） |
| 安全（密钥/权限/依赖扫描） | 无新增依赖，写前备份/坏 JSON 拒写不回退 | T-009 既有测试通过 | 通过 | 已实测 | — |
| 升级/回滚/备份恢复演练 | 备份备注/列表/恢复/清理既有能力 | 既有 `test_backup_helper` 通过；回滚弹窗探针状态通过 | 通过 | 已实测 | 真实恢复演练未重复执行（0.1.5 已实测） |

## 7. 测试数据与环境隔离

- 使用 `tests/_support.isolated_app()`：把 `utils.app_paths.app_root` 指向临时目录（portable），不写用户真实 prefs/备份/日志/配置；
- 探针只用临时目录中的 `mcp.json` 与假服务数据，不启动真实客户端、不改真实配置；
- 测试后清理情况：临时目录 teardown 删除；`_probe_*.py` 临时脚本已删除。

## 8. 结论与遗留

- 结论：W-001～W-011 全部修复并通过 L1（38 项）+ L2 隔离探针 + L3 既有冒烟 + change gate（3/3）+ 本地重打包与产物审计；无阻断问题。
- 未验证项：真实可见桌面截屏/人工点击走查、系统字体缩放 130%/200%、Tab 焦点顺序、0.1.6 exe 启动冒烟。
- 测试债：changed-lines 覆盖率未测量（未配置 coverage.py）；后续可引入 coverage.py 并用 GUI 自动化补真实点击冒烟。